import logging
import sqlite3
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from portfolio.backup import backup_if_due
from portfolio.db import make_engine
from portfolio.settings import Settings
from portfolio.stats.collect import day_of, purge_old_views

SERVER_DIR = Path(__file__).resolve().parents[1]

logger = logging.getLogger("uvicorn.error")


def prepare_database(settings: Settings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    _back_up(settings)
    _migrate(settings)
    _drop_old_views(settings)


def _back_up(settings: Settings) -> None:
    try:
        backup_if_due(settings.database_path, settings.backups_dir)
    except (OSError, sqlite3.Error):
        logger.exception("Database backup failed")


def _migrate(settings: Settings) -> None:
    config = Config(str(SERVER_DIR / "alembic.ini"))
    config.attributes["settings"] = settings
    command.upgrade(config, "head")


def _drop_old_views(settings: Settings) -> None:
    engine = make_engine(settings.database_url)
    with Session(engine) as db:
        purge_old_views(db, day_of(time.time()))
        db.commit()
    engine.dispose()
