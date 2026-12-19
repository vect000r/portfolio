import math
import threading
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from portfolio.api.deps import reject_broken_text
from portfolio.auth import login, sessions
from portfolio.auth.deps import (
    CHALLENGE_COOKIE,
    CSRF_COOKIE,
    SESSION_COOKIE,
    Database,
    Now,
    SignedIn,
    require_write,
    same_origin,
)
from portfolio.auth.models import AdminUser
from portfolio.auth.passwords import MAX_PASSWORD_LENGTH
from portfolio.auth.secrets import AdminNotConfigured, require_keys
from portfolio.clientip import client_address

REJECTED = "Invalid username, password or code"

router = APIRouter(prefix="/api/admin")
_one_attempt_at_a_time = threading.Lock()
ATTEMPT = [Depends(same_origin), Depends(reject_broken_text)]


class Credentials(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=MAX_PASSWORD_LENGTH)


class SecondFactor(BaseModel):
    code: str = Field(max_length=64)


class CurrentAdmin(BaseModel):
    username: str


@router.post("/login", status_code=204, dependencies=ATTEMPT)
def log_in(
    credentials: Credentials, request: Request, response: Response, db: Database, now: Now
) -> None:
    challenge = _attempt(
        request,
        lambda settings, ip: login.check_password(
            db, settings, credentials.username, credentials.password, ip, now
        ),
    )
    _set_cookie(response, CHALLENGE_COOKIE, challenge, max_age=login.CHALLENGE_LIFETIME)


@router.post("/login/code", status_code=204, dependencies=ATTEMPT)
def log_in_with_code(
    factor: SecondFactor,
    request: Request,
    response: Response,
    db: Database,
    now: Now,
    challenge: Annotated[str | None, Cookie(alias=CHALLENGE_COOKIE)] = None,
) -> None:
    session_token, csrf_token = _attempt(
        request,
        lambda settings, ip: login.check_code(db, settings, challenge or "", factor.code, ip, now),
    )
    _delete_cookie(response, CHALLENGE_COOKIE)
    _set_cookie(response, SESSION_COOKIE, session_token, max_age=sessions.ABSOLUTE_TIMEOUT)
    _set_cookie(response, CSRF_COOKIE, csrf_token, max_age=sessions.ABSOLUTE_TIMEOUT, readable=True)


@router.get("/session")
def current_session(session: SignedIn, db: Database) -> CurrentAdmin:
    return CurrentAdmin(username=db.get(AdminUser, session.user_id).username)


@router.post("/logout", status_code=204, dependencies=[Depends(require_write)])
def log_out(
    response: Response,
    db: Database,
    token: Annotated[str, Cookie(alias=SESSION_COOKIE)],
) -> None:
    sessions.revoke(db, token)
    db.commit()
    _delete_cookie(response, SESSION_COOKIE)
    _delete_cookie(response, CSRF_COOKIE)


def _attempt(request: Request, check):
    settings = request.app.state.settings
    ip = client_address(request)
    try:
        require_keys(settings)
        with _one_attempt_at_a_time:
            return check(settings, ip)
    except AdminNotConfigured as error:
        raise HTTPException(status_code=503, detail="Admin is not configured") from error
    except login.LoginRejected as error:
        raise HTTPException(status_code=401, detail=REJECTED) from error
    except login.LoginLocked as error:
        raise HTTPException(
            status_code=429,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(math.ceil(error.retry_after))},
        ) from error


def _set_cookie(
    response: Response, name: str, value: str, max_age: int, readable: bool = False
) -> None:
    response.set_cookie(
        name, value, max_age=max_age, secure=True, httponly=not readable, samesite="strict"
    )


def _delete_cookie(response: Response, name: str) -> None:
    response.delete_cookie(name, secure=True, samesite="strict")
