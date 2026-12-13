from datetime import UTC, datetime
from functools import lru_cache
from xml.etree import ElementTree

from fastapi import APIRouter, Request, Response
from sqlalchemy import select

from portfolio.api.deps import SessionDep
from portfolio.auth.deps import Now
from portfolio.blog import queries
from portfolio.media.cards import ascii_card
from portfolio.models import Project, SiteSettings
from portfolio.seo.pages import FALLBACK_TITLE

SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
OG_SIZE = (1200, 630)
READ = ["GET", "HEAD"]

router = APIRouter(include_in_schema=False)


def origin_of(request: Request) -> str:
    return (request.app.state.settings.public_origin or str(request.base_url)).rstrip("/")


@router.api_route("/robots.txt", methods=READ)
def robots(request: Request) -> Response:
    lines = (
        "User-agent: *",
        "Disallow: /admin",
        "Disallow: /api/admin",
        f"Sitemap: {origin_of(request)}/sitemap.xml",
    )
    return Response("\n".join(lines) + "\n", media_type="text/plain")


@router.api_route("/sitemap.xml", methods=READ)
def sitemap(request: Request, db: SessionDep, now: Now) -> Response:
    origin = origin_of(request)
    urlset = ElementTree.Element("urlset", xmlns=SITEMAP_NAMESPACE)
    for path in ("/", "/blog"):
        _add(urlset, f"{origin}{path}")
    for slug in db.scalars(select(Project.slug).order_by(Project.order, Project.id)):
        _add(urlset, f"{origin}/projects/{slug}")
    for post in db.scalars(queries.newest_first(datetime.fromtimestamp(now, UTC))):
        _add(urlset, f"{origin}/blog/{post.slug}", post.updated_at)
    body = ElementTree.tostring(urlset, encoding="utf-8", xml_declaration=True)
    return Response(body, media_type="application/xml")


def _add(urlset: ElementTree.Element, location: str, changed: datetime | None = None) -> None:
    url = ElementTree.SubElement(urlset, "url")
    ElementTree.SubElement(url, "loc").text = location
    if changed is not None:
        ElementTree.SubElement(url, "lastmod").text = changed.date().isoformat()


@lru_cache(maxsize=4)
def _og_card(title: str) -> bytes:
    return ascii_card(title, title, OG_SIZE)


@router.api_route("/og.png", methods=READ)
def og_image(db: SessionDep) -> Response:
    site = db.get(SiteSettings, 1) or SiteSettings()
    return Response(
        _og_card(site.site_title or FALLBACK_TITLE),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )
