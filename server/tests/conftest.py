import pyotp
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import Session

from portfolio.app import create_app
from portfolio.auth import accounts
from portfolio.settings import Settings

ORIGIN = "https://testserver"
PASSWORD = "correct horse battery"
START = 1_900_000_000.0


class Clock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class Admin:
    def __init__(self, client, clock, secret, recovery_codes):
        self.client = client
        self.clock = clock
        self.secret = secret
        self.recovery_codes = recovery_codes

    def code(self, offset=0):
        return pyotp.TOTP(self.secret).at(self.clock.now + offset)

    def password(self, password=PASSWORD, username="owner", **kwargs):
        body = {"username": username, "password": password}
        kwargs.setdefault("headers", {"Origin": ORIGIN})
        return self.client.post("/api/admin/login", json=body, **kwargs)

    def second_factor(self, code):
        return self.client.post(
            "/api/admin/login/code", json={"code": code}, headers={"Origin": ORIGIN}
        )

    def sign_in(self):
        self.clock.advance(60)
        assert self.password().status_code == 204
        assert self.second_factor(self.code()).status_code == 204

    def write_headers(self):
        return {"Origin": ORIGIN, "X-CSRF-Token": self.client.cookies["__Host-csrf"]}

    def signed_in(self):
        return self.client.get("/api/admin/session").status_code == 200


@pytest.fixture
def settings(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<main>spa</main>")
    (dist / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("secret")
    return Settings(data_dir=tmp_path / "data", web_dist=dist, public_origin=ORIGIN)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def keyed_settings(settings):
    return settings.model_copy(
        update={"secret_key": SecretStr("s" * 40), "totp_key": SecretStr("t" * 40)}
    )


@pytest.fixture
def admin(keyed_settings):
    app = create_app(keyed_settings)
    clock = app.state.clock = Clock()
    with TestClient(app, base_url=ORIGIN) as client:
        with Session(app.state.engine) as db:
            accounts.create_admin(db, "owner", PASSWORD)
            uri, codes = accounts.enrol_totp(db, keyed_settings)
        yield Admin(client, clock, pyotp.parse_uri(uri).secret, codes)
