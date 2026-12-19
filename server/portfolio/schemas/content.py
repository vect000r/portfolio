from datetime import date
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    TypeAdapter,
    model_validator,
)


def _web_url(value: str) -> str:
    if value:
        TypeAdapter(HttpUrl).validate_python(value)
    return value


WebUrl = Annotated[str, Field(max_length=500), AfterValidator(_web_url)]


class ProjectLinks(BaseModel):
    live_url: WebUrl = ""
    github_url: WebUrl = ""

    @model_validator(mode="after")
    def require_a_link(self) -> Self:
        if not (self.live_url or self.github_url):
            raise ValueError("a project needs a live URL or a GitHub URL")
        return self


class Read(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ImageRead(BaseModel):
    url: str
    width: int
    height: int
    alt: str


class SiteRead(Read):
    site_title: str
    hero_kicker: str
    hero_headline: str
    hero_lede: str
    hero_photo: ImageRead | None
    about_md: str
    contact_email: str | None
    github_url: str | None
    linkedin_url: str | None


class ProjectRead(Read):
    title: str
    slug: str
    short_description: str
    description: str
    description_html: str
    image: ImageRead | None
    live_url: str | None
    github_url: str | None
    tags: list[str]


class SkillRead(Read):
    name: str


class ExperienceRead(Read):
    company: str
    role: str
    description: str
    start_date: date
    end_date: date | None
    technologies: list[str]
    location: str


class EducationRead(Read):
    school: str
    degree: str
    field_of_study: str
    start_date: date
    end_date: date | None
    description: str
    location: str
