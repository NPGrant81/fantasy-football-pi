# backend/routers/auth.py
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session
from pydantic import BaseModel

# 1.1.1 INFRASTRUCTURE: Use the new Security Core
from ..core import security
from ..core.config import get_settings
from .. import models
from ..schemas import User, UserCreate
from ..database import get_db
from ..services import rate_limiter_service
from ..services import password_reset_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

logger = logging.getLogger(__name__)
runtime_settings = get_settings()
LOGIN_RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300"))
LOGIN_RATE_LIMIT_MAX_ATTEMPTS = int(os.getenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "10"))
USE_COOKIE_AUTH = runtime_settings.use_cookie_auth
COOKIE_SAMESITE = runtime_settings.auth_cookie_samesite
COOKIE_SECURE = runtime_settings.auth_cookie_secure
ACCESS_TOKEN_COOKIE_NAME = security.ACCESS_TOKEN_COOKIE_NAME
REFRESH_TOKEN_COOKIE_NAME = runtime_settings.refresh_token_cookie_name
CSRF_COOKIE_NAME = runtime_settings.csrf_cookie_name
CSRF_HEADER_NAME = runtime_settings.csrf_header_name


def _login_attempt_key(username: str, client_ip: str) -> str:
    return f"{client_ip}:{username.strip().lower()}"


def _is_rate_limited(key: str) -> bool:
    """Check if login attempt key is rate limited."""
    return rate_limiter_service.is_rate_limited(
        key,
        max_attempts=LOGIN_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds=LOGIN_RATE_LIMIT_WINDOW_SECONDS,
    )


def _record_failed_attempt(key: str) -> None:
    """Record a failed login attempt."""
    rate_limiter_service.record_attempt(
        key,
        window_seconds=LOGIN_RATE_LIMIT_WINDOW_SECONDS,
    )


def _clear_failed_attempts(key: str) -> None:
    """Clear failed login attempts for a key (called on successful login)."""
    rate_limiter_service.clear_attempts(key)


def _is_secure_request(request: Request) -> bool:
    return COOKIE_SECURE or request.url.scheme == "https"


def _set_auth_cookies(response: Response, request: Request, access_token: str) -> None:
    secure_cookie = _is_secure_request(request)
    csrf_token = secrets.token_urlsafe(32)

    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=secure_cookie,
        samesite=COOKIE_SAMESITE,
        max_age=security.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=secure_cookie,
        samesite=COOKIE_SAMESITE,
        # Refresh still needs CSRF protection after the access cookie expires.
        max_age=security.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/",
    )


def _set_refresh_cookie(response: Response, request: Request, refresh_token: str) -> None:
    secure_cookie = _is_secure_request(request)
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=secure_cookie,
        samesite=COOKIE_SAMESITE,
        max_age=security.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(ACCESS_TOKEN_COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")
    response.delete_cookie(REFRESH_TOKEN_COOKIE_NAME, path="/")


def _require_csrf_for_cookie_auth(request: Request) -> None:
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get(CSRF_HEADER_NAME)
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token validation failed",
        )

# --- 2.1 ENDPOINT: REGISTRATION ---
@router.post("/register", response_model=User)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    # 1.2.1 VALIDATION: Check if username exists
    existing_user = db.query(models.User).filter(models.User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # 1.2.2 SECURITY: Hash the password (using the core security service)
    hashed_pw = security.get_password_hash(user_data.password)
    
    # 2.1.1 EXECUTION: Create and save the User
    new_user = models.User(
        username=user_data.username,
        hashed_password=hashed_pw,
        email=user_data.email,
        is_commissioner=False
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user

# --- 2.2 ENDPOINT: LOGIN ---
@router.post("/token")
def login_for_access_token(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    attempt_key = _login_attempt_key(form_data.username, client_ip)
    if _is_rate_limited(attempt_key):
        logger.warning("Rate limited login attempt for user=%s ip=%s", form_data.username, client_ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
        )

    # 1.2.3 RETRIEVAL: Find the user (case-insensitive username match)
    user = db.query(models.User).filter(func.lower(models.User.username) == form_data.username.strip().lower()).first()
    
    # 1.2.4 VALIDATION: Verify password
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        _record_failed_attempt(attempt_key)
        logger.warning("Failed login attempt for user=%s ip=%s", form_data.username, client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    verified_hash = user.hashed_password
    security.prune_expired_revoked_tokens(db)

    # Recovery and session issuance share the same user-row lock.
    user = db.query(models.User).filter(
        models.User.id == user.id,
    ).with_for_update().populate_existing().first()
    if not user or (
        user.hashed_password != verified_hash
        and not security.verify_password(form_data.password, user.hashed_password)
    ):
        _record_failed_attempt(attempt_key)
        logger.warning("Failed login attempt for user=%s ip=%s", form_data.username, client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _clear_failed_attempts(attempt_key)
    logger.info("Successful login user_id=%s username=%s ip=%s", user.id, user.username, client_ip)

    # 2.2.1 TOKEN GEN: Create JWT Access Token
    access_token_expires = timedelta(minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )

    if USE_COOKIE_AUTH:
        _set_auth_cookies(response, request, access_token)
        refresh_token = security.generate_refresh_token()
        refresh_expires_at = datetime.now(timezone.utc) + timedelta(days=security.REFRESH_TOKEN_EXPIRE_DAYS)
        security.create_refresh_token_record(
            db=db,
            user_id=user.id,
            refresh_token=refresh_token,
            expires_at=refresh_expires_at,
        )
        _set_refresh_cookie(response, request, refresh_token)
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "owner_id": user.id,
        "league_id": user.league_id,
        "is_commissioner": user.is_commissioner,
        "is_superuser": user.is_superuser,
        "division_id": user.division_id,
        "division_name": user.division_obj.name if user.division_obj else None,
    }


@router.post("/refresh")
def refresh_access_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    if USE_COOKIE_AUTH:
        _require_csrf_for_cookie_auth(request)

    refresh_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")

    initial_record = security.get_refresh_token_record(db, refresh_token)
    if initial_record is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    user = db.query(models.User).filter(
        models.User.id == initial_record.user_id,
    ).with_for_update().first()
    if user is None:
        token_record = security.get_refresh_token_record(db, refresh_token)
        if token_record is not None:
            token_record.revoked_at = datetime.now(timezone.utc)
            db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")

    token_hash = security.hash_refresh_token(refresh_token)
    token_record = db.query(models.RefreshToken).filter(
        models.RefreshToken.token_hash == token_hash,
    ).with_for_update().populate_existing().first()
    if token_record is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    if token_record.revoked_at is not None:
        security.revoke_all_user_refresh_tokens(db, token_record.user_id)
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token replay detected")

    now = datetime.now(timezone.utc)
    expires_at = token_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        token_record.revoked_at = now
        db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    rotated_from = token_record.token_hash
    token_record.revoked_at = now

    access_token_expires = timedelta(minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = security.create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires,
    )

    new_refresh_token = security.generate_refresh_token()
    refresh_expires_at = now + timedelta(days=security.REFRESH_TOKEN_EXPIRE_DAYS)
    security.create_refresh_token_record(
        db=db,
        user_id=user.id,
        refresh_token=new_refresh_token,
        expires_at=refresh_expires_at,
        rotated_from_token_hash=rotated_from,
        commit=False,
    )
    db.commit()

    if USE_COOKIE_AUTH:
        _set_auth_cookies(response, request, access_token)
        _set_refresh_cookie(response, request, new_refresh_token)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    token: str | None = Depends(security.oauth2_scheme),
    db: Session = Depends(get_db),
):
    cookie_token = request.cookies.get(ACCESS_TOKEN_COOKIE_NAME)
    auth_token = security.choose_auth_token(cookie_token, token)
    if auth_token:
        security.revoke_access_token(db, auth_token)
        security.prune_expired_revoked_tokens(db)

    refresh_cookie_token = request.cookies.get(REFRESH_TOKEN_COOKIE_NAME)
    if refresh_cookie_token:
        security.revoke_refresh_token(db, refresh_cookie_token)

    _clear_auth_cookies(response)
    return {"message": "Logged out"}

# --- 2.3 ENDPOINT: IDENTITY ---
@router.get("/me")
def get_current_user_info(current_user: models.User = Depends(security.get_current_user)):
    return {
        "user_id": current_user.id, 
        "username": current_user.username,
        "league_id": current_user.league_id, 
        "is_commissioner": current_user.is_commissioner,
        "is_superuser": current_user.is_superuser,
        "email": current_user.email,
        "division_id": current_user.division_id,
        "division_name": current_user.division_obj.name if current_user.division_obj else None,
    }


class EmailUpdate(BaseModel):
    email: str


@router.put("/email")
def update_email(
    payload: EmailUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(security.get_current_user)
):
    email = payload.email.strip()
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")

    current_user.email = email
    db.commit()
    db.refresh(current_user)
    return {"email": current_user.email}


# --- 2.4 ENDPOINT: PASSWORD RESET ---
class PasswordResetRequest(BaseModel):
    email: str


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


@router.post("/password-reset-request")
def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Request a password reset token.
    
    Anti-enumeration: Returns 200 OK regardless of whether email exists.
    Only sends reset email if user account with that email exists.
    
    Returns: { "message": "If an account exists with this email, a reset link has been sent" }
    """
    email = payload.email.strip().lower() if payload.email else ""
    client_ip = request.client.host if request.client else None
    
    # Find user by email (case-insensitive)
    user = db.query(models.User).filter(
        func.lower(models.User.email) == email
    ).first()
    
    if user:
        try:
            # Generate reset token
            reset_token = password_reset_service.create_password_reset_request(
                db,
                user,
                client_ip=client_ip,
                expiry_minutes=15,
            )
            
            # TODO: Send email with reset link
            # reset_url = f"{os.getenv('FRONTEND_URL')}/reset-password?token={reset_token}&email={email}"
            # send_password_reset_email(user.email, reset_url)
            
            logger.info(
                "Password reset requested for user_id=%s email=%s ip=%s",
                user.id, email, client_ip,
            )
        except Exception as e:
            logger.error("Failed to create reset token for email=%s: %s", email, e)
    else:
        # Log non-existent email attempt (security monitoring)
        logger.warning("Password reset requested for non-existent email=%s ip=%s", email, client_ip)
    
    # Always return success (anti-enumeration)
    return {"message": "If an account exists with this email, a reset link has been sent"}


@router.post("/password-reset-confirm")
def confirm_password_reset(
    payload: PasswordResetConfirm,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Confirm password reset and set new password.
    
    Validates:
    - Token exists and hasn't expired
    - Token hasn't been used (single-use enforcement)
    - New password meets minimum requirements
    
    Returns: { "message": "Password reset successfully" }
    """
    token = payload.token.strip() if payload.token else ""
    new_password = payload.new_password.strip() if payload.new_password else ""
    client_ip = request.client.host if request.client else None
    
    if not token or not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token and new password are required",
        )
    
    # Validate password strength
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long",
        )
    
    try:
        user = password_reset_service.confirm_password_reset_by_token(
            db, token, new_password,
        )
    except ValueError as e:
        logger.warning("Invalid password reset token attempt from ip=%s: %s", client_ip, e)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    
    logger.info(
        "Password reset confirmed for user_id=%s email=%s ip=%s",
        user.id, user.email, client_ip,
    )
    
    return {"message": "Password reset successfully"}