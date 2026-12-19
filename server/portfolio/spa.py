from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from portfolio.api.deps import SessionDep
from portfolio.auth.deps import Now
from portfolio.seo import pages
from portfolio.seo.routes import origin_of

RESERVED_PREFIXES = ("api", "media", "assets")
RESERVED_PATHS = ("blog/rss.xml",)
ADMIN_PREFIX = "admin"
REVALIDATE = {"Cache-Control": "no-cache"}


def mount_spa(app: FastAPI, dist: Path) -> None:
    root = dist.resolve()

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(path: str, request: Request, db: SessionDep, now: Now) -> Response:
        asset = _built_file(root, path)
        if asset is not None and asset.name != "index.html":
            return FileResponse(asset)
        index = root / "index.html"
        if _is_reserved(path) or not index.is_file():
            raise HTTPException(status_code=404)
        document = index.read_text(encoding="utf-8")
        if _first_segment(path) == ADMIN_PREFIX:
            return HTMLResponse(document, headers=REVALIDATE)
        route = "" if asset == index else path
        page = pages.find(db, route, datetime.fromtimestamp(now, UTC))
        if page is None:
            return HTMLResponse(document, status_code=404, headers=REVALIDATE)
        return HTMLResponse(pages.inject(document, page, origin_of(request)), headers=REVALIDATE)


def _built_file(root: Path, path: str) -> Path | None:
    try:
        requested = (root / path).resolve()
        if requested.is_relative_to(root) and requested.is_file():
            return requested
    except (OSError, ValueError):
        return None
    return None


def _first_segment(path: str) -> str:
    return path.split("/", 1)[0]


def _is_reserved(path: str) -> bool:
    return _first_segment(path) in RESERVED_PREFIXES or path in RESERVED_PATHS
