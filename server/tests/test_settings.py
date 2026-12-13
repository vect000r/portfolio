from pathlib import Path

from alembic import command
from alembic.config import Config

from portfolio.settings import Settings

SERVER_DIR = Path(__file__).resolve().parents[1]


def test_settings_read_the_prefixed_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(tmp_path))

    assert Settings().database_url == f"sqlite:///{tmp_path / 'app.db'}"


def test_data_dir_defaults_to_the_volume(monkeypatch):
    monkeypatch.delenv("PORTFOLIO_DATA_DIR", raising=False)

    assert Settings().data_dir == Path("/data")


def test_empty_migrations_upgrade_cleanly(monkeypatch, tmp_path):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(tmp_path / "data"))

    command.upgrade(Config(str(SERVER_DIR / "alembic.ini")), "head")

    assert (tmp_path / "data" / "app.db").is_file()
