from dataclasses import replace

import pytest
from conftest import ORIGIN, PASSWORD
from sqlalchemy import select
from sqlalchemy.orm import Session

from portfolio.auth import accounts, throttle
from portfolio.auth.models import AdminSession, AdminUser, LoginThrottle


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


def trust_fly(admin):
    admin.client.app.state.settings.trust_fly_headers = True


def test_a_spoofed_address_header_is_ignored_by_default(admin):
    for number in range(5):
        headers = {"Origin": ORIGIN, "Fly-Client-IP": f"192.0.2.{number}"}
        assert admin.password("wrong password!", headers=headers).status_code == 401

    headers = {"Origin": ORIGIN, "Fly-Client-IP": "198.51.100.1"}

    assert admin.password(headers=headers).status_code == 429


def test_the_fly_address_header_is_used_when_trusted(admin):
    trust_fly(admin)
    for _ in range(5):
        headers = {"Origin": ORIGIN, "Fly-Client-IP": "192.0.2.1"}
        assert admin.password("wrong password!", headers=headers).status_code == 401

    other = {"Origin": ORIGIN, "Fly-Client-IP": "198.51.100.1"}

    assert admin.password(headers=other).status_code == 204


def test_a_few_failures_from_many_addresses_do_not_lock_the_owner_out(admin):
    trust_fly(admin)
    for number in range(30):
        headers = {"Origin": ORIGIN, "Fly-Client-IP": f"192.0.2.{number}"}
        assert admin.password("wrong password!", headers=headers).status_code == 401

    headers = {"Origin": ORIGIN, "Fly-Client-IP": "198.51.100.1"}

    assert admin.password(headers=headers).status_code == 204


def test_an_account_wide_flood_pauses_logins_only_briefly(admin, monkeypatch):
    monkeypatch.setattr(throttle, "ACCOUNT_LIMIT", replace(throttle.ACCOUNT_LIMIT, failures=12))
    trust_fly(admin)
    for number in range(throttle.ACCOUNT_LIMIT.failures):
        headers = {"Origin": ORIGIN, "Fly-Client-IP": f"10.0.0.{number}"}
        assert admin.password("wrong password!", headers=headers).status_code == 401
    headers = {"Origin": ORIGIN, "Fly-Client-IP": "198.51.100.1"}

    locked = admin.password(headers=headers)

    assert locked.status_code == 429
    assert int(locked.headers["retry-after"]) <= 5 * 60
    admin.clock.advance(5 * 60 + 1)
    assert admin.password(headers=headers).status_code == 204


def test_addresses_are_stored_only_as_keyed_hashes_and_purged(admin):
    trust_fly(admin)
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
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 503


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/api/admin/login", '{"username": "owner", "password": "\\ud800"}'),
        ("/api/admin/login", '{"username": "\\udfff", "password": "x"}'),
        ("/api/admin/login/code", '{"code": "\\ud800"}'),
        ("/api/admin/login", "not json"),
        ("/api/admin/login", '{"username": 1e999999, "password": "x"}'),
    ],
)
@pytest.mark.parametrize("content_type", ["application/json", "text/plain"])
def test_broken_login_text_is_refused_not_a_crash(admin, path, body, content_type):
    headers = {"Origin": ORIGIN, "Content-Type": content_type}

    assert admin.client.post(path, content=body, headers=headers).status_code == 422
