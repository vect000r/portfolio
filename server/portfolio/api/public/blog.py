import math
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from portfolio.api.deps import SessionDep
from portfolio.api.images import image_read
from portfolio.auth.deps import Now
from portfolio.blog import queries, rss
from portfolio.models import Post, SiteSettings
from portfolio.schemas.blog import Page, PostPage, PostRead, PostSummary, TagCount, TagRead

PAGE_SIZE = 10
WORDS_PER_MINUTE = 200

router = APIRouter(prefix="/api/blog")
feed = APIRouter()


def _moment(now: Now) -> datetime:
    return datetime.fromtimestamp(now, UTC)


Moment = Annotated[datetime, Depends(_moment)]


def _values(post: Post) -> dict:
    return {
        "slug": post.slug,
        "title": post.title,
        "summary": post.summary,
        "publish_at": post.publish_at,
        "cover": image_read(post.cover),
        "tags": [TagRead(name=tag.name, slug=tag.slug) for tag in post.tags],
        "reading_minutes": max(1, math.ceil(len(post.body_md.split()) / WORDS_PER_MINUTE)),
    }


@router.get("/posts")
def posts(
    db: SessionDep,
    now: Moment,
    tag: Annotated[str | None, Query(max_length=60)] = None,
    page: Page = 1,
) -> PostPage:
    query = queries.newest_first(now, tag)
    total = queries.count(db, query)
    rows = db.scalars(query.limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)).all()
    return PostPage(
        items=[PostSummary(**_values(post)) for post in rows],
        page=page,
        pages=math.ceil(total / PAGE_SIZE),
        total=total,
    )


@router.get("/posts/{slug}")
def post(slug: str, db: SessionDep, now: Moment) -> PostRead:
    found = db.scalar(queries.newest_first(now).where(Post.slug == slug))
    if found is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return PostRead(**_values(found), body_html=found.body_html)


@router.get("/tags")
def tags(db: SessionDep, now: Moment) -> list[TagCount]:
    return [
        TagCount(name=name, slug=slug, posts=total)
        for name, slug, total in queries.tags_in_use(db, now)
    ]


@feed.api_route("/blog/rss.xml", methods=["GET", "HEAD"], include_in_schema=False)
def rss_feed(request: Request, db: SessionDep, now: Moment) -> Response:
    origin = request.app.state.settings.public_origin or str(request.base_url)
    site = db.get(SiteSettings, 1) or SiteSettings()
    title = site.site_title or request.url.hostname or "Blog"
    body = rss.build(
        db.scalars(queries.newest_first(now).limit(rss.FEED_SIZE)).all(),
        origin.rstrip("/"),
        title,
        site.hero_lede or title,
    )
    return Response(body, media_type="application/rss+xml; charset=utf-8")
