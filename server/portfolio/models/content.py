from datetime import UTC, date, datetime

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from portfolio.db import Base


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    path: Mapped[str] = mapped_column(String(255), unique=True)
    mime: Mapped[str] = mapped_column(String(64))
    width: Mapped[int]
    height: Mapped[int]
    alt: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))


class Ordered:
    id: Mapped[int] = mapped_column(primary_key=True)
    order: Mapped[int] = mapped_column(default=0)
    is_demo: Mapped[bool] = mapped_column(default=False)


class Project(Ordered, Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint("live_url != '' OR github_url != ''", name="has_link"),)

    title: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    short_description: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text, default="")
    image_id: Mapped[int | None] = mapped_column(ForeignKey("media_assets.id", ondelete="SET NULL"))
    live_url: Mapped[str] = mapped_column(String(500), default="")
    github_url: Mapped[str] = mapped_column(String(500), default="")
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    image: Mapped[MediaAsset | None] = relationship(lazy="joined")


class Skill(Ordered, Base):
    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(80), unique=True)


class Experience(Ordered, Base):
    __tablename__ = "experiences"

    company: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    technologies: Mapped[list[str]] = mapped_column(JSON, default=list)
    location: Mapped[str] = mapped_column(String(120), default="")


class Education(Ordered, Base):
    __tablename__ = "educations"

    school: Mapped[str] = mapped_column(String(160))
    degree: Mapped[str] = mapped_column(String(160))
    field_of_study: Mapped[str] = mapped_column(String(160), default="")
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    description: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(120), default="")


class SiteSettings(Base):
    __tablename__ = "site_settings"
    __table_args__ = (CheckConstraint("id = 1", name="single_row"),)

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    site_title: Mapped[str] = mapped_column(String(120), default="")
    hero_kicker: Mapped[str] = mapped_column(String(120), default="")
    hero_headline: Mapped[str] = mapped_column(String(200), default="")
    hero_lede: Mapped[str] = mapped_column(Text, default="")
    hero_photo_id: Mapped[int | None] = mapped_column(
        ForeignKey("media_assets.id", ondelete="SET NULL")
    )
    about_md: Mapped[str] = mapped_column(Text, default="")
    contact_email: Mapped[str] = mapped_column(String(254), default="")
    github_url: Mapped[str] = mapped_column(String(500), default="")
    linkedin_url: Mapped[str] = mapped_column(String(500), default="")

    hero_photo: Mapped[MediaAsset | None] = relationship(lazy="joined")
