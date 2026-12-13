from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool

from portfolio.api.deps import SessionDep
from portfolio.api.images import image_read
from portfolio.auth.deps import require_write
from portfolio.media.images import MAX_UPLOAD_BYTES, ImageRejected, store_image
from portfolio.schemas.admin import MediaRead

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_write)])


async def _read_capped(request: Request) -> bytes:
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="The image is larger than 5 MB")
    return bytes(data)


@router.post("/media", status_code=201)
async def upload(
    request: Request, session: SessionDep, alt: Annotated[str, Query(max_length=255)] = ""
) -> MediaRead:
    data = await _read_capped(request)
    media_dir = request.app.state.settings.media_dir
    try:
        asset = await run_in_threadpool(store_image, session, media_dir, data, alt.strip())
    except ImageRejected as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return MediaRead(id=asset.id, **image_read(asset).model_dump())
