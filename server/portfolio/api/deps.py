import json
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


async def reject_broken_text(request: Request) -> None:
    if not await request.body():
        return
    try:
        json.dumps(await request.json(), ensure_ascii=False).encode()
    except UnicodeEncodeError as error:
        raise HTTPException(status_code=422, detail="The text has invalid characters") from error
    except (ValueError, RecursionError) as error:
        raise HTTPException(status_code=422, detail="The body is not valid JSON") from error
