from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.auth import passwords, sessions, throttle, totp
from portfolio.auth.models import AdminUser, LoginChallenge
from portfolio.auth.secrets import decrypt_totp_secret, keyed_hash, new_token, token_hash
from portfolio.settings import Settings

CHALLENGE_LIFETIME = 5 * 60
CHALLENGE_ATTEMPTS = 5


class LoginRejected(Exception):
    pass


class LoginLocked(Exception):
    def __init__(self, retry_after: float) -> None:
        super().__init__("too many failed attempts")
        self.retry_after = retry_after


def check_password(
    db: Session, settings: Settings, username: str, password: str, ip: str, now: float
) -> str:
    limits = throttle.limits_for(keyed_hash(settings, ip))
    _refuse_when_locked(db, limits, now)
    user = db.scalar(select(AdminUser).where(AdminUser.username == username))
    valid = passwords.verify_hash(user.password_hash if user else None, password)
    if not valid or user.totp_secret is None:
        _fail(db, limits, now)
    if passwords.needs_rehash(user.password_hash):
        user.password_hash = passwords.hasher.hash(password)
    sessions.purge_expired(db, now)
    challenge = new_token()
    db.add(
        LoginChallenge(
            token_hash=token_hash(challenge),
            user_id=user.id,
            expires_at=now + CHALLENGE_LIFETIME,
            attempts=0,
        )
    )
    db.commit()
    return challenge


def check_code(
    db: Session, settings: Settings, challenge_token: str, code: str, ip: str, now: float
) -> tuple[str, str]:
    limits = throttle.limits_for(keyed_hash(settings, ip))
    _refuse_when_locked(db, limits, now)
    challenge = db.get(LoginChallenge, token_hash(challenge_token))
    if challenge is None or challenge.expires_at < now or challenge.attempts >= CHALLENGE_ATTEMPTS:
        _fail(db, limits, now)
    challenge.attempts += 1
    user = db.get(AdminUser, challenge.user_id)
    if not _accept_second_factor(settings, user, code.strip().replace(" ", "").lower(), now):
        _fail(db, limits, now)
    db.delete(challenge)
    throttle.clear(db, limits)
    tokens = sessions.create(db, user.id, now)
    db.commit()
    return tokens


def _accept_second_factor(settings: Settings, user: AdminUser, code: str, now: float) -> bool:
    if user.totp_secret is None:
        return False
    if len(code) == 6:
        secret = decrypt_totp_secret(settings, user.totp_secret)
        counter = totp.matching_counter(secret, code, now, user.totp_last_counter)
        if counter is None:
            return False
        user.totp_last_counter = counter
        return True
    remaining = totp.remaining_after_recovery(user.recovery_hashes, code)
    if remaining is None:
        return False
    user.recovery_hashes = remaining
    return True


def _refuse_when_locked(db: Session, limits: dict[str, throttle.Limit], now: float) -> None:
    locked = throttle.seconds_locked(db, limits, now)
    if locked > 0:
        raise LoginLocked(locked)


def _fail(db: Session, limits: dict[str, throttle.Limit], now: float) -> None:
    throttle.record_failure(db, limits, now)
    db.commit()
    raise LoginRejected
