import json
from datetime import timedelta

import pytest
from conftest import ORIGIN, START
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.models import PageView
from portfolio.startup import prepare_database
from portfolio.stats import collect

BROWSER = "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0"
TODAY = collect.day_of(START)


def hit(admin, path="/", referrer="", agent=BROWSER, address="203.0.113.9", **headers):
    sent = {"Origin": ORIGIN, "User-Agent": agent, "Fly-Client-IP": address} | headers
    return admin.client.post(
        "/api/stats/hit",
        content=json.dumps({"path": path, "referrer": referrer}),
        headers={key: value for key, value in sent.items() if value is not None},
    )


def rows(admin):
    with Session(admin.client.app.state.engine) as db:
        found = db.scalars(select(PageView).order_by(PageView.day, PageView.path)).all()
        return [(row.day, row.path, row.referrer_host, row.views) for row in found]


def add(admin, day, path="/", host="", views=1):
    with Session(admin.client.app.state.engine) as db:
        db.add(PageView(day=day, path=path, referrer_host=host, views=views))
        db.commit()


def test_hits_add_up_in_one_row(admin):
    for _ in range(3):
        assert hit(admin, referrer="https://News.example.com/item?id=1").status_code == 204

    assert rows(admin) == [(TODAY, "/", "news.example.com", 3)]


@pytest.mark.parametrize(
    ("sent", "stored"),
    [
        ("/", "/"),
        ("/?utm=x#top", "/"),
        ("/blog/", "/blog"),
        ("/blog?tag=python", "/blog"),
        ("/projects/demo-board", "/projects/demo-board"),
        ("/blog/first-post?ref=1", "/blog/first-post"),
    ],
)
def test_paths_are_normalised(admin, sent, stored):
    hit(admin, path=sent)

    assert [row[1] for row in rows(admin)] == [stored]


@pytest.mark.parametrize(
    "path", ["/admin", "/admin/stats", "/nope", "/projects", "/projects/A B", "//evil", ""]
)
def test_unknown_and_admin_paths_are_dropped(admin, path):
    assert hit(admin, path=path).status_code == 204
    assert rows(admin) == []


@pytest.mark.parametrize(
    "referrer",
    [f"{ORIGIN}/blog", "android-app://com.example", "not a url", "http://[bad", ""],
)
def test_own_and_odd_referrers_are_not_kept(admin, referrer):
    hit(admin, referrer=referrer)

    assert rows(admin) == [(TODAY, "/", "", 1)]


@pytest.mark.parametrize(
    "agent",
    ["", "Googlebot/2.1", "curl/8.0", "python-requests/2.32", "HeadlessChrome/140", "Slackbot"],
)
def test_bots_are_dropped(admin, agent):
    assert hit(admin, agent=agent).status_code == 204
    assert rows(admin) == []


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://elsewhere.example"},
        {"Origin": None},
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "same-site"},
    ],
)
def test_other_origins_are_dropped(admin, headers):
    assert hit(admin, **headers).status_code == 204
    assert rows(admin) == []


def test_the_browser_same_origin_header_is_enough(admin):
    hit(admin, **{"Origin": None, "Sec-Fetch-Site": "same-origin"})

    assert len(rows(admin)) == 1


@pytest.mark.parametrize(
    ("body", "status"),
    [(b"x" * 1025, 413), (b"nope", 422), (b"{}", 422), (b'{"path": 1}', 422)],
)
def test_bad_bodies_are_refused(admin, body, status):
    assert admin.client.post("/api/stats/hit", content=body).status_code == status


def test_each_address_is_limited_per_minute(admin):
    admin.client.app.state.settings.trust_fly_headers = True
    for _ in range(collect.HITS_PER_MINUTE):
        assert hit(admin).status_code == 204

    assert hit(admin).status_code == 429
    assert hit(admin, address="203.0.113.10").status_code == 204
    admin.clock.advance(60)
    assert hit(admin).status_code == 204


def test_a_spoofed_address_header_does_not_dodge_the_limit(admin):
    for number in range(collect.HITS_PER_MINUTE):
        assert hit(admin, address=f"203.0.113.{number}").status_code == 204

    assert hit(admin, address="198.51.100.77").status_code == 429


def test_the_fly_address_header_is_used_when_trusted(admin):
    admin.client.app.state.settings.trust_fly_headers = True
    for _ in range(collect.HITS_PER_MINUTE):
        assert hit(admin).status_code == 204

    assert hit(admin, address="198.51.100.77").status_code == 204


def test_no_address_reaches_the_database(admin, keyed_settings):
    hit(admin, address="198.51.100.77")

    files = keyed_settings.data_dir.glob("app.db*")

    assert all(b"198.51.100.77" not in file.read_bytes() for file in files)


def test_old_rows_go_on_the_first_hit_of_a_day(admin):
    add(admin, TODAY - timedelta(days=collect.RETENTION_DAYS + 1))
    add(admin, TODAY - timedelta(days=collect.RETENTION_DAYS))

    hit(admin)

    assert [row[0] for row in rows(admin)] == [
        TODAY - timedelta(days=collect.RETENTION_DAYS),
        TODAY,
    ]


def test_old_rows_go_on_start(admin, keyed_settings):
    add(admin, TODAY - timedelta(days=5000))

    prepare_database(keyed_settings)

    assert rows(admin) == []


def test_stats_need_a_session(admin):
    assert admin.client.get("/api/admin/stats").status_code == 401


def test_stats_sum_days_pages_and_referrers(admin):
    admin.sign_in()
    add(admin, TODAY, "/", "a.example", 2)
    add(admin, TODAY, "/blog", "", 5)
    add(admin, TODAY - timedelta(days=2), "/", "", 1)
    add(admin, TODAY - timedelta(days=40), "/", "b.example", 9)

    body = admin.client.get("/api/admin/stats").json()

    assert len(body["days"]) == 30
    assert [day["views"] for day in body["days"][-3:]] == [1, 0, 7]
    assert body["paths"] == [{"path": "/blog", "views": 5}, {"path": "/", "views": 3}]
    assert body["referrers"] == [{"host": "a.example", "views": 2}]


def test_stats_accept_a_range(admin):
    admin.sign_in()
    day = (TODAY - timedelta(days=40)).isoformat()

    body = admin.client.get("/api/admin/stats", params={"from": day, "to": day}).json()

    assert body["days"] == [{"day": day, "views": 0}]


@pytest.mark.parametrize(
    "params",
    [
        {"from": "2030-01-02", "to": "2030-01-01"},
        {"from": "2000-01-01", "to": "2030-01-01"},
        {"from": "soon"},
    ],
)
def test_stats_refuse_bad_ranges(admin, params):
    admin.sign_in()

    assert admin.client.get("/api/admin/stats", params=params).status_code == 422
