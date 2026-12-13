import re

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

FILE_NAME = re.compile(r"[0-9a-f]{32}\.webp")
HEADERS = {
    "Cache-Control": "public, max-age=31536000, immutable",
    "X-Content-Type-Options": "nosniff",
}

router = APIRouter()


@router.api_route("/media/{name}", methods=["GET", "HEAD"])
def media_file(name: str, request: Request) -> FileResponse:
    path = request.app.state.settings.media_dir / name
    if not FILE_NAME.fullmatch(name) or not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type="image/webp", headers=HEADERS)
