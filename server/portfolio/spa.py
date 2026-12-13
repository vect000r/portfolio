from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

RESERVED_PREFIXES = ("api", "media", "assets")
RESERVED_PATHS = ("blog/rss.xml",)


def mount_spa(app: FastAPI, dist: Path) -> None:
    root = dist.resolve()

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(path: str) -> FileResponse:
        requested = (root / path).resolve()
        if requested.is_relative_to(root) and requested.is_file():
            return FileResponse(requested)
        index = root / "index.html"
        if _is_reserved(path) or not index.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


def _is_reserved(path: str) -> bool:
    return path.split("/", 1)[0] in RESERVED_PREFIXES or path in RESERVED_PATHS
