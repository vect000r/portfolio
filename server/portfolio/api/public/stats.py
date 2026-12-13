from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from portfolio.auth.deps import Now
from portfolio.stats import collect

MAX_BODY_BYTES = 1024

router = APIRouter(prefix="/api/stats")


class Hit(BaseModel):
    path: str = Field(max_length=500)
    referrer: str = Field(default="", max_length=900)


@router.post("/hit", status_code=204)
async def hit(request: Request, now: Now) -> None:
    address = request.headers.get("fly-client-ip") or (
        request.client.host if request.client else ""
    )
    if not request.app.state.hit_limit.allows(address, now):
        raise HTTPException(status_code=429, detail="Too many requests")
    body = await _read_small(request)
    try:
        seen = Hit.model_validate_json(body)
    except ValidationError:
        raise HTTPException(status_code=422, detail="Not a page view") from None
    own = _own_origin(request)
    path = collect.page_of(seen.path)
    if path is None or collect.is_bot(request.headers.get("user-agent", "")):
        return
    if not _same_origin(request, own):
        return
    host = collect.referrer_host(seen.referrer, urlsplit(own).hostname)
    await run_in_threadpool(_store, request, collect.day_of(now), path, host)


async def _read_small(request: Request) -> bytes:
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="The request is too large")
    return bytes(data)


def _own_origin(request: Request) -> str:
    configured = request.app.state.settings.public_origin
    return (configured or f"{request.url.scheme}://{request.headers.get('host', '')}").rstrip("/")


def _same_origin(request: Request, own: str) -> bool:
    site = request.headers.get("sec-fetch-site")
    origin = request.headers.get("origin")
    if site is None and origin is None:
        return False
    return site in (None, "same-origin") and origin in (None, own)


def _store(request: Request, day, path: str, host: str) -> None:
    with Session(request.app.state.engine) as db:
        if request.app.state.stats_purged_on != day:
            collect.purge_old_views(db, day)
        collect.count_view(db, day, path, host)
        db.commit()
    request.app.state.stats_purged_on = day
