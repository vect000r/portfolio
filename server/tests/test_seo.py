from datetime import UTC, datetime, timedelta
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from portfolio.app import create_app
from portfolio.models import Post, Project, SiteSettings
from portfolio.security import HEADERS

INDEX = "<html><head><title>Portfolio</title></head><body></body></html>"
YESTERDAY = datetime.now(UTC) - timedelta(days=1)
TOMORROW = datetime.now(UTC) + timedelta(days=1)


@pytest.fixture
def site(settings):
    (settings.web_dist / "index.html").write_text(INDEX)
    with TestClient(create_app(settings), base_url="https://testserver") as client:
        with Session(client.app.state.engine) as db:
            db.add(SiteSettings(id=1, site_title="Ada <Example>", hero_headline='Says "hi" & \\1'))
            db.add(Project(title="Board", slug="board", short_description="A board", live_url="u"))
            db.add(_post("seen", "published", YESTERDAY))
            db.add(_post("later", "published", TOMORROW))
            db.add(_post("draft", "draft", None))
            db.commit()
        yield client


def _post(slug, status, publish_at):
    title = f"Post {slug}"
    return Post(slug=slug, title=title, summary="Short", status=status, publish_at=publish_at)


@pytest.mark.parametrize(
    "path", ["/", "/api/site", "/api/nope", "/admin", "/robots.txt", "/assets/app.js", "/nowhere"]
)
def test_every_response_carries_the_security_headers(site, path):
    response = site.get(path)

    for name, value in HEADERS.items():
        assert response.headers[name] == value


def test_transport_security_covers_subdomains(site):
    assert "includeSubDomains" in site.get("/").headers["Strict-Transport-Security"]


def test_a_forged_host_header_never_reaches_public_urls(site):
    for path in ("/robots.txt", "/sitemap.xml", "/blog/rss.xml"):
        response = site.get(path, headers={"Host": "evil.example"})

        assert "evil.example" not in response.text


def test_the_policy_blocks_framing_and_inline_code():
    policy = HEADERS["Content-Security-Policy"]

    assert "frame-ancestors 'none'" in policy
    assert "unsafe" not in policy


def test_home_meta_is_escaped(site):
    text = site.get("/").text

    assert "<title>Ada &lt;Example&gt;</title>" in text
    assert 'content="Says &quot;hi&quot; &amp; \\1"' in text
    assert '<meta property="og:url" content="https://testserver/" data-server-meta />' in text
    assert 'content="https://testserver/og.png"' in text


@pytest.mark.parametrize(
    ("path", "title", "kind"),
    [
        ("/projects/board", "Board", "website"),
        ("/blog/seen", "Post seen", "article"),
        ("/blog", "Writing, Ada &lt;Example&gt;", "website"),
    ],
)
def test_pages_have_their_own_preview(site, path, title, kind):
    response = site.get(path)

    assert response.status_code == 200
    assert f"<title>{title}</title>" in response.text
    assert f'property="og:type" content="{kind}"' in response.text
    assert f'rel="canonical" href="https://testserver{path}"' in response.text


@pytest.mark.parametrize("path", ["/blog/later", "/blog/draft"])
def test_unpublished_posts_leak_nothing(site, path):
    response = site.get(path)

    assert response.status_code == 404
    assert response.text == INDEX


def test_the_configured_origin_wins(site):
    site.app.state.settings.public_origin = "https://example.test/"

    assert 'href="https://example.test/blog"' in site.get("/blog").text


def test_sitemap_lists_only_visible_pages(site):
    response = site.get("/sitemap.xml")

    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [node.text for node in ElementTree.fromstring(response.content).iter(f"{namespace}loc")]
    assert urls == [
        f"https://testserver{path}" for path in ("/", "/blog", "/projects/board", "/blog/seen")
    ]


def test_robots_keeps_crawlers_out_of_the_admin(site):
    text = site.get("/robots.txt").text

    assert "Disallow: /admin\n" in text
    assert "Sitemap: https://testserver/sitemap.xml\n" in text


def test_the_default_preview_image_is_a_png(site):
    response = site.get("/og.png")

    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")
