"""Migration tests: run the real Alembic migrations against a temp database."""

import logging

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.database import Base
from app.migrations import run_migrations


@pytest.fixture
def temp_db_url(tmp_path, test_settings, monkeypatch):
    url = f"sqlite:///{tmp_path / 'migrate.db'}"
    monkeypatch.setattr(test_settings, "database_url", url)
    return url


def test_migrations_create_schema(temp_db_url):
    run_migrations()
    engine = create_engine(temp_db_url)
    tables = set(inspect(engine).get_table_names())
    columns = {c["name"] for c in inspect(engine).get_columns("short_links")}
    engine.dispose()
    assert {"alembic_version", "items", "short_links"} <= tables
    assert "expires_at" in columns


def test_models_match_migrations(temp_db_url):
    """Fails when a model changed but nobody generated a migration for it.

    Fix: uv run alembic revision --autogenerate -m "describe the change"
    """
    run_migrations()
    engine = create_engine(temp_db_url)
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        diff = compare_metadata(ctx, Base.metadata)
    engine.dispose()
    assert diff == [], f"Models and migrations are out of sync: {diff}"


def test_running_twice_is_safe(temp_db_url):
    run_migrations()
    run_migrations()  # already at head -> no-op


def test_unmanaged_database_gives_clear_error(temp_db_url):
    # Simulate a DB created by the old `create_all` behaviour.
    engine = create_engine(temp_db_url)
    Base.metadata.create_all(engine)
    engine.dispose()
    with pytest.raises(RuntimeError, match="alembic stamp"):
        run_migrations()


def test_migrations_keep_app_logging_enabled(temp_db_url):
    app_logger = logging.getLogger("app.main")
    run_migrations()
    assert app_logger.disabled is False
