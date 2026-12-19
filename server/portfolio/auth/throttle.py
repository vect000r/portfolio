import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import Engine, delete
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from portfolio.auth.models import LoginThrottle


@dataclass(frozen=True)
class Limit:
    failures: int
    window: float
    lockout: float
    max_lockout: float = 24 * 60 * 60


IP_LIMIT = Limit(failures=5, window=15 * 60, lockout=15 * 60)
ACCOUNT_LIMIT = Limit(failures=200, window=60 * 60, lockout=5 * 60, max_lockout=5 * 60)
RETENTION = 24 * 60 * 60
ACCOUNT_KEY = "account"
PURGE_INTERVAL = 60 * 60

logger = logging.getLogger("uvicorn.error")


def limits_for(ip_hash: str) -> dict[str, Limit]:
    return {f"ip:{ip_hash}": IP_LIMIT, ACCOUNT_KEY: ACCOUNT_LIMIT}


def seconds_locked(db: Session, limits: dict[str, Limit], now: float) -> float:
    rows = [db.get(LoginThrottle, key) for key in limits]
    return max([row.locked_until - now for row in rows if row] + [0])


def record_failure(db: Session, limits: dict[str, Limit], now: float) -> None:
    purge_expired(db, now)
    for key, limit in limits.items():
        row = db.get(LoginThrottle, key)
        if row is None:
            row = LoginThrottle(key=key, failures=[], level=0, locked_until=0, updated_at=now)
            db.add(row)
        recent = [at for at in row.failures if now - at < limit.window] + [now]
        row.updated_at = now
        if row.level or len(recent) >= limit.failures:
            row.level += 1
            row.locked_until = now + min(limit.lockout * 2 ** (row.level - 1), limit.max_lockout)
            recent = []
        row.failures = recent


def clear(db: Session, limits: dict[str, Limit]) -> None:
    db.execute(delete(LoginThrottle).where(LoginThrottle.key.in_(limits)))


def purge_expired(db: Session, now: float) -> None:
    db.execute(
        delete(LoginThrottle).where(
            LoginThrottle.updated_at < now - RETENTION, LoginThrottle.locked_until < now
        )
    )


async def keep_purging(engine: Engine, clock: Callable[[], float]) -> None:
    while True:
        try:
            await asyncio.to_thread(_purge_once, engine, clock())
        except SQLAlchemyError:
            logger.exception("Purging old login failures failed")
        await asyncio.sleep(PURGE_INTERVAL)


def _purge_once(engine: Engine, now: float) -> None:
    with Session(engine) as db:
        purge_expired(db, now)
        db.commit()
