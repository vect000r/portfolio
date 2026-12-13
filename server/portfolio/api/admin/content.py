import json
from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from portfolio.api.deps import SessionDep
from portfolio.api.images import image_read
from portfolio.auth.deps import require_session, require_write
from portfolio.models import (
    Education,
    Experience,
    MediaAsset,
    Project,
    SiteSettings,
    Skill,
)
from portfolio.schemas.admin import (
    EducationAdmin,
    EducationWrite,
    ExperienceAdmin,
    ExperienceWrite,
    Id,
    Order,
    ProjectAdmin,
    ProjectWrite,
    SiteAdmin,
    SiteWrite,
    SkillAdmin,
    SkillWrite,
    Write,
)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_session)])


async def _reject_broken_text(request: Request) -> None:
    if not await request.body():
        return
    try:
        json.dumps(await request.json(), ensure_ascii=False).encode()
    except UnicodeEncodeError as error:
        raise HTTPException(status_code=422, detail="The text has invalid characters") from error


WRITES = [Depends(require_write), Depends(_reject_broken_text)]


def _fields(row, schema: type) -> dict:
    return {name: getattr(row, name) for name in schema.model_fields if hasattr(row, name)}


def _project(project: Project) -> ProjectAdmin:
    values = _fields(project, ProjectAdmin)
    values |= {
        "image": image_read(project.image),
        "live_url": project.live_url or None,
        "github_url": project.github_url or None,
    }
    return ProjectAdmin(**values)


def _plain(schema: type) -> Callable:
    return lambda row: schema(**_fields(row, schema))


def _require_image(session: Session, image_id: int | None) -> None:
    if image_id is not None and session.get(MediaAsset, image_id) is None:
        raise HTTPException(status_code=422, detail="That image does not exist")


def _save(session: Session) -> None:
    try:
        session.commit()
    except IntegrityError as error:
        raise HTTPException(status_code=409, detail="That name or slug is already used") from error


def _find(session: Session, model: type, row_id: int):
    row = session.get(model, row_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    return row


def _register(path: str, model: type, write: type[Write], read: type, present: Callable) -> None:
    def list_rows(session: SessionDep) -> list[read]:
        rows = session.scalars(select(model).order_by(model.order, model.id)).all()
        return [present(row) for row in rows]

    def create_row(body: write, session: SessionDep) -> read:
        values = body.model_dump()
        _require_image(session, values.get("image_id"))
        last = session.scalar(select(func.max(model.order)))
        row = model(**values, order=0 if last is None else last + 1)
        session.add(row)
        _save(session)
        return present(row)

    def reorder_rows(body: Order, session: SessionDep) -> None:
        rows = {row.id: row for row in session.scalars(select(model))}
        if len(body.ids) != len(rows) or set(body.ids) != set(rows):
            raise HTTPException(status_code=422, detail="List every item exactly once")
        for position, row_id in enumerate(body.ids):
            rows[row_id].order = position
        session.commit()

    def update_row(row_id: Id, body: write, session: SessionDep) -> read:
        row = _find(session, model, row_id)
        values = body.model_dump()
        _require_image(session, values.get("image_id"))
        for name, value in values.items():
            setattr(row, name, value)
        row.is_demo = False
        _save(session)
        session.refresh(row)
        return present(row)

    def delete_row(row_id: Id, session: SessionDep) -> None:
        session.delete(_find(session, model, row_id))
        session.commit()

    router.get(path)(list_rows)
    router.post(path, status_code=201, dependencies=WRITES)(create_row)
    router.put(f"{path}/order", status_code=204, dependencies=WRITES)(reorder_rows)
    router.put(f"{path}/{{row_id}}", dependencies=WRITES)(update_row)
    router.delete(f"{path}/{{row_id}}", status_code=204, dependencies=WRITES)(delete_row)


_register("/projects", Project, ProjectWrite, ProjectAdmin, _project)
_register("/skills", Skill, SkillWrite, SkillAdmin, _plain(SkillAdmin))
_register("/experience", Experience, ExperienceWrite, ExperienceAdmin, _plain(ExperienceAdmin))
_register("/education", Education, EducationWrite, EducationAdmin, _plain(EducationAdmin))


def _site(row: SiteSettings) -> SiteAdmin:
    values = {name: getattr(row, name) or "" for name in SiteWrite.model_fields}
    values["hero_photo_id"] = row.hero_photo_id
    return SiteAdmin(**values, hero_photo=image_read(row.hero_photo))


@router.get("/site")
def read_site(session: SessionDep) -> SiteAdmin:
    return _site(session.get(SiteSettings, 1) or SiteSettings())


@router.put("/site", dependencies=WRITES)
def write_site(body: SiteWrite, session: SessionDep) -> SiteAdmin:
    _require_image(session, body.hero_photo_id)
    row = session.get(SiteSettings, 1)
    if row is None:
        row = SiteSettings(id=1)
        session.add(row)
    for name, value in body.model_dump().items():
        setattr(row, name, value)
    session.commit()
    session.refresh(row)
    return _site(row)
