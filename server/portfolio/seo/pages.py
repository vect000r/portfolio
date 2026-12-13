from dataclasses import dataclass
from datetime import datetime
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.blog import queries
from portfolio.models import MediaAsset, Post, Project, SiteSettings

FALLBACK_TITLE = "Portfolio"
DEFAULT_IMAGE = "/og.png"
TITLE_ELEMENT = "<title>"


@dataclass(frozen=True)
class Page:
    path: str
    title: str
    description: str
    image: str = DEFAULT_IMAGE
    kind: str = "website"


def find(db: Session, path: str, now: datetime) -> Page | None:
    site = db.get(SiteSettings, 1) or SiteSettings()
    match path.strip("/").split("/"):
        case [""]:
            return Page(
                "/",
                site.site_title or FALLBACK_TITLE,
                site.hero_headline or site.hero_lede or "",
                _image(site.hero_photo),
            )
        case ["blog"]:
            title = f"Writing, {site.site_title}" if site.site_title else "Writing"
            return Page("/blog", title, site.hero_lede or "")
        case ["projects", slug]:
            return _project(db, slug)
        case ["blog", slug]:
            return _post(db, slug, now)
    return None


def _image(asset: MediaAsset | None) -> str:
    return DEFAULT_IMAGE if asset is None else f"/media/{asset.path}"


def _project(db: Session, slug: str) -> Page | None:
    found = db.scalar(select(Project).where(Project.slug == slug))
    if found is None:
        return None
    return Page(
        f"/projects/{found.slug}", found.title, found.short_description, _image(found.image)
    )


def _post(db: Session, slug: str, now: datetime) -> Page | None:
    found = db.scalar(queries.newest_first(now).where(Post.slug == slug))
    if found is None:
        return None
    path = f"/blog/{found.slug}"
    return Page(path, found.title, found.summary, _image(found.cover), "article")


def inject(document: str, page: Page, origin: str) -> str:
    url = f"{origin}{page.path}"
    tags = [
        _meta("name", "description", page.description),
        _meta("property", "og:description", page.description),
        _meta("property", "og:title", page.title),
        _meta("property", "og:type", page.kind),
        _meta("property", "og:url", url),
        _meta("property", "og:image", f"{origin}{page.image}"),
        _meta("name", "twitter:card", "summary_large_image"),
        f'<link rel="canonical" href="{escape(url)}" data-server-meta />',
    ]
    before, found, rest = document.partition(TITLE_ELEMENT)
    if found:
        _, closing, after = rest.partition("</title>")
        document = f"{before}{TITLE_ELEMENT}{escape(page.title)}{closing}{after}"
    head, closing, body = document.partition("</head>")
    return f"{head}{''.join(tags)}{closing}{body}" if closing else document


def _meta(attribute: str, name: str, content: str) -> str:
    if not content:
        return ""
    return f'<meta {attribute}="{name}" content="{escape(content)}" data-server-meta />'
