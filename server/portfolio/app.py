import asyncio
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from portfolio.api import public
from portfolio.api.admin import auth, blog, content, media, stats
from portfolio.api.public import blog as public_blog
from portfolio.api.public import stats as hits
from portfolio.auth import throttle
from portfolio.auth.headers import mark_admin_responses_private
from portfolio.db import make_engine
from portfolio.media import routes as media_files
from portfolio.security import add_security_headers
from portfolio.seo import routes as seo
from portfolio.settings import Settings
from portfolio.spa import mount_spa
from portfolio.startup import prepare_database
from portfolio.stats.collect import RateLimit


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        prepare_database(settings)
        app.state.engine = make_engine(settings.database_url)
        clock = getattr(app.state, "clock", time.time)
        purging = asyncio.create_task(throttle.keep_purging(app.state.engine, clock))
        yield
        purging.cancel()
        with suppress(asyncio.CancelledError):
            await purging
        app.state.engine.dispose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.hit_limit = RateLimit()
    app.state.stats_purged_on = None

    @app.get("/api/health")
    def health() -> dict[str, str]:
        try:
            with app.state.engine.connect() as connection:
                connection.execute(text("PRAGMA schema_version")).scalar()
        except SQLAlchemyError:
            raise HTTPException(status_code=503, detail="database unavailable") from None
        return {"status": "ok"}

    app.include_router(public.router)
    app.include_router(public_blog.router)
    app.include_router(public_blog.feed)
    app.include_router(auth.router)
    app.include_router(content.router)
    app.include_router(blog.router)
    app.include_router(media.router)
    app.include_router(stats.router)
    app.include_router(hits.router)
    app.include_router(media_files.router)
    app.include_router(seo.router)
    mark_admin_responses_private(app)
    add_security_headers(app)
    mount_spa(app, settings.web_dist)
    return app
