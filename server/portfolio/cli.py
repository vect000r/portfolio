import argparse
import getpass
import sys

import segno
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from portfolio.auth import accounts
from portfolio.auth.passwords import WeakPassword
from portfolio.auth.secrets import AdminNotConfigured, require_keys
from portfolio.db import make_engine
from portfolio.settings import Settings


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    engine = make_engine(settings.database_url)
    try:
        with Session(engine) as db:
            COMMANDS[args.action](db, settings)
    except (accounts.AccountError, AdminNotConfigured, WeakPassword) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OperationalError:
        print("error: database not ready; run alembic upgrade head", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m portfolio")
    groups = parser.add_subparsers(dest="group", required=True)
    admin = groups.add_parser("admin", help="manage the admin account")
    admin.add_argument("action", choices=sorted(COMMANDS))
    return parser


def _new_password() -> str:
    password = getpass.getpass("New password: ")
    if getpass.getpass("Repeat password: ") != password:
        raise accounts.AccountError("passwords do not match")
    return password


def _create(db: Session, _settings: Settings) -> None:
    username = input("Username: ").strip()
    accounts.create_admin(db, username, _new_password())
    print("Admin created. Next: python -m portfolio admin totp-enrol")


def _reset_password(db: Session, _settings: Settings) -> None:
    accounts.reset_password(db, _new_password())
    print("Password changed and all sessions signed out.")


def _enrol(db: Session, settings: Settings) -> None:
    require_keys(settings)
    uri, codes = accounts.enrol_totp(db, settings)
    segno.make(uri, micro=False).terminal(compact=True)
    print(f"\n{uri}\n\nRecovery codes, shown only once:")
    print("\n".join(codes))


def _reset_totp(db: Session, _settings: Settings) -> None:
    accounts.reset_totp(db)
    print("Two-factor removed. Next: python -m portfolio admin totp-enrol")


def _unlock(db: Session, _settings: Settings) -> None:
    accounts.unlock(db)
    print("Login lockouts cleared.")


COMMANDS = {
    "create": _create,
    "reset-password": _reset_password,
    "totp-enrol": _enrol,
    "reset-totp": _reset_totp,
    "unlock": _unlock,
}
