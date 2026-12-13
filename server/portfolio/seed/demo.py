import json
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from portfolio.blog import tags as blog_tags
from portfolio.media.cards import ascii_card
from portfolio.media.images import store_image
from portfolio.models import (
    Education,
    Experience,
    MediaAsset,
    Post,
    Project,
    SiteSettings,
    Skill,
    Tag,
    post_tags,
)
from portfolio.schemas.admin import EducationWrite, ExperienceWrite, ProjectWrite, SkillWrite
from portfolio.schemas.blog import PostWrite
from portfolio.settings import Settings

SEED_FILE = Path(__file__).with_name("demo.json")
ALT_PREFIX = "Demo image: "
DEMO_MODELS = (Project, Skill, Experience, Education, Post, Tag)


def load() -> dict:
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def has_demo(db: Session) -> bool:
    return any(db.scalar(select(model.id).where(model.is_demo).limit(1)) for model in DEMO_MODELS)


def seed(db: Session, settings: Settings, now: datetime | None = None) -> bool:
    if has_demo(db):
        return False
    now = now or datetime.now(UTC)
    data = load()
    projects = _unused(db, Project.slug, data["projects"], "slug")
    posts = _unused(db, Post.slug, data["posts"], "slug")
    images = {
        item["slug"]: _image(db, settings.media_dir, item["title"]) for item in projects + posts
    }
    _add_skills(db, data["skills"])
    _add_projects(db, projects, images)
    _add_history(db, data, now.date())
    _add_posts(db, posts, images, now)
    _fill_site(db, data["site"])
    db.commit()
    _hand_to_data_owner(settings)
    return True


def purge(db: Session, settings: Settings) -> int:
    candidates = _demo_media(db)
    removed = 0
    for model in (Project, Skill, Experience, Education, Post):
        for row in db.scalars(select(model).where(model.is_demo)).unique().all():
            db.delete(row)
            removed += 1
    db.flush()
    used_tags = select(post_tags.c.tag_id)
    removed += db.execute(delete(Tag).where(Tag.is_demo, Tag.id.not_in(used_tags))).rowcount
    _clear_site(db, load()["site"])
    db.flush()
    unused = [asset for asset in candidates if not _in_use(db, asset)]
    paths = [settings.media_dir / asset.path for asset in unused]
    for asset in unused:
        db.delete(asset)
    db.commit()
    for path in paths:
        path.unlink(missing_ok=True)
    return removed


def _unused(db: Session, column, items: list[dict], key: str) -> list[dict]:
    taken = set(db.scalars(select(column)))
    return [item for item in items if item[key] not in taken]


def _image(db: Session, media_dir: Path, title: str) -> int:
    return store_image(db, media_dir, ascii_card(title, "DEMO"), f"{ALT_PREFIX}{title}").id


def _next_order(db: Session, model) -> int:
    last = db.scalar(select(func.max(model.order)))
    return 0 if last is None else last + 1


def _add_ordered(db: Session, model, rows: list[dict]) -> None:
    start = _next_order(db, model)
    db.add_all(model(**row, order=start + index, is_demo=True) for index, row in enumerate(rows))


def _add_skills(db: Session, names: list[str]) -> None:
    taken = set(db.scalars(select(Skill.name)))
    rows = [SkillWrite(name=name).model_dump() for name in names if name not in taken]
    _add_ordered(db, Skill, rows)


def _add_projects(db: Session, projects: list[dict], images: dict[str, int]) -> None:
    rows = [ProjectWrite(**item, image_id=images[item["slug"]]).model_dump() for item in projects]
    _add_ordered(db, Project, rows)


def _years_ago(today: date, years: int | None, month: int) -> date | None:
    return None if years is None else date(today.year - years, month, 1)


def _dated(item: dict, today: date) -> dict:
    values = dict(item)
    values["start_date"] = _years_ago(today, values.pop("start_years_ago"), 1)
    values["end_date"] = _years_ago(today, values.pop("end_years_ago"), 9)
    return values


def _add_history(db: Session, data: dict, today: date) -> None:
    for model, schema, key in (
        (Experience, ExperienceWrite, "experience"),
        (Education, EducationWrite, "education"),
    ):
        _add_ordered(db, model, [schema(**_dated(item, today)).model_dump() for item in data[key]])


def _add_posts(db: Session, posts: list[dict], images: dict[str, int], now: datetime) -> None:
    names = list(dict.fromkeys(name for item in posts for name in item["tags"]))
    tags = {tag.name.casefold(): tag for tag in blog_tags.resolve(db, names)}
    for tag in tags.values():
        if tag.id is None:
            tag.is_demo = True
    for item in posts:
        values = dict(item)
        days = values.pop("published_days_ago")
        published_at = None if days is None else now - timedelta(days=days)
        body = PostWrite(
            **values,
            cover_media_id=images[values["slug"]],
            status="draft" if days is None else "published",
            publish_at=published_at,
        )
        post = Post(**body.model_dump(exclude={"tags"}), is_demo=True)
        post.tags = [tags[name.casefold()] for name in body.tags]
        post.updated_at = published_at or now
        db.add(post)


def _fill_site(db: Session, copy: dict[str, str]) -> None:
    row = db.get(SiteSettings, 1)
    if row is None:
        row = SiteSettings(id=1)
        db.add(row)
    for name, value in copy.items():
        if not getattr(row, name):
            setattr(row, name, value)


def _clear_site(db: Session, copy: dict[str, str]) -> None:
    row = db.get(SiteSettings, 1)
    if row is None:
        return
    for name, value in copy.items():
        if getattr(row, name) == value:
            setattr(row, name, "")


def _demo_media(db: Session) -> list[MediaAsset]:
    attached = select(Project.image_id).where(Project.is_demo, Project.image_id.is_not(None))
    covers = select(Post.cover_media_id).where(Post.is_demo, Post.cover_media_id.is_not(None))
    query = select(MediaAsset).where(
        MediaAsset.id.in_(attached)
        | MediaAsset.id.in_(covers)
        | MediaAsset.alt.startswith(ALT_PREFIX)
    )
    return list(db.scalars(query))


def _in_use(db: Session, asset: MediaAsset) -> bool:
    url = f"/media/{asset.path}"
    queries = (
        select(Project.id).where(Project.image_id == asset.id),
        select(Post.id).where(Post.cover_media_id == asset.id),
        select(SiteSettings.id).where(SiteSettings.hero_photo_id == asset.id),
        select(Post.id).where(Post.body_md.contains(url)),
        select(SiteSettings.id).where(SiteSettings.about_md.contains(url)),
    )
    return any(db.scalar(query.limit(1)) is not None for query in queries)


def _hand_to_data_owner(settings: Settings) -> None:
    if os.geteuid() != 0 or not settings.media_dir.is_dir():
        return
    owner = settings.data_dir.stat()
    for path in (settings.media_dir, *settings.media_dir.iterdir()):
        os.chown(path, owner.st_uid, owner.st_gid)
