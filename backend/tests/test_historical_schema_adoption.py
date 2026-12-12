import os
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
import sqlalchemy as sa

from backend import historical_schema_adoption as adoption
from backend.legacy_schema_bridge import _bootstrap_schema_contract, _schema_snapshot


@pytest.fixture
def adoption_copy(monkeypatch):
    url = os.getenv("FFPI_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("FFPI_TEST_POSTGRES_URL is not configured")
    name = f"ffpi_528_slice6_test_{uuid4().hex}"
    admin = sa.create_engine(url)
    engine = None
    try:
        with admin.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            connection.exec_driver_sql(f'CREATE DATABASE "{name}" TEMPLATE template0')
        target_url = admin.url.set(database=name)
        monkeypatch.setenv(
            "DATABASE_URL", target_url.render_as_string(hide_password=False)
        )
        engine = sa.create_engine(target_url)
        with engine.begin() as connection:
            connection.exec_driver_sql(
                Path(__file__)
                .with_name("fixtures")
                .joinpath("historical_0029_schema.sql")
                .read_text(encoding="utf-8")
            )
            connection.exec_driver_sql("SET search_path TO public")
            assert (
                adoption._digest(_schema_snapshot(connection, "public"))
                == adoption.OBSERVED_DIGEST
            )
            connection.execute(
                sa.text("INSERT INTO alembic_version VALUES (:version)"),
                {"version": adoption.OBSERVED_REVISION},
            )
            metadata = sa.MetaData()
            metadata.reflect(connection, schema="public")

            def insert(table_name, **values):
                table = metadata.tables[f"public.{table_name}"]
                return connection.scalar(
                    table.insert().values(**values).returning(table.c.id)
                )

            league_id = insert("leagues", name="Observed fixture", current_season=2025)
            users = sa.Table("users", sa.MetaData(), autoload_with=connection)
            connection.execute(
                users.insert(),
                [
                    {
                        "username": "Hist_2020_0001",
                        "is_historical_stub": False,
                        "league_id": league_id,
                    },
                    {
                        "username": "active",
                        "is_historical_stub": False,
                        "league_id": league_id,
                    },
                ],
            )
            player_id = insert(
                "players", name="Fixture Player", position="RB", nfl_team="BUF"
            )
            owner_id = connection.scalar(
                sa.select(users.c.id).where(users.c.username == "active")
            )
            insert(
                "draft_picks",
                league_id=league_id,
                owner_id=owner_id,
                player_id=player_id,
                year=2025,
                amount=17,
                source="mfl",
                source_event_id="fixture-observation",
            )
            insert(
                "league_settings",
                league_id=league_id,
                waiver_deadline="2025-12-01",
                starting_slots={"QB": 1, "RB": 2},
            )
            insert(
                "scoring_rules",
                league_id=league_id,
                category="rushing",
                event_name="fixture",
                calculation_type="flat_bonus",
                point_value=1.25,
            )
            connection.exec_driver_sql(
                "SELECT setval('public.draft_picks_id_seq', 71, false)"
            )
        yield engine, name
    finally:
        if engine is not None:
            engine.dispose()
        with admin.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            connection.exec_driver_sql(f'DROP DATABASE IF EXISTS "{name}"')
        admin.dispose()


def _version(engine):
    with engine.connect() as connection:
        return connection.execute(
            sa.text("SELECT version_num FROM alembic_version")
        ).scalar_one()


def test_guarded_copy_adoption_preserves_rows_and_converges(adoption_copy):
    engine, name = adoption_copy
    with engine.connect() as connection:
        original_sequences = adoption._sequence_state(connection)
        assert "mfl_id" not in {
            column["name"] for column in sa.inspect(connection).get_columns("players")
        }
    report = adoption.adopt_disposable_copy(engine, name)
    assert report["preserved_tables"] == 58
    assert report["preserved_rows"] == 7
    assert _version(engine) == adoption.TARGET_REVISION
    with engine.begin() as connection:
        actual = _schema_snapshot(connection, "public")
        actual.pop("alembic_version")
        _, expected = _bootstrap_schema_contract(connection, revision="bootstrap_0030")
        assert actual == expected
        flags = connection.execute(
            sa.text("SELECT username, is_historical_stub FROM users ORDER BY username")
        ).all()
        assert dict(flags) == {"Hist_2020_0001": True, "active": False}
        assert adoption._sequence_state(connection) == original_sequences
        assert connection.exec_driver_sql(
            "SELECT amount, year, source_event_id FROM draft_picks"
        ).one() == (17, 2025, "fixture-observation")
        assert connection.exec_driver_sql(
            "SELECT waiver_deadline, starting_slots FROM league_settings"
        ).one() == ("2025-12-01", {"QB": 1, "RB": 2})
    with pytest.raises(RuntimeError, match="single reviewed unknown revision"):
        adoption.adopt_disposable_copy(engine, name)


@pytest.mark.parametrize(
    "mutation",
    [
        "ALTER TABLE leagues ADD COLUMN unreviewed INTEGER",
        "ALTER TABLE users ALTER COLUMN is_historical_stub SET DEFAULT true",
        "DROP INDEX ix_draft_picks_year",
        "ALTER TABLE draft_picks ADD CONSTRAINT unreviewed_source CHECK (amount >= 0)",
        "CREATE TABLE unreviewed (id INTEGER)",
        "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(256)",
    ],
)
def test_any_unreviewed_schema_drift_blocks_adoption(adoption_copy, mutation):
    engine, name = adoption_copy
    with engine.begin() as connection:
        connection.exec_driver_sql(mutation)
    with pytest.raises(RuntimeError, match="Complete observed schema fingerprint"):
        adoption.adopt_disposable_copy(engine, name)
    assert _version(engine) == adoption.OBSERVED_REVISION


def test_row_preservation_failure_rolls_back_revision_schema_and_backfill(
    adoption_copy, monkeypatch
):
    engine, name = adoption_copy
    original = adoption._rename_bootstrap_foreign_keys

    def mutate(connection, metadata):
        original(connection, metadata)
        connection.execute(
            sa.text("UPDATE users SET username='changed' WHERE username='active'")
        )

    monkeypatch.setattr(adoption, "_rename_bootstrap_foreign_keys", mutate)
    with pytest.raises(RuntimeError, match="Original row preservation failed"):
        adoption.adopt_disposable_copy(engine, name)
    assert _version(engine) == adoption.OBSERVED_REVISION
    with engine.connect() as connection:
        rows = connection.execute(
            sa.text("SELECT username, is_historical_stub FROM users ORDER BY username")
        ).all()
        assert dict(rows) == {"Hist_2020_0001": False, "active": False}


def test_adoption_refuses_non_copy_database_before_connecting():
    engine = sa.create_engine("sqlite://")
    try:
        with pytest.raises(RuntimeError, match="explicitly named loopback"):
            adoption.adopt_disposable_copy(engine, "production")
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    "query",
    [
        "host=remote.example",
        "hostaddr=203.0.113.1",
        "host=remote.example&host=other.example",
        "service=production",
        "options=-csearch_path%3Dpublic",
        "connect_timeout=3",
    ],
)
def test_adoption_rejects_all_url_queries_before_connecting(monkeypatch, query):
    name = "ffpi_528_slice6_test_guard"
    engine = sa.create_engine(f"postgresql://localhost/{name}?{query}")
    monkeypatch.setattr(
        engine, "begin", lambda: pytest.fail("Unsafe URL reached a connection")
    )
    try:
        with pytest.raises(RuntimeError, match="explicitly named loopback"):
            adoption.adopt_disposable_copy(engine, name)
    finally:
        engine.dispose()


def test_adoption_checks_actual_server_before_schema_or_writes(monkeypatch):
    name = "ffpi_528_slice6_test_guard"
    engine = sa.create_engine(f"postgresql://localhost/{name}")
    connection = SimpleNamespace(
        exec_driver_sql=lambda statement: None,
        execute=lambda statement: SimpleNamespace(scalar_one=lambda: name),
        scalar=lambda statement: "203.0.113.1",
    )
    monkeypatch.setattr(engine, "begin", lambda: nullcontext(connection))
    try:
        with pytest.raises(RuntimeError, match="server address is not loopback"):
            adoption.adopt_disposable_copy(engine, name)
    finally:
        engine.dispose()
