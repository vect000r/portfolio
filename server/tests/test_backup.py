import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from portfolio import startup
from portfolio.app import create_app
from portfolio.backup import backup_if_due

NOW = datetime(2030, 1, 10, 12, tzinfo=UTC)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "app.db"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE notes (body TEXT)")
        connection.execute("INSERT INTO notes VALUES ('keep me')")
        connection.commit()
    return path


def rows(path):
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute("SELECT body FROM notes").fetchall()


def test_backup_is_a_readable_copy_named_by_date(database, tmp_path):
    backup = backup_if_due(database, tmp_path / "backups", NOW)

    assert backup.name == "app-2030-01-10.db"
    assert rows(backup) == [("keep me",)]


def test_backup_waits_a_day_between_copies(database, tmp_path):
    backups = tmp_path / "backups"
    backup_if_due(database, backups, NOW)

    assert backup_if_due(database, backups, NOW + timedelta(hours=23)) is None
    assert backup_if_due(database, backups, NOW + timedelta(hours=24)) is not None


def test_only_seven_backups_are_kept(database, tmp_path):
    backups = tmp_path / "backups"
    for day in range(9):
        backup_if_due(database, backups, NOW + timedelta(days=day))

    names = sorted(path.name for path in backups.iterdir())
    assert names == [f"app-2030-01-{day}.db" for day in range(12, 19)]


def test_leftover_partial_file_does_not_block_the_backup(database, tmp_path):
    backups = tmp_path / "backups"
    backups.mkdir()
    (backups / "app-2030-01-10.partial").write_text("half written")

    assert rows(backup_if_due(database, backups, NOW)) == [("keep me",)]


def test_no_database_means_no_backup(tmp_path):
    assert backup_if_due(tmp_path / "app.db", tmp_path / "backups", NOW) is None


def test_start_backs_up_an_existing_database(settings):
    for _ in range(2):
        with TestClient(create_app(settings)):
            pass

    assert len(list(settings.backups_dir.glob("app-*.db"))) == 1


def test_app_still_starts_when_the_backup_fails(settings, monkeypatch, caplog):
    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(startup, "backup_if_due", fail)

    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").status_code == 200
    assert "Database backup failed" in caplog.text
