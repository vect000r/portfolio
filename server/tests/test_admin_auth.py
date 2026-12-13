import pyotp
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.app import create_app
from portfolio.auth import accounts, throttle
from portfolio.auth.models import AdminSession, AdminUser, LoginThrottle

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


def test_password_and_code_give_a_session(admin):
    admin.sign_in()

    assert admin.client.get("/api/admin/session").json() == {"username": "owner"}


def test_password_alone_gives_no_session(admin):
    assert admin.password().status_code == 204

    assert not admin.signed_in()


def test_session_cookies_are_locked_down(admin):
    admin.password()
    response = admin.second_factor(admin.code())
    cookies = response.headers.get_list("set-cookie")
    session = next(c for c in cookies if c.startswith("__Host-session="))
    csrf = next(c for c in cookies if c.startswith("__Host-csrf="))

    for flag in ("Secure", "HttpOnly", "SameSite=strict", "Path=/"):
        assert flag in session
    assert "HttpOnly" not in csrf
    assert "Secure" in csrf


@pytest.mark.parametrize(
    "credentials",
    [{"password": "wrong password!"}, {"username": "stranger"}],
)
def test_wrong_credentials_get_the_same_answer(admin, credentials):
    response = admin.password(**credentials)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid username, password or code"}


def test_wrong_code_gets_the_same_answer(admin):
    admin.password()
    response = admin.second_factor("000000")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid username, password or code"}


def test_code_without_password_step_is_refused(admin):
    assert admin.second_factor(admin.code()).status_code == 401


def test_password_step_expires_after_five_minutes(admin):
    admin.password()
    admin.clock.advance(5 * 60 + 1)

    assert admin.second_factor(admin.code()).status_code == 401


@pytest.mark.parametrize("offset", [-30, 30])
def test_neighbouring_time_step_is_accepted(admin, offset):
    admin.password()

    assert admin.second_factor(admin.code(offset)).status_code == 204


def test_code_two_steps_old_is_refused(admin):
    admin.password()

    assert admin.second_factor(admin.code(-60)).status_code == 401


def test_replayed_code_is_refused(admin):
    admin.password()
    code = admin.code()
    assert admin.second_factor(code).status_code == 204

    admin.password()

    assert admin.second_factor(code).status_code == 401


def test_recovery_code_works_once(admin):
    admin.password()
    assert admin.second_factor(admin.recovery_codes[0]).status_code == 204

    admin.password()

    assert admin.second_factor(admin.recovery_codes[0]).status_code == 401


def test_ten_recovery_codes_and_no_plain_secrets_in_the_database(admin):
    admin.sign_in()

    with Session(admin.client.app.state.engine) as db:
        user = db.scalar(select(AdminUser))
        session = db.scalar(select(AdminSession))
    assert len(admin.recovery_codes) == 10
    assert user.password_hash.startswith("$argon2id$")
    assert admin.secret not in user.totp_secret
    assert not set(admin.recovery_codes) & set(user.recovery_hashes)
    assert session.token_hash != admin.client.cookies["__Host-session"]


@pytest.mark.parametrize("headers", [{}, {"Origin": "https://evil.example"}])
def test_login_needs_the_site_origin(admin, headers):
    assert admin.password(headers=headers).status_code == 403


def test_configured_public_origin_wins(admin):
    admin.client.app.state.settings.public_origin = "http://localhost:5173"

    response = admin.password(headers={"Origin": "http://localhost:5173"})

    assert response.status_code == 204


def test_logout_needs_csrf_header_and_origin(admin):
    admin.sign_in()
    good = admin.write_headers()

    for headers in (
        {"Origin": ORIGIN},
        {**good, "X-CSRF-Token": "forged"},
        {**good, "Origin": "https://evil.example"},
    ):
        assert admin.client.post("/api/admin/logout", headers=headers).status_code == 403
    assert admin.signed_in()


def test_matching_but_foreign_csrf_pair_is_refused(admin):
    admin.sign_in()
    admin.client.cookies.delete("__Host-csrf")
    admin.client.cookies.set("__Host-csrf", "planted", domain="testserver.local")

    response = admin.client.post(
        "/api/admin/logout", headers={"Origin": ORIGIN, "X-CSRF-Token": "planted"}
    )

    assert response.status_code == 403


def test_logout_deletes_the_session(admin):
    admin.sign_in()
    stolen = admin.client.cookies["__Host-session"]

    response = admin.client.post("/api/admin/logout", headers=admin.write_headers())

    assert response.status_code == 204
    admin.client.cookies.set("__Host-session", stolen, domain="testserver.local")
    assert not admin.signed_in()


def test_session_ends_after_30_idle_minutes(admin):
    admin.sign_in()
    admin.clock.advance(29 * 60)
    assert admin.signed_in()

    admin.clock.advance(30 * 60 + 1)

    assert not admin.signed_in()


def test_session_ends_after_12_hours_even_when_busy(admin):
    admin.sign_in()
    for _ in range(36):
        admin.clock.advance(20 * 60)
        alive = admin.signed_in()
    assert alive

    admin.clock.advance(20 * 60)

    assert not admin.signed_in()


def test_five_failures_lock_the_address(admin):
    for _ in range(5):
        assert admin.password("wrong password!").status_code == 401

    response = admin.password()

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) == 15 * 60


def test_lockout_grows_with_each_further_failure(admin):
    for _ in range(5):
        admin.password("wrong password!")
    admin.clock.advance(15 * 60 + 1)
    assert admin.password("wrong password!").status_code == 401

    assert int(admin.password().headers["retry-after"]) == 30 * 60


def test_wrong_codes_count_towards_the_lockout(admin):
    for _ in range(5):
        admin.password()
        admin.second_factor("000000")

    assert admin.password().status_code == 429


def test_ten_failures_from_many_addresses_lock_the_account(admin):
    for number in range(10):
        headers = {"Origin": ORIGIN, "Fly-Client-IP": f"192.0.2.{number}"}
        assert admin.password("wrong password!", headers=headers).status_code == 401

    headers = {"Origin": ORIGIN, "Fly-Client-IP": "198.51.100.1"}

    assert admin.password(headers=headers).status_code == 429


def test_addresses_are_stored_only_as_keyed_hashes_and_purged(admin):
    headers = {"Origin": ORIGIN, "Fly-Client-IP": "203.0.113.9"}
    admin.password("wrong password!", headers=headers)
    with Session(admin.client.app.state.engine) as db:
        keys = list(db.scalars(select(LoginThrottle.key)))
        assert not any("203.0.113.9" in key for key in keys)

        throttle.purge_expired(db, admin.clock.now + 24 * 60 * 60 + 1)

        assert list(db.scalars(select(LoginThrottle.key))) == []


def test_new_password_signs_everyone_out(admin):
    admin.sign_in()

    with Session(admin.client.app.state.engine) as db:
        accounts.reset_password(db, "another long password")

    assert not admin.signed_in()


def test_without_two_factor_nobody_signs_in(admin):
    admin.sign_in()
    with Session(admin.client.app.state.engine) as db:
        accounts.reset_totp(db)

    assert not admin.signed_in()
    assert admin.password().status_code == 401


def test_admin_responses_are_not_cached_or_indexed(admin):
    for path in ("/admin", "/admin/login", "/api/admin/session"):
        response = admin.client.get(path)
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-robots-tag"] == "noindex"
    assert "x-robots-tag" not in admin.client.get("/administrator").headers


def test_no_signup_route(admin):
    for path in ("/api/admin/signup", "/api/admin/register", "/api/admin/users"):
        assert admin.client.post(path, json={}).status_code in (404, 405)


def test_missing_keys_turn_the_admin_off(client):
    response = client.post(
        "/api/admin/login",
        json={"username": "owner", "password": PASSWORD},
        headers={"Origin": "http://testserver"},
    )

    assert response.status_code == 503
