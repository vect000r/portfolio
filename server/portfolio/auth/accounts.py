from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from portfolio.auth import passwords, sessions, totp
from portfolio.auth.models import AdminUser, LoginThrottle
from portfolio.auth.secrets import encrypt_totp_secret
from portfolio.settings import Settings


class AccountError(Exception):
    pass


def create_admin(db: Session, username: str, password: str) -> None:
    if not 1 <= len(username) <= 64:
        raise AccountError("username needs 1 to 64 characters")
    if db.scalar(select(AdminUser)) is not None:
        raise AccountError("an admin already exists; use admin reset-password")
    db.add(AdminUser(username=username, password_hash=passwords.hash_password(password)))
    db.commit()


def reset_password(db: Session, password: str) -> None:
    _admin(db).password_hash = passwords.hash_password(password)
    sessions.revoke_all(db)
    db.commit()


def enrol_totp(db: Session, settings: Settings) -> tuple[str, list[str]]:
    user = _admin(db)
    if user.totp_secret is not None:
        raise AccountError("two-factor is already set up; run admin reset-totp first")
    secret, codes = totp.new_secret(), totp.new_recovery_codes()
    user.totp_secret = encrypt_totp_secret(settings, secret)
    user.totp_last_counter = 0
    user.recovery_hashes = totp.hash_recovery_codes(codes)
    sessions.revoke_all(db)
    db.commit()
    return totp.provisioning_uri(secret, user.username), codes


def reset_totp(db: Session) -> None:
    user = _admin(db)
    user.totp_secret = None
    user.totp_last_counter = 0
    user.recovery_hashes = []
    sessions.revoke_all(db)
    db.commit()


def unlock(db: Session) -> None:
    db.execute(delete(LoginThrottle))
    db.commit()


def _admin(db: Session) -> AdminUser:
    user = db.scalar(select(AdminUser))
    if user is None:
        raise AccountError("no admin yet; run admin create")
    return user
