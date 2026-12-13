from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.api.deps import SessionDep
from portfolio.models import Education, Experience, MediaAsset, Project, SiteSettings, Skill
from portfolio.schemas.content import (
    EducationRead,
    ExperienceRead,
    ImageRead,
    ProjectRead,
    SiteRead,
    SkillRead,
)

router = APIRouter(prefix="/api")


def _image(asset: MediaAsset | None) -> ImageRead | None:
    if asset is None:
        return None
    return ImageRead(
        url=f"/media/{asset.path}", width=asset.width, height=asset.height, alt=asset.alt
    )


def _public_email(address: str) -> str | None:
    if not address or address.lower().endswith(".invalid"):
        return None
    return address


def _ordered(session: Session, model):
    return session.scalars(select(model).order_by(model.order, model.id)).all()


def _project(project: Project) -> ProjectRead:
    return ProjectRead(
        title=project.title,
        slug=project.slug,
        short_description=project.short_description,
        description=project.description,
        image=_image(project.image),
        live_url=project.live_url or None,
        github_url=project.github_url or None,
        tags=project.tags,
    )


@router.get("/site")
def site(session: SessionDep, request: Request) -> SiteRead:
    row = session.get(SiteSettings, 1) or SiteSettings()
    fallback_email = request.app.state.settings.contact_email
    return SiteRead(
        site_title=row.site_title or "",
        hero_kicker=row.hero_kicker or "",
        hero_headline=row.hero_headline or "",
        hero_lede=row.hero_lede or "",
        hero_photo=_image(row.hero_photo),
        about_md=row.about_md or "",
        contact_email=_public_email(row.contact_email or fallback_email),
        github_url=row.github_url or None,
        linkedin_url=row.linkedin_url or None,
    )


@router.get("/projects")
def projects(session: SessionDep) -> list[ProjectRead]:
    return [_project(project) for project in _ordered(session, Project)]


@router.get("/projects/{slug}")
def project(slug: str, session: SessionDep) -> ProjectRead:
    found = session.scalar(select(Project).where(Project.slug == slug))
    if found is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project(found)


@router.get("/skills")
def skills(session: SessionDep) -> list[SkillRead]:
    return _ordered(session, Skill)


@router.get("/experience")
def experience(session: SessionDep) -> list[ExperienceRead]:
    return _ordered(session, Experience)


@router.get("/education")
def education(session: SessionDep) -> list[EducationRead]:
    return _ordered(session, Education)
