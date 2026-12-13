import hmac

from sqlalchemy import delete
from sqlalchemy.orm import Session

from portfolio.auth.models import AdminSession, LoginChallenge
from portfolio.auth.secrets import new_token, token_hash

IDLE_TIMEOUT = 30 * 60
ABSOLUTE_TIMEOUT = 12 * 60 * 60


def create(db: Session, user_id: int, now: float) -> tuple[str, str]:
    purge_expired(db, now)
    session_token, csrf_token = new_token(), new_token()
    db.add(
        AdminSession(
            token_hash=token_hash(session_token),
            user_id=user_id,
            csrf_hash=token_hash(csrf_token),
            created_at=now,
            last_seen_at=now,
        )
    )
    return session_token, csrf_token


def resolve(db: Session, token: str, now: float) -> AdminSession | None:
    session = db.get(AdminSession, token_hash(token))
    if session is None:
        return None
    if now - session.last_seen_at > IDLE_TIMEOUT or now - session.created_at > ABSOLUTE_TIMEOUT:
        db.delete(session)
        return None
    session.last_seen_at = now
    return session


def csrf_matches(session: AdminSession, csrf_token: str) -> bool:
    return hmac.compare_digest(session.csrf_hash, token_hash(csrf_token))


def revoke(db: Session, token: str) -> None:
    db.execute(delete(AdminSession).where(AdminSession.token_hash == token_hash(token)))


def revoke_all(db: Session) -> None:
    db.execute(delete(AdminSession))
    db.execute(delete(LoginChallenge))


def purge_expired(db: Session, now: float) -> None:
    db.execute(
        delete(AdminSession).where(
            (AdminSession.last_seen_at < now - IDLE_TIMEOUT)
            | (AdminSession.created_at < now - ABSOLUTE_TIMEOUT)
        )
    )
    db.execute(delete(LoginChallenge).where(LoginChallenge.expires_at < now))
