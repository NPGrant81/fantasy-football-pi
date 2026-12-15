"""Tests for password reset functionality (Issue #416)."""

import sys
import warnings
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from pydantic import ValidationError

from backend.schemas.password_reset import LocalPasswordResetIn
from backend.scripts import reset_password as reset_command

sys.path.insert(0, str(Path(__file__).parent.parent))

import models
from backend.core import security
from backend.database import get_db
from backend.main import app
from backend.services import password_reset_service


@pytest.fixture
def api_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    models.Base.metadata.create_all(bind=engine)

    db = testing_session_local()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def override_dependencies(api_db):
    def override_get_db():
        try:
            yield api_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(api_db):
    user = models.User(
        username="reset-user",
        email="reset-user@test.com",
        hashed_password=security.get_password_hash("OldPassword123!"),
        league_id=1,
    )
    api_db.add(user)
    api_db.commit()
    api_db.refresh(user)
    return user


def test_hash_reset_token_consistency():
    token = "my-secret-token-12345"
    hash1 = password_reset_service.hash_reset_token(token)
    hash2 = password_reset_service.hash_reset_token(token)
    assert hash1 == hash2
    assert len(hash1) == 64


def test_create_reset_request_revokes_previous_token(api_db, test_user):
    token1 = password_reset_service.create_password_reset_request(api_db, test_user)
    token2 = password_reset_service.create_password_reset_request(api_db, test_user)

    token1_hash = password_reset_service.hash_reset_token(token1)
    token2_hash = password_reset_service.hash_reset_token(token2)

    old_token = api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == token1_hash
    ).first()
    new_token = api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == token2_hash
    ).first()

    assert old_token is None
    assert new_token is not None


def test_validate_and_use_token_single_use(api_db, test_user):
    token = password_reset_service.create_password_reset_request(api_db, test_user)
    assert password_reset_service.validate_and_use_reset_token(api_db, test_user.id, token) is True
    with pytest.raises(ValueError, match="Token already used"):
        password_reset_service.validate_and_use_reset_token(api_db, test_user.id, token)


def test_validate_and_use_token_expired(api_db, test_user):
    token = password_reset_service.generate_reset_token()
    token_hash = password_reset_service.hash_reset_token(token)
    api_db.add(
        models.PasswordResetToken(
            user_id=test_user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
    )
    api_db.commit()

    with pytest.raises(ValueError, match="Token expired"):
        password_reset_service.validate_and_use_reset_token(api_db, test_user.id, token)


def test_password_reset_request_anti_enumeration(client, api_db, test_user):
    known = client.post("/auth/password-reset-request", json={"email": test_user.email})
    unknown = client.post("/auth/password-reset-request", json={"email": "missing@example.com"})

    assert known.status_code == 200
    assert unknown.status_code == 200
    assert known.json()["message"] == unknown.json()["message"]

    tokens = api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.user_id == test_user.id
    ).all()
    assert len(tokens) == 1


def test_password_reset_confirm_success(client, api_db, test_user, monkeypatch):
    token = password_reset_service.create_password_reset_request(api_db, test_user)
    refresh = security.create_refresh_token_record(
        api_db,
        test_user.id,
        "reset-confirm-refresh",
        datetime.now(timezone.utc) + timedelta(days=1),
    )
    new_password = "NewPassword123!"
    commit_count = 0
    original_commit = api_db.commit

    def count_commit():
        nonlocal commit_count
        commit_count += 1
        original_commit()

    monkeypatch.setattr(api_db, "commit", count_commit)

    response = client.post(
        "/auth/password-reset-confirm",
        json={"token": token, "new_password": new_password},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Password reset successfully"

    api_db.refresh(test_user)
    assert security.verify_password(new_password, test_user.hashed_password)
    reset_record = api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash
        == password_reset_service.hash_reset_token(token),
    ).one()
    assert reset_record.used_at is not None
    api_db.refresh(refresh)
    assert refresh.revoked_at is not None
    assert commit_count == 1


def test_password_reset_confirm_invalid_token(client):
    response = client.post(
        "/auth/password-reset-confirm",
        json={"token": "invalid-token", "new_password": "NewPassword123!"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired reset token"


def test_public_reset_rolls_back_token_password_and_refresh(api_db, test_user, monkeypatch):
    token = password_reset_service.create_password_reset_request(api_db, test_user)
    refresh = security.create_refresh_token_record(
        api_db, test_user.id, "rollback-refresh", datetime.now(timezone.utc) + timedelta(days=1),
    )
    old_hash = test_user.hashed_password

    def fail_commit():
        raise SQLAlchemyError("Simulated database failure")

    monkeypatch.setattr(api_db, "commit", fail_commit)
    with pytest.raises(SQLAlchemyError):
        password_reset_service.confirm_password_reset_by_token(
            api_db, token, "NewPassword123!",
        )
    api_db.expire_all()
    assert test_user.hashed_password == old_hash
    assert refresh.revoked_at is None
    assert api_db.query(models.PasswordResetToken).filter_by(
        token_hash=password_reset_service.hash_reset_token(token)
    ).one().used_at is None


def test_password_reset_confirm_weak_password(client, api_db, test_user):
    token = password_reset_service.create_password_reset_request(api_db, test_user)
    response = client.post(
        "/auth/password-reset-confirm",
        json={"token": token, "new_password": "short"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Password must be at least 8 characters long"


def test_local_reset_changes_only_target_and_revokes_recovery(api_db, test_user):
    other_user = models.User(
        username="other-user",
        hashed_password=security.get_password_hash("OtherPassword123!"),
    )
    api_db.add(other_user)
    api_db.commit()
    recovery = password_reset_service.create_password_reset_request(api_db, test_user)
    expires = datetime.now(timezone.utc) + timedelta(days=1)
    for user in (test_user, other_user):
        security.create_refresh_token_record(
            api_db, user.id, f"test-refresh-{user.id}", expires,
        )
    old_hash = test_user.hashed_password
    password = " NewPassword123! "
    user_id = password_reset_service.reset_password_by_local_operator(
        api_db,
        LocalPasswordResetIn(username=" RESET-USER ", new_password=password),
    )
    api_db.expire_all()

    assert user_id == test_user.id
    assert test_user.hashed_password != old_hash
    assert security.verify_password(password, test_user.hashed_password)
    assert not security.verify_password("OldPassword123!", test_user.hashed_password)
    assert security.verify_password("OtherPassword123!", other_user.hashed_password)
    assert api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == password_reset_service.hash_reset_token(recovery),
    ).count() == 0
    tokens = {
        token.user_id: token for token in api_db.query(models.RefreshToken).all()
    }
    assert tokens[test_user.id].revoked_at is not None
    assert tokens[other_user.id].revoked_at is None
    audit = api_db.query(models.AdminAuditLog).one()
    assert audit.actor_user_id is None
    assert audit.actor_username == "local-operator"
    assert audit.target_id == str(test_user.id)


@pytest.mark.parametrize("requested", ["Admin", "admin"])
def test_local_reset_prefers_exact_case_distinct_username(api_db, requested):
    users = [
        models.User(username="Admin", hashed_password="unchanged-admin"),
        models.User(username="admin", hashed_password="unchanged-lower"),
    ]
    api_db.add_all(users)
    api_db.commit()
    selected_id = next(user.id for user in users if user.username == requested)

    result = password_reset_service.reset_password_by_local_operator(
        api_db, LocalPasswordResetIn(username=requested, new_password="NewPassword123!"),
    )
    api_db.expire_all()

    assert result == selected_id
    for user in users:
        if user.id == selected_id:
            assert security.verify_password("NewPassword123!", user.hashed_password)
        else:
            expected_hash = "unchanged-lower" if requested == "Admin" else "unchanged-admin"
            assert user.hashed_password == expected_hash
    assert api_db.query(models.AdminAuditLog).one().target_id == str(selected_id)


def test_local_reset_rejects_ambiguous_case_insensitive_username(api_db):
    api_db.add_all([
        models.User(username="Admin", hashed_password="admin-hash"),
        models.User(username="admin", hashed_password="lower-hash"),
    ])
    api_db.commit()
    with pytest.raises(ValueError, match="ambiguous"):
        password_reset_service.reset_password_by_local_operator(
            api_db, LocalPasswordResetIn(username="ADMIN", new_password="NewPassword123!"),
        )
    assert {user.hashed_password for user in api_db.query(models.User).all()} == {
        "admin-hash", "lower-hash",
    }
    assert api_db.query(models.AdminAuditLog).count() == 0


@pytest.mark.parametrize("username", ["missing-user", "hist_2004_0001"])
def test_local_reset_rejects_missing_and_historical_accounts(api_db, username):
    if username.startswith("hist_"):
        api_db.add(models.User(username=username, hashed_password="unchanged"))
        api_db.commit()
    with pytest.raises(ValueError):
        password_reset_service.reset_password_by_local_operator(
            api_db, LocalPasswordResetIn(
                username=username, new_password="NewPassword123!",
            ),
        )
    assert api_db.query(models.AdminAuditLog).count() == 0
    if username.startswith("hist_"):
        assert api_db.query(models.User).one().hashed_password == "unchanged"


def test_local_reset_rolls_back_password_tokens_and_audit(api_db, test_user, monkeypatch):
    old_hash = test_user.hashed_password
    recovery = password_reset_service.create_password_reset_request(api_db, test_user)

    def fail_commit(db, user_id):
        raise SQLAlchemyError("Simulated database failure")

    monkeypatch.setattr(security, "revoke_all_user_refresh_tokens", fail_commit)
    with pytest.raises(SQLAlchemyError):
        password_reset_service.reset_password_by_local_operator(
            api_db, LocalPasswordResetIn(
                username=test_user.username, new_password="NewPassword123!",
            ),
        )
    api_db.expire_all()
    assert test_user.hashed_password == old_hash
    assert api_db.query(models.AdminAuditLog).count() == 0
    assert api_db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == password_reset_service.hash_reset_token(recovery),
    ).count() == 1


@pytest.mark.parametrize("password", ["short", "a" * 73, "\U0001f512" * 19])
def test_local_reset_validates_password_before_mutation(password):
    with pytest.raises(ValidationError):
        LocalPasswordResetIn(username="Admin", new_password=password)


def test_local_reset_explicit_database_preserves_source_url(monkeypatch):
    for key in reset_command.LIBPQ_ROUTING_ENVIRONMENT:
        monkeypatch.delenv(key, raising=False)
    source_url = "postgresql://localhost/original_database"
    monkeypatch.setenv("DATABASE_URL", source_url)
    url = reset_command.local_database_url("isolated_review")
    assert url.database == "isolated_review"
    assert reset_command.resolve_database_url(
        require_explicit=True, context="test",
    ) == source_url


@pytest.mark.parametrize("source_url", [
    "postgresql://remote.example/original",
    "sqlite:///test.db",
    "postgresql://localhost/original?host=remote.example",
    "postgresql://localhost/original?service=remote",
])
def test_local_reset_refuses_nonlocal_database(monkeypatch, source_url):
    for key in reset_command.LIBPQ_ROUTING_ENVIRONMENT:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DATABASE_URL", source_url)
    with pytest.raises(ValueError, match="local PostgreSQL"):
        reset_command.local_database_url("isolated_review")


@pytest.mark.parametrize("variable", reset_command.LIBPQ_ROUTING_ENVIRONMENT)
def test_local_reset_refuses_ambient_libpq_routing(monkeypatch, variable):
    for key in reset_command.LIBPQ_ROUTING_ENVIRONMENT:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/original")
    monkeypatch.setenv(variable, "remote.example")

    with pytest.raises(ValueError, match="ambient PostgreSQL routing"):
        reset_command.local_database_url("isolated_review")


def test_local_reset_refuses_redirected_password_input(monkeypatch, capsys):
    monkeypatch.setattr(reset_command.sys.stdin, "isatty", lambda: False)
    with pytest.raises(SystemExit) as exc:
        reset_command.main([
            "--username", "Admin", "--database-name", "isolated_review",
        ])
    assert exc.value.code == 2
    assert "redirected password input is refused" in capsys.readouterr().err


def test_local_reset_confirmation_mismatch_never_reads_password(monkeypatch, capsys):
    monkeypatch.setattr(reset_command.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(
        reset_command, "local_database_url",
        lambda _: make_url("postgresql://localhost/isolated_review"),
    )
    monkeypatch.setattr("builtins.input", lambda _: "wrong-target")

    def unexpected_password_prompt(_):
        pytest.fail("Password must not be requested before database confirmation")

    monkeypatch.setattr(reset_command.getpass, "getpass", unexpected_password_prompt)
    with pytest.raises(SystemExit) as exc:
        reset_command.main([
            "--username", "Admin", "--database-name", "isolated_review",
        ])
    assert exc.value.code == 2
    assert "no password changed" in capsys.readouterr().err


def test_local_reset_aborts_when_getpass_cannot_disable_echo(monkeypatch, capsys):
    monkeypatch.setattr(reset_command.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(
        reset_command, "local_database_url",
        lambda _: make_url("postgresql://localhost/isolated_review"),
    )
    monkeypatch.setattr("builtins.input", lambda _: "isolated_review/Admin")
    prompts = []

    def warn_and_return(prompt):
        prompts.append(prompt)
        warnings.warn("echo control unavailable", reset_command.getpass.GetPassWarning)
        return "visible-password"

    monkeypatch.setattr(reset_command.getpass, "getpass", warn_and_return)
    monkeypatch.setattr(
        reset_command, "create_engine",
        lambda *_args, **_kwargs: pytest.fail(
            "Database must not be opened when password input is visible",
        ),
    )
    result = reset_command.main([
        "--username", "Admin", "--database-name", "isolated_review",
    ])

    assert result == 1
    assert len(prompts) == 1
    assert "Secure password input is unavailable" in capsys.readouterr().err
