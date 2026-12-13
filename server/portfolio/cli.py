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
from portfolio.seed import demo
from portfolio.settings import Settings


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    engine = make_engine(settings.database_url)
    try:
        with Session(engine) as db:
            COMMANDS[args.group][args.action](db, settings)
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
    for group, help_text in (("admin", "manage the admin account"), ("seed", "demo content")):
        command = groups.add_parser(group, help=help_text)
        command.add_argument("action", choices=sorted(COMMANDS[group]))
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


def _seed_demo(db: Session, settings: Settings) -> None:
    if demo.seed(db, settings):
        print("Demo content added. Remove it later with: python -m portfolio seed purge-demo")
    else:
        print("Demo content is already there; nothing added.")


def _purge_demo(db: Session, settings: Settings) -> None:
    print(f"Removed {demo.purge(db, settings)} demo items.")


ADMIN_COMMANDS = {
    "create": _create,
    "reset-password": _reset_password,
    "totp-enrol": _enrol,
    "reset-totp": _reset_totp,
    "unlock": _unlock,
}

COMMANDS = {
    "admin": ADMIN_COMMANDS,
    "seed": {"demo": _seed_demo, "purge-demo": _purge_demo},
}
