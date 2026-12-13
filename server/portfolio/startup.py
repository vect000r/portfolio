import logging
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config

from portfolio.backup import backup_if_due
from portfolio.settings import Settings

SERVER_DIR = Path(__file__).resolve().parents[1]

logger = logging.getLogger("uvicorn.error")


def prepare_database(settings: Settings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    _back_up(settings)
    _migrate(settings)


def _back_up(settings: Settings) -> None:
    try:
        backup_if_due(settings.database_path, settings.backups_dir)
    except (OSError, sqlite3.Error):
        logger.exception("Database backup failed")


def _migrate(settings: Settings) -> None:
    config = Config(str(SERVER_DIR / "alembic.ini"))
    config.attributes["settings"] = settings
    command.upgrade(config, "head")
