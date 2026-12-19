import pytest
from sqlalchemy.orm import Session

from portfolio.models import Project, Skill

PROJECT = {
    "title": "Demo Board",
    "slug": "demo-board",
    "short_description": "Short",
    "github_url": "https://github.com/example/board",
}
JOB = {"company": "Example Labs", "role": "Developer", "start_date": "2001-02-03"}
SCHOOL = {"school": "Example University", "degree": "BSc", "start_date": "1998-09-01"}

RESOURCES = [
    ("projects", PROJECT, {"title": "Renamed"}),
    ("skills", {"name": "Python"}, {"name": "Rust"}),
    ("experience", JOB, {"role": "Lead"}),
    ("education", SCHOOL, {"degree": "MSc"}),
]


@pytest.fixture
def signed(admin):
    admin.sign_in()
    return admin


def send(signed, method, path, body=None):
    return signed.client.request(
        method, f"/api/admin/{path}", json=body, headers=signed.write_headers()
    )


@pytest.mark.parametrize(("resource", "body", "change"), RESOURCES)
def test_create_update_delete(signed, resource, body, change):
    created = send(signed, "POST", resource, body)
    assert created.status_code == 201
    row_id = created.json()["id"]

    updated = send(signed, "PUT", f"{resource}/{row_id}", body | change)
    assert updated.status_code == 200
    assert change.items() <= updated.json().items()
    assert change.items() <= signed.client.get(f"/api/{resource}").json()[0].items()

    assert send(signed, "DELETE", f"{resource}/{row_id}").status_code == 204
    assert signed.client.get(f"/api/admin/{resource}").json() == []


@pytest.mark.parametrize(("resource", "body", "change"), RESOURCES)
def test_missing_rows_are_404(signed, resource, body, change):
    assert send(signed, "PUT", f"{resource}/99", body).status_code == 404
    assert send(signed, "DELETE", f"{resource}/99").status_code == 404


def test_new_rows_go_last_and_can_be_reordered(signed):
    ids = [send(signed, "POST", "skills", {"name": name}).json()["id"] for name in "abc"]

    assert send(signed, "PUT", "skills/order", {"ids": ids[::-1]}).status_code == 204

    assert [item["name"] for item in signed.client.get("/api/skills").json()] == ["c", "b", "a"]


@pytest.mark.parametrize("picked", [[0], [0, 0], [0, 1, 1], [0, 9]])
def test_reorder_needs_every_item_once(signed, picked):
    ids = [send(signed, "POST", "skills", {"name": name}).json()["id"] for name in "ab"]
    wanted = [ids[index] if index < len(ids) else 999 for index in picked]

    assert send(signed, "PUT", "skills/order", {"ids": wanted}).status_code == 422


def test_editing_a_demo_row_keeps_it_from_the_purge(signed):
    with Session(signed.client.app.state.engine) as session:
        session.add(Project(**PROJECT, is_demo=True))
        session.commit()
    row = signed.client.get("/api/admin/projects").json()[0]
    assert row["is_demo"]

    send(signed, "PUT", "projects/order", {"ids": [row["id"]]})
    assert signed.client.get("/api/admin/projects").json()[0]["is_demo"]

    send(signed, "PUT", f"projects/{row['id']}", PROJECT)
    assert not signed.client.get("/api/admin/projects").json()[0]["is_demo"]


@pytest.mark.parametrize(
    "change",
    [
        {"github_url": ""},
        {"live_url": "javascript:alert(1)"},
        {"slug": "Not A Slug"},
        {"title": "   "},
        {"image_id": 42},
        {"is_demo": True},
    ],
)
def test_bad_projects_are_rejected(signed, change):
    assert send(signed, "POST", "projects", PROJECT | change).status_code == 422
    assert signed.client.get("/api/projects").json() == []


def test_end_date_cannot_precede_start(signed):
    body = JOB | {"end_date": "2000-01-01"}

    assert send(signed, "POST", "experience", body).status_code == 422


@pytest.mark.parametrize(
    ("resource", "body"), [("projects", PROJECT), ("skills", {"name": "Python"})]
)
def test_duplicates_are_refused(signed, resource, body):
    send(signed, "POST", resource, body)

    assert send(signed, "POST", resource, body).status_code == 409


def test_tags_are_trimmed_and_unique(signed):
    created = send(signed, "POST", "projects", PROJECT | {"tags": [" Python", "Python", "SQL"]})

    assert created.json()["tags"] == ["Python", "SQL"]


def test_site_settings_are_read_and_replaced(signed):
    assert signed.client.get("/api/admin/site").json()["site_title"] == ""
    body = {"site_title": "Demo Person", "contact_email": "me@example.org"}

    assert send(signed, "PUT", "site", body).status_code == 200
    assert send(signed, "PUT", "site", body | {"hero_headline": "Hello"}).status_code == 200

    public = signed.client.get("/api/site").json()
    assert (public["site_title"], public["hero_headline"]) == ("Demo Person", "Hello")
    assert signed.client.get("/api/admin/site").json()["contact_email"] == "me@example.org"


@pytest.mark.parametrize(
    "body",
    [
        {"contact_email": "a@b.co?bcc=x@y.z"},
        {"github_url": "javascript:alert(1)"},
        {"hero_photo_id": 7},
    ],
)
def test_bad_site_settings_are_rejected(signed, body):
    assert send(signed, "PUT", "site", body).status_code == 422


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "projects"),
        ("GET", "site"),
        ("POST", "skills"),
        ("PUT", "site"),
        ("DELETE", "education/1"),
        ("POST", "media"),
        ("GET", "demo"),
    ],
)
def test_admin_routes_need_a_session(admin, method, path):
    response = admin.client.request(method, f"/api/admin/{path}", json={})

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [("POST", "skills"), ("PUT", "site"), ("DELETE", "skills/1"), ("POST", "media")],
)
def test_admin_writes_need_the_csrf_token(signed, method, path):
    response = signed.client.request(
        method, f"/api/admin/{path}", json={}, headers={"Origin": "https://testserver"}
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("DELETE", f"skills/{10**30}", None),
        ("PUT", f"skills/{10**30}", {"name": "Python"}),
        ("POST", "projects", PROJECT | {"image_id": 10**30}),
        ("PUT", "site", {"hero_photo_id": 10**30}),
    ],
)
def test_huge_ids_are_rejected(signed, method, path, body):
    assert send(signed, method, path, body).status_code == 422


@pytest.mark.parametrize("body", [rb'{"name": "\ud800"}', rb'{"name": "a", "\ud800": 1}'])
def test_broken_text_is_rejected(signed, body):
    headers = signed.write_headers() | {"Content-Type": "application/json"}

    response = signed.client.post("/api/admin/skills", content=body, headers=headers)

    assert response.status_code == 422


def test_unreadable_body_with_another_content_type_is_rejected(signed):
    headers = signed.write_headers() | {"Content-Type": "text/plain"}

    response = signed.client.post("/api/admin/skills", content=b"{oops", headers=headers)

    assert response.status_code == 422


def test_demo_status_follows_the_content(signed):
    assert signed.client.get("/api/admin/demo").json() == {"demo": False}

    with Session(signed.client.app.state.engine) as db:
        db.add(Skill(name="Demo", is_demo=True))
        db.commit()

    assert signed.client.get("/api/admin/demo").json() == {"demo": True}
