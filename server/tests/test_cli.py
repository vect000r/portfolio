import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio import cli
from portfolio.auth.models import AdminUser
from portfolio.db import make_engine
from portfolio.settings import REPO_ROOT, Settings

PASSWORD = "correct horse battery"


@pytest.fixture
def environment(tmp_path, monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("PORTFOLIO_SECRET_KEY", "s" * 40)
    monkeypatch.setenv("PORTFOLIO_TOTP_KEY", "t" * 40)
    monkeypatch.setattr("builtins.input", lambda _prompt: "owner")
    monkeypatch.setattr("getpass.getpass", lambda _prompt: PASSWORD)
    return monkeypatch


@pytest.fixture
def migrated(environment):
    command.upgrade(Config(str(REPO_ROOT / "server" / "alembic.ini")), "head")
    return environment


def stored_admin():
    engine = make_engine(Settings().database_url)
    with Session(engine) as db:
        user = db.scalar(select(AdminUser))
    engine.dispose()
    return user


def test_create_enrol_and_reset(migrated, capsys):
    assert cli.main(["admin", "create"]) == 0
    assert cli.main(["admin", "totp-enrol"]) == 0
    output = capsys.readouterr().out
    assert "otpauth://totp/" in output
    assert PASSWORD not in output
    assert stored_admin().totp_secret

    assert cli.main(["admin", "totp-enrol"]) == 1
    assert "otpauth" not in capsys.readouterr().out

    assert cli.main(["admin", "reset-totp"]) == 0
    assert stored_admin().totp_secret is None


def test_password_reset_and_unlock(migrated):
    cli.main(["admin", "create"])
    before = stored_admin().password_hash

    assert cli.main(["admin", "reset-password"]) == 0
    assert cli.main(["admin", "unlock"]) == 0
    assert stored_admin().password_hash != before


def test_only_one_admin(migrated):
    assert cli.main(["admin", "create"]) == 0
    assert cli.main(["admin", "create"]) == 1


def test_short_password_is_refused(migrated, capsys):
    migrated.setattr("getpass.getpass", lambda _prompt: "too short")

    assert cli.main(["admin", "create"]) == 1
    assert "12" in capsys.readouterr().err
    assert stored_admin() is None


def test_mismatched_passwords_are_refused(migrated):
    answers = iter([PASSWORD, PASSWORD + "x"])
    migrated.setattr("getpass.getpass", lambda _prompt: next(answers))

    assert cli.main(["admin", "create"]) == 1


def test_password_cannot_be_an_argument(environment):
    with pytest.raises(SystemExit):
        cli.main(["admin", "create", PASSWORD])


def test_enrol_needs_the_keys(migrated, capsys):
    cli.main(["admin", "create"])
    migrated.delenv("PORTFOLIO_TOTP_KEY")

    assert cli.main(["admin", "totp-enrol"]) == 1
    assert "PORTFOLIO_TOTP_KEY" in capsys.readouterr().err
    assert stored_admin().totp_secret is None


def test_unmigrated_database_says_what_to_do(environment, capsys):
    assert cli.main(["admin", "create"]) == 1
    assert "alembic upgrade head" in capsys.readouterr().err
