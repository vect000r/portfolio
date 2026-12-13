import re
import unicodedata

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from portfolio.models import Tag, post_tags

SPELLED = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "ß": "ss", "+": " plus ", "#": " sharp "})


def slugify(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name.casefold().translate(SPELLED))
    ascii_only = plain.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")[:48] or "tag"


def resolve(db: Session, names: list[str]) -> list[Tag]:
    existing = db.scalars(select(Tag)).all()
    by_name = {tag.name.casefold(): tag for tag in existing}
    slugs = {tag.slug for tag in existing}
    chosen = {}
    for name in names:
        key = name.casefold()
        tag = by_name.get(key)
        if tag is None:
            tag = by_name[key] = Tag(name=name, slug=_free_slug(slugify(name), slugs))
            slugs.add(tag.slug)
        tag.is_demo = False
        chosen[key] = tag
    return list(chosen.values())


def _free_slug(base: str, taken: set[str]) -> str:
    slug, number = base, 1
    while slug in taken:
        number += 1
        slug = f"{base}-{number}"
    return slug


def prune_unused(db: Session) -> None:
    db.execute(delete(Tag).where(Tag.id.not_in(select(post_tags.c.tag_id))))
