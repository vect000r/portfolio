import time
import tomllib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from portfolio.app import create_app
from portfolio.auth import throttle
from portfolio.db import make_engine
from portfolio.models import LoginThrottle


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


@pytest.mark.parametrize("path", ["/", "/admin", "/admin/skills", "/blog"])
def test_client_routes_get_the_spa(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert response.text == "<main>spa</main>"
    private = path.startswith("/admin")
    assert response.headers["cache-control"] == ("no-store" if private else "no-cache")


@pytest.mark.parametrize("path", ["/nowhere", "/projects/missing", "/blog/missing"])
def test_unknown_pages_show_the_spa_with_a_404(client, path):
    response = client.get(path)

    assert response.status_code == 404
    assert response.text == "<main>spa</main>"


@pytest.mark.parametrize("path", ["/%00", "/" + "a" * 5000])
def test_unreadable_paths_are_a_plain_404(client, path):
    assert client.get(path).status_code == 404


def test_built_assets_are_served(client):
    assert client.get("/assets/app.js").text == "console.log(1)"


@pytest.mark.parametrize("path", ["/api/nope", "/api", "/media/x.webp", "/assets/old.js"])
def test_reserved_paths_are_not_swallowed_by_the_spa(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/%2e%2e/secret.txt", "/assets/%2e%2e/%2e%2e/secret.txt"])
def test_files_outside_the_build_are_never_served(client, path):
    assert "secret" not in client.get(path).text


def test_missing_build_gives_404(client, settings):
    (settings.web_dist / "index.html").unlink()

    assert client.get("/").status_code == 404


def test_api_docs_are_off(client):
    response = client.get("/openapi.json")

    assert response.status_code == 404
    assert response.text == "<main>spa</main>"


def test_database_uses_wal_and_foreign_keys(client):
    with client.app.state.engine.connect() as connection:
        assert connection.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_old_login_failures_are_purged_at_start_and_while_running(settings, monkeypatch):
    monkeypatch.setattr(throttle, "PURGE_INTERVAL", 0.01)
    app = create_app(settings)
    with TestClient(app):
        pass
    _add_failure(settings, "ip:old")

    with TestClient(app):
        _wait_until_gone(app, "ip:old")
        _add_failure(settings, "ip:later")
        _wait_until_gone(app, "ip:later")


def _add_failure(settings, key):
    engine = make_engine(settings.database_url)
    with Session(engine) as db:
        db.add(LoginThrottle(key=key, failures=[], level=0, locked_until=0, updated_at=0))
        db.commit()
    engine.dispose()


def _wait_until_gone(app, key):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        with Session(app.state.engine) as db:
            if db.get(LoginThrottle, key) is None:
                return
        time.sleep(0.01)
    pytest.fail(f"{key} was not purged")


def test_fly_config_sets_the_public_address():
    config = tomllib.loads((Path(__file__).parents[2] / "fly.toml").read_text())

    assert config["env"]["PORTFOLIO_PUBLIC_ORIGIN"] == f"https://{config['app']}.fly.dev"


def test_fly_config_trusts_the_proxy_address_header():
    config = tomllib.loads((Path(__file__).parents[2] / "fly.toml").read_text())

    assert config["env"]["PORTFOLIO_TRUST_FLY_HEADERS"] == "true"


ROOT = Path(__file__).parents[2]


def test_the_image_ships_a_cli_wrapper_that_drops_root():
    wrapper = (ROOT / "docker" / "portfolio").read_text()
    dockerfile = (ROOT / "Dockerfile").read_text()
    dockerignore = (ROOT / ".dockerignore").read_text().split()

    assert "/app/server/.venv/bin/python -m portfolio" in wrapper
    assert "setpriv --reuid=app" in wrapper
    assert "COPY docker/portfolio /usr/local/bin/portfolio" in dockerfile
    assert "!docker/portfolio" in dockerignore
    assert (ROOT / "docker" / "portfolio").stat().st_mode & 0o111
