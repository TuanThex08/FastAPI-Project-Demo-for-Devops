"""Run Alembic migrations from inside the app (used at startup).

Equivalent to `uv run alembic upgrade head`, but works no matter which
directory the app is started from.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.config import get_settings

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _alembic_config() -> Config:
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    cfg.attributes["configure_logger"] = False  # keep the app's logging setup
    return cfg


def _check_not_unmanaged(database_url: str) -> None:
    """Fail with a clear hint if tables exist that Alembic doesn't know about.

    That happens with a DB created by `Base.metadata.create_all` (the old
    behaviour). Running `upgrade head` would then crash on "table already
    exists", so tell the developer how to adopt the DB instead.
    """
    engine = create_engine(database_url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    if tables and "alembic_version" not in tables:
        raise RuntimeError(
            "Database has tables but no Alembic version. If its schema matches "
            "the first migration, adopt it with `uv run alembic stamp "
            "1e5933c2fb12` and restart (later migrations then apply normally)."
        )


def run_migrations() -> None:
    _check_not_unmanaged(get_settings().database_url)
    logger.info("Applying database migrations (alembic upgrade head)")
    command.upgrade(_alembic_config(), "head")
