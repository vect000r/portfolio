import time
from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, Request

from portfolio.api.deps import SessionDep as Database
from portfolio.auth import sessions
from portfolio.auth.models import AdminSession

SESSION_COOKIE = "__Host-session"
CSRF_COOKIE = "__Host-csrf"
CHALLENGE_COOKIE = "__Host-login"


def current_time(request: Request) -> float:
    return getattr(request.app.state, "clock", time.time)()


Now = Annotated[float, Depends(current_time)]


def same_origin(request: Request, origin: Annotated[str | None, Header()] = None) -> None:
    configured = request.app.state.settings.public_origin
    expected = configured or f"{request.url.scheme}://{request.headers.get('host', '')}"
    if origin != expected.rstrip("/"):
        raise HTTPException(status_code=403, detail="Origin not allowed")


def require_session(
    db: Database,
    now: Now,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> AdminSession:
    session = sessions.resolve(db, token, now) if token else None
    db.commit()
    if session is None:
        raise HTTPException(status_code=401, detail="Sign in required")
    return session


SignedIn = Annotated[AdminSession, Depends(require_session)]


def require_write(
    session: SignedIn,
    _origin: Annotated[None, Depends(same_origin)],
    csrf_header: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
    csrf_cookie: Annotated[str | None, Cookie(alias=CSRF_COOKIE)] = None,
) -> AdminSession:
    if not csrf_header or csrf_header != csrf_cookie:
        raise HTTPException(status_code=403, detail="CSRF token missing or wrong")
    if not sessions.csrf_matches(session, csrf_header):
        raise HTTPException(status_code=403, detail="CSRF token missing or wrong")
    return session
