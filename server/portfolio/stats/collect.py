import re
from collections import deque
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlsplit

from sqlalchemy import delete
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from portfolio.models import PageView

RETENTION_DAYS = 400
HITS_PER_MINUTE = 60
TRACKED_ADDRESSES = 10_000

BOTS = re.compile(
    r"bot|crawl|spider|slurp|headless|preview|curl|wget|python-requests|python-httpx"
    r"|httpclient|go-http|monitor|scan|lighthouse",
    re.IGNORECASE,
)
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
PAGES = re.compile(rf"/|/blog|/(?:projects|blog)/{SLUG}")
HOST = re.compile(r"[a-z0-9.-]{1,253}")


def is_bot(user_agent: str) -> bool:
    return not user_agent.strip() or BOTS.search(user_agent) is not None


def page_of(path: str) -> str | None:
    bare = path.split("?", 1)[0].split("#", 1)[0]
    bare = bare.rstrip("/") or "/"
    fits = path.startswith("/") and len(bare) <= 220 and PAGES.fullmatch(bare)
    return bare if fits else None


def referrer_host(referrer: str, own_host: str | None) -> str:
    try:
        parts = urlsplit(referrer)
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or host == own_host or not HOST.fullmatch(host):
        return ""
    return host


def day_of(now: float) -> date:
    return datetime.fromtimestamp(now, UTC).date()


def count_view(db: Session, day: date, path: str, host: str) -> None:
    statement = insert(PageView).values(day=day, path=path, referrer_host=host, views=1)
    db.execute(
        statement.on_conflict_do_update(
            index_elements=["day", "path", "referrer_host"],
            set_={"views": PageView.views + 1},
        )
    )


def purge_old_views(db: Session, today: date) -> None:
    db.execute(delete(PageView).where(PageView.day < today - timedelta(days=RETENTION_DAYS)))


class RateLimit:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}

    def allows(self, address: str, now: float) -> bool:
        if len(self._hits) >= TRACKED_ADDRESSES:
            self._forget_idle(now)
        hits = self._hits.setdefault(address, deque())
        while hits and now - hits[0] >= 60:
            hits.popleft()
        if len(hits) >= HITS_PER_MINUTE:
            return False
        hits.append(now)
        return True

    def _forget_idle(self, now: float) -> None:
        self._hits = {key: hits for key, hits in self._hits.items() if now - hits[-1] < 60}
        if len(self._hits) >= TRACKED_ADDRESSES:
            self._hits.clear()
