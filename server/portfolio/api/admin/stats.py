from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from portfolio.api.deps import SessionDep
from portfolio.auth.deps import Now, require_session
from portfolio.models import PageView
from portfolio.schemas.stats import DayViews, PathViews, ReferrerViews, Stats
from portfolio.stats.collect import RETENTION_DAYS, day_of

DEFAULT_DAYS = 30
TOP = 10

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_session)])


@router.get("/stats")
def read_stats(
    session: SessionDep,
    now: Now,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
) -> Stats:
    end = end or day_of(now)
    if start is None:
        start = date.fromordinal(max(end.toordinal() - DEFAULT_DAYS + 1, 1))
    length = (end - start).days + 1
    if not 1 <= length <= RETENTION_DAYS:
        raise HTTPException(
            status_code=422, detail=f"Pick a range of 1 to {RETENTION_DAYS} days, oldest first"
        )
    within = PageView.day.between(start, end)
    daily = dict(
        session.execute(
            select(PageView.day, func.sum(PageView.views)).where(within).group_by(PageView.day)
        ).all()
    )
    days = [start + timedelta(days=offset) for offset in range(length)]
    return Stats(
        start=start,
        end=end,
        days=[DayViews(day=day, views=daily.get(day, 0)) for day in days],
        paths=[
            PathViews(path=path, views=views)
            for path, views in _top(session, PageView.path, within)
        ],
        referrers=[
            ReferrerViews(host=host, views=views)
            for host, views in _top(
                session, PageView.referrer_host, within, PageView.referrer_host != ""
            )
        ],
    )


def _top(session: Session, column, *conditions):
    total = func.sum(PageView.views)
    query = select(column, total).where(*conditions).group_by(column)
    return session.execute(query.order_by(total.desc(), column).limit(TOP)).all()
