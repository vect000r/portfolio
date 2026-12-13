from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, StringConstraints

from portfolio.schemas.admin import SLUG_PATTERN, Id, Tags, Write
from portfolio.schemas.content import ImageRead

Status = Literal["draft", "published"]
Markdown = Annotated[str, StringConstraints(strip_whitespace=False, max_length=100_000)]


def _in_utc(value: datetime) -> datetime:
    if not 1970 <= value.year <= 9998:
        raise ValueError("the date is out of range")
    return value.astimezone(UTC)


PublishAt = Annotated[AwareDatetime, AfterValidator(_in_utc)]


class PostWrite(Write):
    title: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    slug: Annotated[str, StringConstraints(max_length=120, pattern=SLUG_PATTERN)]
    summary: Annotated[str, StringConstraints(max_length=500)] = ""
    body_md: Markdown = ""
    cover_media_id: Id | None = None
    status: Status = "draft"
    publish_at: PublishAt | None = None
    tags: Tags = []


class Preview(Write):
    body_md: Markdown


class Rendered(BaseModel):
    body_html: str


class TagRead(BaseModel):
    name: str
    slug: str


class TagCount(TagRead):
    posts: int


class PostSummary(BaseModel):
    slug: str
    title: str
    summary: str
    publish_at: datetime
    cover: ImageRead | None
    tags: list[TagRead]
    reading_minutes: int


class PostRead(PostSummary):
    body_html: str


class PostPage(BaseModel):
    items: list[PostSummary]
    page: int
    pages: int
    total: int


class PostListed(BaseModel):
    id: int
    slug: str
    title: str
    status: Status
    publish_at: datetime | None
    updated_at: datetime
    is_demo: bool
    tags: list[str]


class PostAdmin(PostListed):
    summary: str
    body_md: str
    body_html: str
    cover_media_id: int | None
    cover: ImageRead | None


Page = Annotated[int, Field(ge=1, le=10_000)]
