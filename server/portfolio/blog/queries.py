from datetime import datetime

from sqlalchemy import ColumnElement, Select, and_, func, select
from sqlalchemy.orm import Session

from portfolio.models import Post, Tag, post_tags


def visible(now: datetime) -> ColumnElement[bool]:
    return and_(Post.status == "published", Post.publish_at <= now)


def newest_first(now: datetime, tag: str | None = None) -> Select:
    query = select(Post).where(visible(now))
    if tag is not None:
        query = query.where(Post.tags.any(Tag.slug == tag))
    return query.order_by(Post.publish_at.desc(), Post.id.desc())


def count(db: Session, query: Select) -> int:
    return db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))


def tags_in_use(db: Session, now: datetime) -> list[tuple[str, str, int]]:
    query = (
        select(Tag.name, Tag.slug, func.count(Post.id))
        .join(post_tags, post_tags.c.tag_id == Tag.id)
        .join(Post, Post.id == post_tags.c.post_id)
        .where(visible(now))
        .group_by(Tag.id)
        .order_by(Tag.name)
    )
    return db.execute(query).all()
