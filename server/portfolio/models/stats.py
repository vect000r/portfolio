from datetime import date

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from portfolio.db import Base


class PageView(Base):
    __tablename__ = "page_views"

    day: Mapped[date] = mapped_column(primary_key=True)
    path: Mapped[str] = mapped_column(String(220), primary_key=True)
    referrer_host: Mapped[str] = mapped_column(String(253), primary_key=True)
    views: Mapped[int]
