import os
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import datetime, timedelta, timezone
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from backend import models
from backend.core import security
from backend.routers import auth
from backend.schemas.password_reset import LocalPasswordResetIn
from backend.services import password_reset_service


@pytest.fixture
def postgres_sessions():
    url = os.getenv("FFPI_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("FFPI_TEST_POSTGRES_URL is not configured")
    schema = f"ffpi_recovery_{uuid4().hex}"
    admin = create_engine(url)
    engine = None
    try:
        with admin.begin() as conn:
            conn.execute(CreateSchema(schema))
        engine = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
        models.Base.metadata.create_all(engine)
        yield engine, sessionmaker(bind=engine, autoflush=False)
    finally:
        if engine is not None:
            engine.dispose()
        with admin.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True, if_exists=True))
        admin.dispose()


@pytest.mark.parametrize("operation", ["refresh", "confirm", "login"])
def test_local_recovery_serializes_inflight_authentication(
    postgres_sessions, monkeypatch, operation
):
    engine, session_factory = postgres_sessions
    with session_factory() as setup:
        user = models.User(
            username="recovery-race",
            hashed_password=security.get_password_hash("OldPassword123!"),
        )
        setup.add(user)
        setup.commit()
        user_id = user.id
        reset_token = password_reset_service.create_password_reset_request(setup, user)
        refresh_token = "concurrent-refresh"
        security.create_refresh_token_record(
            setup,
            user_id,
            refresh_token,
            datetime.now(timezone.utc) + timedelta(days=1),
        )

    monkeypatch.setattr(auth, "USE_COOKIE_AUTH", False)
    monkeypatch.setattr(auth, "_is_rate_limited", lambda key: False)
    monkeypatch.setattr(auth, "_record_failed_attempt", lambda key: None)
    monkeypatch.setattr(security, "prune_expired_revoked_tokens", lambda db: None)
    lock_attempted = Event()

    def observe_lock(conn, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement.upper() and "users" in statement.lower():
            lock_attempted.set()

    def perform_operation():
        with session_factory() as db:
            if operation == "confirm":
                try:
                    password_reset_service.confirm_password_reset_by_token(
                        db, reset_token, "AttackerPassword123!"
                    )
                except ValueError:
                    return "rejected"
            else:
                scope = {
                    "type": "http",
                    "method": "POST",
                    "path": "/auth",
                    "headers": [
                        (
                            b"cookie",
                            f"{auth.REFRESH_TOKEN_COOKIE_NAME}={refresh_token}".encode(),
                        )
                    ],
                    "client": ("127.0.0.1", 1234),
                    "server": ("localhost", 80),
                    "scheme": "http",
                }
                try:
                    if operation == "refresh":
                        auth.refresh_access_token(Request(scope), Response(), db)
                    else:
                        auth.login_for_access_token(
                            Request(scope),
                            Response(),
                            SimpleNamespace(
                                username="recovery-race", password="OldPassword123!"
                            ),
                            db,
                        )
                except HTTPException as exc:
                    assert exc.status_code == 401
                    return "rejected"
            return "accepted"

    with session_factory() as recovery:
        recovery.query(models.User).filter(
            models.User.id == user_id
        ).with_for_update().one()
        event.listen(engine, "before_cursor_execute", observe_lock)
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(perform_operation)
                try:
                    assert lock_attempted.wait(
                        timeout=10
                    ), "operation never attempted user lock"
                    with pytest.raises(TimeoutError):
                        future.result(timeout=0.25)
                    password_reset_service.reset_password_by_local_operator(
                        recovery,
                        LocalPasswordResetIn(
                            username="recovery-race",
                            new_password="RecoveredPassword123!",
                        ),
                    )
                    assert future.result(timeout=10) == "rejected"
                finally:
                    recovery.rollback()
        finally:
            event.remove(engine, "before_cursor_execute", observe_lock)

    with session_factory() as verify:
        user = verify.query(models.User).filter_by(id=user_id).one()
        assert security.verify_password("RecoveredPassword123!", user.hashed_password)
        assert (
            verify.query(models.RefreshToken)
            .filter_by(user_id=user_id, revoked_at=None)
            .count()
            == 0
        )
