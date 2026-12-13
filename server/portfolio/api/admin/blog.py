from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.api.admin.content import WRITES, find_row, require_image, save
from portfolio.api.deps import SessionDep
from portfolio.api.images import image_read
from portfolio.auth.deps import Now, require_session
from portfolio.blog import markdown
from portfolio.blog import tags as blog_tags
from portfolio.models import Post, Tag
from portfolio.schemas.admin import Id
from portfolio.schemas.blog import (
    PostAdmin,
    PostListed,
    PostWrite,
    Preview,
    Rendered,
    TagRead,
)

router = APIRouter(prefix="/api/admin/blog", dependencies=[Depends(require_session)])


def _listed(post: Post) -> dict:
    return {
        "id": post.id,
        "slug": post.slug,
        "title": post.title,
        "status": post.status,
        "publish_at": post.publish_at,
        "updated_at": post.updated_at,
        "is_demo": post.is_demo,
        "tags": [tag.name for tag in post.tags],
    }


def _full(post: Post) -> PostAdmin:
    return PostAdmin(
        **_listed(post),
        summary=post.summary,
        body_md=post.body_md,
        body_html=post.body_html,
        cover_media_id=post.cover_media_id,
        cover=image_read(post.cover),
    )


def _store(db: Session, post: Post, body: PostWrite, now: float) -> PostAdmin:
    require_image(db, body.cover_media_id)
    moment = datetime.fromtimestamp(now, UTC)
    values = body.model_dump(exclude={"tags", "publish_at"})
    publish_at = body.publish_at
    if publish_at is None and body.status == "published":
        publish_at = post.publish_at if post.status == "published" else moment
    with db.no_autoflush:
        for name, value in values.items():
            setattr(post, name, value)
        post.publish_at = publish_at
        post.updated_at = moment
        post.is_demo = False
        post.tags = blog_tags.resolve(db, body.tags)
        db.add(post)
    save(db)
    blog_tags.prune_unused(db)
    db.commit()
    db.refresh(post)
    return _full(post)


@router.get("/posts")
def list_posts(db: SessionDep) -> list[PostListed]:
    rows = db.scalars(select(Post).order_by(Post.updated_at.desc(), Post.id.desc())).all()
    return [PostListed(**_listed(post)) for post in rows]


@router.get("/posts/{post_id}")
def read_post(post_id: Id, db: SessionDep) -> PostAdmin:
    return _full(find_row(db, Post, post_id))


@router.post("/posts", status_code=201, dependencies=WRITES)
def create_post(body: PostWrite, db: SessionDep, now: Now) -> PostAdmin:
    return _store(db, Post(), body, now)


@router.put("/posts/{post_id}", dependencies=WRITES)
def update_post(post_id: Id, body: PostWrite, db: SessionDep, now: Now) -> PostAdmin:
    return _store(db, find_row(db, Post, post_id), body, now)


@router.delete("/posts/{post_id}", status_code=204, dependencies=WRITES)
def delete_post(post_id: Id, db: SessionDep) -> None:
    db.delete(find_row(db, Post, post_id))
    db.flush()
    blog_tags.prune_unused(db)
    db.commit()


@router.get("/tags")
def list_tags(db: SessionDep) -> list[TagRead]:
    rows = db.scalars(select(Tag).order_by(Tag.name)).all()
    return [TagRead(name=tag.name, slug=tag.slug) for tag in rows]


@router.post("/preview", dependencies=WRITES)
def preview(body: Preview) -> Rendered:
    return Rendered(body_html=markdown.render(body.body_md))
