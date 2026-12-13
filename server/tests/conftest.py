import pytest
from fastapi.testclient import TestClient

from portfolio.app import create_app
from portfolio.settings import Settings


@pytest.fixture
def settings(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<main>spa</main>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("secret")
    return Settings(data_dir=tmp_path / "data", web_dist=dist)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client
