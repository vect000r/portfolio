import pytest
from sqlalchemy import inspect, text

from portfolio.db import make_engine


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_a_broken_database_without_details(client, tmp_path):
    client.app.state.engine = make_engine(f"sqlite:///{tmp_path}")

    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}


def test_start_runs_the_migrations(client):
    assert inspect(client.app.state.engine).has_table("alembic_version")


@pytest.mark.parametrize("path", ["/", "/projects/example", "/admin", "/blog"])
def test_client_routes_get_the_spa(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert response.text == "<main>spa</main>"
    assert response.headers["cache-control"] == ("no-store" if path == "/admin" else "no-cache")


def test_built_assets_are_served(client):
    assert client.get("/assets/app.js").text == "console.log(1)"


@pytest.mark.parametrize(
    "path", ["/api/nope", "/api", "/media/x.webp", "/assets/old.js", "/blog/rss.xml"]
)
def test_reserved_paths_are_not_swallowed_by_the_spa(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/%2e%2e/secret.txt", "/assets/%2e%2e/%2e%2e/secret.txt"])
def test_files_outside_the_build_are_never_served(client, path):
    assert "secret" not in client.get(path).text


def test_missing_build_gives_404(client, settings):
    (settings.web_dist / "index.html").unlink()

    assert client.get("/").status_code == 404


def test_api_docs_are_off(client):
    assert client.get("/openapi.json").text == "<main>spa</main>"


def test_database_uses_wal_and_foreign_keys(client):
    with client.app.state.engine.connect() as connection:
        assert connection.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
