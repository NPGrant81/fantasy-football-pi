"""Interactive, local-only account recovery. Run as backend.scripts.reset_password."""

import argparse
import getpass
import os
import re
import sys
import warnings

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.db_config import load_backend_env_file, resolve_database_url
from backend.schemas.password_reset import LocalPasswordResetIn


LIBPQ_ROUTING_ENVIRONMENT = (
    "PGHOST",
    "PGHOSTADDR",
    "PGPORT",
    "PGSERVICE",
    "PGSERVICEFILE",
    "PGSYSCONFDIR",
)


def local_database_url(database_name: str) -> URL:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", database_name):
        raise ValueError("Database name must contain only letters, digits and underscores")
    load_backend_env_file()
    if any(os.environ.get(key) for key in LIBPQ_ROUTING_ENVIRONMENT):
        raise ValueError("Password recovery refuses ambient PostgreSQL routing settings")
    url = make_url(resolve_database_url(
        require_explicit=True, context="local password reset",
    ))
    if (
        url.get_backend_name() not in {"postgres", "postgresql"}
        or url.host not in {"localhost", "127.0.0.1", "::1"}
        or bool(url.query)
    ):
        raise ValueError("Password recovery requires a local PostgreSQL host without URL options")
    return url.set(database=database_name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    parser.add_argument("--database-name", required=True)
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        parser.error("Run in an interactive terminal; redirected password input is refused")
    try:
        url = local_database_url(args.database_name)
    except (ValueError, RuntimeError, SQLAlchemyError):
        parser.error("Select a valid local PostgreSQL database and configure DATABASE_URL")

    confirmation = f"{args.database_name}/{args.username.strip()}"
    print(f"Target: {url.host}:{url.port or 5432}, database {args.database_name}")
    try:
        if input(f"Type {confirmation} to confirm: ") != confirmation:
            parser.error("Confirmation did not match; no password changed")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass(
                "New password (8+ characters, at most 72 UTF-8 bytes): ",
            )
            if getpass.getpass("Confirm new password: ") != password:
                parser.error("Passwords did not match; no password changed")
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled; no password changed.")
        return 1
    except getpass.GetPassWarning:
        print("Secure password input is unavailable; no password changed.", file=sys.stderr)
        return 1

    try:
        payload = LocalPasswordResetIn(
            username=args.username, new_password=password,
        )
    except ValidationError as exc:
        parser.error("; ".join(
            error["msg"] for error in exc.errors(include_input=False)
        ))

    from backend.services.password_reset_service import reset_password_by_local_operator

    engine = create_engine(url, hide_parameters=True)
    try:
        with Session(engine) as db:
            reset_password_by_local_operator(db, payload)
    except ValueError as exc:
        print(f"Reset refused: {exc}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Database reset failed; no success was confirmed.", file=sys.stderr)
        return 1
    finally:
        engine.dispose()

    print("Password reset saved. Refresh sessions and unused recovery links revoked.")
    print("Existing access tokens remain valid until their normal expiry.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
