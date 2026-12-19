from datetime import UTC, datetime
from html.parser import HTMLParser
from io import BytesIO
from xml.etree import ElementTree

import pytest
from conftest import ORIGIN, START
from PIL import Image
from sqlalchemy.orm import Session

from portfolio.models import Post, Tag

POST = {"title": "Demo Post", "slug": "demo-post", "body_md": "Hello", "status": "published"}


def iso(seconds):
    return datetime.fromtimestamp(seconds, UTC).isoformat()


@pytest.fixture
def signed(admin):
    admin.sign_in()
    return admin


def send(signed, method, path, body=None):
    return signed.client.request(
        method, f"/api/admin/blog/{path}", json=body, headers=signed.write_headers()
    )


def publish(signed, slug="demo-post", **values):
    response = send(signed, "POST", "posts", POST | {"slug": slug} | values)
    assert response.status_code == 201, response.text
    return response.json()


def listed(signed, **params):
    return signed.client.get("/api/blog/posts", params=params).json()


def slugs(signed, **params):
    return [item["slug"] for item in listed(signed, **params)["items"]]


def test_published_post_is_public_with_rendered_markdown(signed):
    created = publish(signed, summary="Short", body_md="# Title\n\n*soft*", tags=["Python"])

    assert slugs(signed) == ["demo-post"]
    post = signed.client.get("/api/blog/posts/demo-post").json()
    assert post["body_html"] == created["body_html"] == "<h1>Title</h1>\n<p><em>soft</em></p>\n"
    assert post["tags"] == [{"name": "Python", "slug": "python"}]
    assert post["summary"] == "Short"
    assert post["cover"] is None
    assert "body_md" not in post
    assert "body_html" not in listed(signed)["items"][0]


def test_drafts_and_scheduled_posts_stay_hidden_until_due(signed):
    publish(signed, "draft", status="draft", tags=["hidden"])
    publish(signed, "later", publish_at=iso(signed.clock.now + 600), tags=["soon"])

    assert slugs(signed) == []
    assert signed.client.get("/api/blog/posts/draft").status_code == 404
    assert signed.client.get("/api/blog/posts/later").status_code == 404
    assert signed.client.get("/api/blog/tags").json() == []
    assert b"later" not in signed.client.get("/blog/rss.xml").content

    signed.clock.advance(600)

    assert slugs(signed) == ["later"]
    assert signed.client.get("/api/blog/posts/later").status_code == 200
    assert signed.client.get("/api/blog/tags").json() == [
        {"name": "soon", "slug": "soon", "posts": 1}
    ]


def test_publish_date_is_set_once_and_kept_on_edits(signed):
    draft = publish(signed, status="draft")
    assert draft["publish_at"] is None

    signed.clock.advance(100)
    published = send(signed, "PUT", f"posts/{draft['id']}", POST).json()
    signed.clock.advance(100)
    edited = send(signed, "PUT", f"posts/{draft['id']}", POST | {"title": "Edited"}).json()

    assert datetime.fromisoformat(published["publish_at"]).timestamp() == signed.clock.now - 100
    assert edited["publish_at"] == published["publish_at"]
    assert edited["updated_at"] != published["updated_at"]


def test_offsets_are_stored_as_utc(signed):
    created = publish(signed, publish_at="2001-02-03T12:00:00+02:00")

    assert created["publish_at"] == "2001-02-03T10:00:00Z"
    assert listed(signed)["items"][0]["publish_at"] == "2001-02-03T10:00:00Z"


@pytest.mark.parametrize(
    "change",
    [
        {"publish_at": "2001-02-03T12:00:00"},
        {"publish_at": "0001-01-01T00:00:00+02:00"},
        {"publish_at": "9999-12-31T23:00:00-02:00"},
        {"status": "hidden"},
        {"slug": "Not A Slug"},
        {"title": "  "},
        {"cover_media_id": 99},
        {"body_html": "<script>1</script>"},
        {"tags": ["x" * 41]},
    ],
)
def test_bad_posts_are_refused(signed, change):
    assert send(signed, "POST", "posts", POST | change).status_code == 422
    assert signed.client.get("/api/admin/blog/posts").json() == []


def test_broken_text_is_refused_not_a_crash(signed):
    headers = signed.write_headers() | {"Content-Type": "application/json"}
    for url in ["/api/admin/blog/posts", "/api/admin/blog/preview"]:
        body = '{"body_md": "\\ud800"}'
        assert signed.client.post(url, content=body, headers=headers).status_code == 422


def test_newest_first_with_pages_and_tag_filter(signed):
    for number in range(12):
        tags = ["even"] if number % 2 == 0 else []
        publish(signed, f"p{number}", publish_at=iso(START - 1000 + number), tags=tags)

    first = listed(signed)
    assert (first["page"], first["pages"], first["total"]) == (1, 2, 12)
    assert slugs(signed) == [f"p{number}" for number in range(11, 1, -1)]
    assert slugs(signed, page=2) == ["p1", "p0"]
    assert slugs(signed, page=3) == []
    assert slugs(signed, tag="even") == ["p10", "p8", "p6", "p4", "p2", "p0"]
    assert slugs(signed, tag="missing") == []
    assert signed.client.get("/api/blog/posts?page=0").status_code == 422
    assert signed.client.get("/api/blog/posts?page=10001").status_code == 422


def test_tags_are_shared_get_distinct_slugs_and_unused_ones_go(signed):
    first = publish(signed, "one", tags=["C", "C++", "C#", "Łódź", "★"])
    second = publish(signed, "two", tags=["c", "C.", "CSS", "css"])

    tags = {tag["name"]: tag["slug"] for tag in send(signed, "GET", "tags").json()}
    assert tags == {
        "C": "c",
        "C++": "c-plus-plus",
        "C#": "c-sharp",
        "C.": "c-2",
        "CSS": "css",
        "Łódź": "lodz",
        "★": "tag",
    }
    assert second["tags"] == ["C", "C.", "CSS"]
    counts = {tag["slug"]: tag["posts"] for tag in signed.client.get("/api/blog/tags").json()}
    assert counts["c"] == 2

    assert send(signed, "PUT", f"posts/{first['id']}", POST | {"slug": "one"}).status_code == 200
    assert [tag["name"] for tag in send(signed, "GET", "tags").json()] == ["C", "C.", "CSS"]

    assert send(signed, "DELETE", f"posts/{second['id']}").status_code == 204
    assert send(signed, "GET", "tags").json() == []


def test_taken_slug_is_a_conflict_and_changes_nothing(signed):
    publish(signed, "one")
    two = publish(signed, "two", tags=["kept"])

    clash = POST | {"slug": "one", "tags": ["fresh"]}
    assert send(signed, "POST", "posts", clash).status_code == 409
    assert send(signed, "PUT", f"posts/{two['id']}", clash).status_code == 409
    assert [tag["name"] for tag in send(signed, "GET", "tags").json()] == ["kept"]
    assert send(signed, "GET", f"posts/{two['id']}").json()["slug"] == "two"


def test_editing_a_demo_post_keeps_it_and_its_tags_from_the_purge(signed):
    with Session(signed.client.app.state.engine) as db:
        tag = Tag(name="Demo tag", slug="demo-tag", is_demo=True)
        db.add(Post(slug="demo-post", title="Demo", body_md="*x*", tags=[tag], is_demo=True))
        db.commit()
    row = send(signed, "GET", "posts").json()[0]
    assert row["is_demo"]
    assert send(signed, "GET", f"posts/{row['id']}").json()["body_html"] == "<p><em>x</em></p>\n"

    saved = send(signed, "PUT", f"posts/{row['id']}", POST | {"tags": ["Demo tag"]}).json()

    assert not saved["is_demo"]
    with Session(signed.client.app.state.engine) as db:
        assert not db.query(Tag).one().is_demo


def test_cover_image_is_served_with_the_post(signed):
    picture = BytesIO()
    Image.new("RGB", (8, 6)).save(picture, "PNG")
    media = signed.client.post(
        "/api/admin/media",
        params={"alt": "A cover"},
        content=picture.getvalue(),
        headers=signed.write_headers(),
    ).json()

    publish(signed, cover_media_id=media["id"])

    cover = listed(signed)["items"][0]["cover"]
    assert cover == {"url": media["url"], "width": 8, "height": 6, "alt": "A cover"}


HOSTILE = [
    "<script>alert(1)</script>",
    '<img src=x onerror="alert(1)">',
    "[go](javascript:alert(1))",
    "[go](JaVaScRiPt:alert(1))",
    "[go](vbscript:x)",
    "![x](data:image/png;base64,AAAA)",
    "![x](https://tracker.example/p.png)",
    "![x](//tracker.example/p.png)",
    '```"><script>alert(1)</script>\ncode\n```',
    '[x](/a "\\"><script>alert(1)</script>")',
]


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.found = []
        self.feed(html)

    def handle_starttag(self, tag, attributes):
        self.found.append((tag, dict(attributes)))


@pytest.mark.parametrize("source", HOSTILE)
def test_preview_and_public_page_share_one_safe_render(signed, source):
    preview = send(signed, "POST", "preview", {"body_md": source}).json()["body_html"]
    publish(signed, body_md=source)
    public = signed.client.get("/api/blog/posts/demo-post").json()["body_html"]

    assert public == preview
    for tag, attributes in Elements(preview).found:
        assert tag != "script"
        assert not any(name.startswith("on") for name in attributes)
        assert "src" not in attributes
        assert not attributes.get("href", "").lower().startswith(("javascript:", "vbscript:"))


def test_markdown_keeps_tables_links_code_and_own_images(signed):
    source = (
        "| a |\n|:-:|\n| 1 |\n\n[out](https://example.com) [mail](mailto:a@example.com)\n\n"
        "![pic](/media/a.webp)\n\n```python\nprint()\n```"
    )

    html = send(signed, "POST", "preview", {"body_md": source}).json()["body_html"]

    assert "<table>" in html and "<td>1</td>" in html
    assert 'href="https://example.com" rel="noopener noreferrer nofollow"' in html
    assert 'href="mailto:a@example.com"' in html
    assert '<img src="/media/a.webp" alt="pic">' in html
    assert '<code class="language-python">' in html


def test_leading_indent_survives_as_a_code_block(signed):
    created = publish(signed, body_md="    indented")

    assert created["body_md"] == "    indented"
    assert created["body_html"].startswith("<pre><code>")


def test_rss_lists_the_last_twenty_posts_and_escapes_text(signed):
    for number in range(22):
        publish(signed, f"p{number}", publish_at=iso(START - 1000 + number))
    publish(
        signed,
        "loud",
        title="<b>& \x01loud</b>",
        summary="]]> <script>",
        publish_at=iso(START - 1),
        tags=["R&D"],
    )

    response = signed.client.get("/blog/rss.xml")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/rss+xml; charset=utf-8"
    feed = ElementTree.fromstring(response.content)
    assert (feed.tag, feed.get("version")) == ("rss", "2.0")
    assert feed.findtext("channel/title") == "testserver"
    assert feed.findtext("channel/link") == f"{ORIGIN}/blog"
    assert feed.findtext("channel/description") == "testserver"
    items = feed.findall("channel/item")
    assert len(items) == 20
    newest = items[0]
    assert newest.findtext("title") == "<b>& loud</b>"
    assert newest.findtext("description") == "]]> <script>"
    assert newest.findtext("category") == "R&D"
    assert newest.findtext("link") == newest.findtext("guid") == f"{ORIGIN}/blog/loud"
    assert newest.findtext("pubDate").endswith(" GMT")
    assert signed.client.head("/blog/rss.xml").status_code == 200


def test_empty_feed_uses_the_site_texts_and_public_origin(keyed_settings, signed):
    signed.client.put(
        "/api/admin/site",
        json={"site_title": "My site", "hero_lede": "About it"},
        headers=signed.write_headers(),
    )
    signed.client.app.state.settings.public_origin = "https://example.com/"

    feed = ElementTree.fromstring(signed.client.get("/blog/rss.xml").content)

    assert feed.findtext("channel/title") == "My site"
    assert feed.findtext("channel/description") == "About it"
    assert feed.findtext("channel/link") == "https://example.com/blog"
    assert feed.findall("channel/item") == []


WRITES = [
    ("POST", "posts", POST),
    ("PUT", "posts/1", POST),
    ("DELETE", "posts/1", None),
    ("POST", "preview", {"body_md": "x"}),
]
READS = [("GET", "posts", None), ("GET", "posts/1", None), ("GET", "tags", None)]


@pytest.mark.parametrize(("method", "path", "body"), READS + WRITES)
def test_admin_blog_needs_a_session(admin, method, path, body):
    response = admin.client.request(
        method, f"/api/admin/blog/{path}", json=body, headers={"Origin": ORIGIN}
    )
    assert response.status_code == 401
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(("method", "path", "body"), WRITES)
def test_admin_blog_writes_need_csrf_and_origin(signed, method, path, body):
    url = f"/api/admin/blog/{path}"
    for headers in [{"Origin": ORIGIN}, signed.write_headers() | {"Origin": "https://evil.test"}]:
        assert signed.client.request(method, url, json=body, headers=headers).status_code == 403


@pytest.mark.parametrize(("words", "minutes"), [(0, 1), (200, 1), (201, 2), (1000, 5)])
def test_reading_time_comes_from_the_word_count(signed, words, minutes):
    publish(signed, body_md="word " * words)

    assert listed(signed)["items"][0]["reading_minutes"] == minutes
    assert signed.client.get("/api/blog/posts/demo-post").json()["reading_minutes"] == minutes
