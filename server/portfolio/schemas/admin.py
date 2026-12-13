from datetime import date
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from portfolio.schemas.content import (
    EducationRead,
    ExperienceRead,
    ImageRead,
    ProjectLinks,
    ProjectRead,
    SkillRead,
    WebUrl,
)

EMAIL_PATTERN = r"^([^@\s?&]+@[^@\s?&]+\.[^@\s?&]+)?$"
SLUG_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"

Id = Annotated[int, Field(ge=1, le=2**63 - 1)]
Name = Annotated[str, StringConstraints(min_length=1, max_length=120)]
LongName = Annotated[str, StringConstraints(min_length=1, max_length=160)]
Line = Annotated[str, StringConstraints(max_length=120)]
LongText = Annotated[str, StringConstraints(max_length=20_000)]
Tags = Annotated[
    list[Annotated[str, StringConstraints(min_length=1, max_length=40)]],
    Field(max_length=20),
    AfterValidator(lambda tags: list(dict.fromkeys(tags))),
]


class Write(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProjectWrite(ProjectLinks, Write):
    title: Name
    slug: Annotated[str, StringConstraints(max_length=120, pattern=SLUG_PATTERN)]
    short_description: Annotated[str, StringConstraints(min_length=1, max_length=300)]
    description: LongText = ""
    image_id: Id | None = None
    tags: Tags = []


class SkillWrite(Write):
    name: Annotated[str, StringConstraints(min_length=1, max_length=80)]


class Period(Write):
    start_date: date
    end_date: date | None = None

    @model_validator(mode="after")
    def end_follows_start(self) -> Self:
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("the end date is before the start date")
        return self


class ExperienceWrite(Period):
    company: Name
    role: Name
    description: LongText = ""
    technologies: Tags = []
    location: Line = ""


class EducationWrite(Period):
    school: LongName
    degree: LongName
    field_of_study: Annotated[str, StringConstraints(max_length=160)] = ""
    description: LongText = ""
    location: Line = ""


class SiteWrite(Write):
    site_title: Line = ""
    hero_kicker: Line = ""
    hero_headline: Annotated[str, StringConstraints(max_length=200)] = ""
    hero_lede: Annotated[str, StringConstraints(max_length=2000)] = ""
    hero_photo_id: Id | None = None
    about_md: LongText = ""
    contact_email: Annotated[str, StringConstraints(max_length=254, pattern=EMAIL_PATTERN)] = ""
    github_url: WebUrl = ""
    linkedin_url: WebUrl = ""


class Listed(BaseModel):
    id: int
    order: int
    is_demo: bool


class ProjectAdmin(ProjectRead, Listed):
    image_id: int | None


class SkillAdmin(SkillRead, Listed):
    pass


class ExperienceAdmin(ExperienceRead, Listed):
    pass


class EducationAdmin(EducationRead, Listed):
    pass


class SiteAdmin(SiteWrite):
    model_config = ConfigDict(from_attributes=True)

    hero_photo: ImageRead | None = None


class DemoStatus(BaseModel):
    demo: bool


class Order(Write):
    ids: list[int]


class MediaRead(ImageRead):
    id: int
