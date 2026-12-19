from datetime import date

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from portfolio.app import create_app
from portfolio.models import Education, Experience, MediaAsset, Project, SiteSettings, Skill
from portfolio.schemas.content import ProjectLinks
from portfolio.settings import REPO_ROOT


@pytest.fixture
def api(settings, monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DATA_DIR", str(settings.data_dir))
    command.upgrade(Config(REPO_ROOT / "server" / "alembic.ini"), "head")
    with TestClient(create_app(settings)) as client:
        yield client


def add(client, *rows):
    with Session(client.app.state.engine) as session:
        session.add_all(rows)
        session.commit()


def project(**fields):
    values = {
        "title": "Demo Board",
        "slug": "demo-board",
        "short_description": "Short",
        "github_url": "https://github.com/example/board",
    }
    return Project(**values | fields)


def image(path="a.webp"):
    return MediaAsset(path=path, mime="image/webp", width=40, height=30, alt="Demo card")


@pytest.mark.parametrize("path", ["projects", "skills", "experience", "education"])
def test_empty_lists(api, path):
    response = api.get(f"/api/{path}")

    assert response.status_code == 200
    assert response.json() == []


def test_site_without_a_row_has_empty_defaults(api):
    assert api.get("/api/site").json() == {
        "site_title": "",
        "hero_kicker": "",
        "hero_headline": "",
        "hero_lede": "",
        "hero_photo": None,
        "about_md": "",
        "contact_email": None,
        "github_url": None,
        "linkedin_url": None,
    }


@pytest.mark.parametrize(
    ("stored", "configured", "shown"),
    [
        ("", "contact@example.invalid", None),
        ("", "hello@example.com", "hello@example.com"),
        ("me@example.org", "hello@example.com", "me@example.org"),
        ("me@example.INVALID", "hello@example.com", None),
    ],
)
def test_contact_email_hides_placeholders(api, stored, configured, shown):
    api.app.state.settings.contact_email = configured
    add(api, SiteSettings(contact_email=stored))

    assert api.get("/api/site").json()["contact_email"] == shown


def test_site_returns_copy_and_photo(api):
    add(
        api,
        SiteSettings(
            site_title="Demo Person",
            hero_headline="Demo headline",
            github_url="https://github.com/example",
            hero_photo=image(),
        ),
    )

    body = api.get("/api/site").json()

    assert body["site_title"] == "Demo Person"
    assert body["github_url"] == "https://github.com/example"
    assert body["hero_photo"] == {
        "url": "/media/a.webp",
        "width": 40,
        "height": 30,
        "alt": "Demo card",
    }


def test_settings_hold_one_row_only(api):
    with pytest.raises(IntegrityError):
        add(api, SiteSettings(id=2))


def test_projects_follow_their_order(api):
    add(
        api,
        project(slug="second", order=2),
        project(slug="first", order=1, image=image(), tags=["Python"]),
    )

    body = api.get("/api/projects").json()

    assert [item["slug"] for item in body] == ["first", "second"]
    assert body[0]["tags"] == ["Python"]
    assert body[0]["image"]["url"] == "/media/a.webp"
    assert body[0]["live_url"] is None
    assert body[1]["image"] is None
    assert "is_demo" not in body[0]


def test_project_detail_and_missing_project(api):
    add(api, project())

    assert api.get("/api/projects/demo-board").json()["title"] == "Demo Board"
    assert api.get("/api/projects/nope").status_code == 404


def test_project_description_is_rendered_as_safe_markdown(api):
    source = (
        "## Why\n\n- one\n- **two**\n\n```\ncode\n```\n\n"
        "![shot](/media/a.webp)\n![bad](https://evil.example/x.png)\n\n"
        "<script>alert(1)</script>\n\n[x](javascript:alert(1))"
    )
    add(api, project(description=source))

    detail = api.get("/api/projects/demo-board").json()
    html = detail["description_html"]

    assert detail["description"] == source
    assert "<h2>Why</h2>" in html
    assert "<li><strong>two</strong></li>" in html
    assert "<pre><code>code" in html
    assert '<img src="/media/a.webp" alt="shot">' in html
    assert "evil.example" not in html
    assert "<script" not in html
    assert 'href="javascript' not in html
    assert api.get("/api/projects").json()[0]["description_html"] == html


def test_project_without_a_link_is_rejected_by_the_database(api):
    with pytest.raises(IntegrityError):
        add(api, project(github_url=""))


@pytest.mark.parametrize(
    "links", [{"live_url": "https://example.com"}, {"github_url": "http://example.com/x"}]
)
def test_one_link_is_enough(links):
    assert ProjectLinks(**links)


@pytest.mark.parametrize(
    "links",
    [{}, {"live_url": "javascript:alert(1)"}, {"github_url": "example.com"}],
)
def test_missing_or_unsafe_links_are_rejected(links):
    with pytest.raises(ValidationError):
        ProjectLinks(**links)


def test_skills_experience_and_education_use_iso_dates(api):
    add(
        api,
        Skill(name="React", order=2),
        Skill(name="Python", order=1),
        Experience(company="Example Labs", role="Developer", start_date=date(2001, 2, 3)),
        Education(
            school="Example University",
            degree="BSc",
            start_date=date(1998, 9, 1),
            end_date=date(2001, 1, 31),
        ),
    )

    assert api.get("/api/skills").json() == [{"name": "Python"}, {"name": "React"}]
    job = api.get("/api/experience").json()[0]
    assert (job["start_date"], job["end_date"], job["technologies"]) == ("2001-02-03", None, [])
    assert api.get("/api/education").json()[0]["end_date"] == "2001-01-31"
