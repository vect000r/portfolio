import logging
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

BACKUP_INTERVAL = timedelta(hours=24)
BACKUPS_KEPT = 7
PATTERN = "app-*.db"

logger = logging.getLogger("uvicorn.error")


def backup_if_due(database: Path, backups: Path, now: datetime | None = None) -> Path | None:
    now = now or datetime.now(UTC)
    if not database.is_file() or not _is_due(backups, now):
        return None
    backups.mkdir(parents=True, exist_ok=True)
    target = backups / f"app-{now:%Y-%m-%d}.db"
    _copy_database(database, target)
    os.utime(target, (now.timestamp(), now.timestamp()))
    _prune(backups)
    return target


def _is_due(backups: Path, now: datetime) -> bool:
    newest = max((path.stat().st_mtime for path in backups.glob(PATTERN)), default=None)
    return newest is None or now.timestamp() - newest >= BACKUP_INTERVAL.total_seconds()


def _copy_database(database: Path, target: Path) -> None:
    partial = target.with_suffix(".partial")
    partial.unlink(missing_ok=True)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("VACUUM INTO ?", (str(partial),))
    partial.replace(target)


def _prune(backups: Path) -> None:
    for stale in sorted(backups.glob(PATTERN))[:-BACKUPS_KEPT]:
        stale.unlink()
        logger.info("Removed old backup %s", stale.name)
