from datetime import date

from pydantic import BaseModel


class DayViews(BaseModel):
    day: date
    views: int


class PathViews(BaseModel):
    path: str
    views: int


class ReferrerViews(BaseModel):
    host: str
    views: int


class Stats(BaseModel):
    start: date
    end: date
    days: list[DayViews]
    paths: list[PathViews]
    referrers: list[ReferrerViews]
