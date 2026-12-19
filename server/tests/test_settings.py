from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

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


def test_the_public_origin_defaults_to_a_fixed_local_address(monkeypatch):
    monkeypatch.delenv("PORTFOLIO_PUBLIC_ORIGIN", raising=False)

    assert Settings().public_origin == "http://localhost:8000"


def test_the_public_origin_is_normalised(monkeypatch):
    monkeypatch.setenv("PORTFOLIO_PUBLIC_ORIGIN", "https://example.test/")

    assert Settings().public_origin == "https://example.test"


@pytest.mark.parametrize(
    "value",
    ["example.test", "ftp://example.test", "https://example.test/blog", "https://u@example.test"],
)
def test_a_bad_public_origin_is_refused(monkeypatch, value):
    monkeypatch.setenv("PORTFOLIO_PUBLIC_ORIGIN", value)

    with pytest.raises(ValidationError):
        Settings()


def test_fly_headers_are_not_trusted_unless_asked(monkeypatch):
    monkeypatch.delenv("PORTFOLIO_TRUST_FLY_HEADERS", raising=False)

    assert Settings().trust_fly_headers is False
