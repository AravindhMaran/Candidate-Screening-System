import re
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from scripts.create_admin import create_admin
from src.config.settings import get_settings
from src.main import create_app
from src.models import User, UserRole
from src.repositories.user_repository import UserRepository
from src.services.google_service import get_google_client
from src.tests.helpers import ADMIN_EMAIL, USER_EMAIL, assert_error

ME = "/api/v1/auth/me"
USERS = "/api/v1/admin/users"


def find(session: Session, email: str) -> User | None:
    return UserRepository(session).get_by_email(email, include_inactive=True)


def assert_login_refused(browser: TestClient, error_code: str) -> None:
    location = browser.login_response.headers["location"]
    assert location == f"http://frontend.test/login?error={error_code}"
    assert_error(browser.get(ME), 401, "NOT_LOGGED_IN")


# --- Signing in ---


def test_new_user_is_created_once(session: Session, sign_in):
    browser = sign_in(USER_EMAIL)
    assert browser.login_response.headers["location"] == "http://frontend.test"
    user = find(session, USER_EMAIL)
    assert browser.get(ME).json()["data"] == {
        "id": user.id,
        "email": USER_EMAIL,
        "full_name": "Test Person",
        "role": "user",
    }
    assert user.last_login_at is not None
    assert user.created_by == user.modified_by == user.id

    sign_in(USER_EMAIL)
    assert len(UserRepository(session).list_all()) == 1


def test_admin_added_by_the_script_is_recognised(session: Session, admin: TestClient):
    assert admin.get(ME).json()["data"]["role"] == "admin"
    assert find(session, ADMIN_EMAIL).google_id == f"google-{ADMIN_EMAIL}"


def test_user_is_found_by_google_id_after_changing_email(session: Session, sign_in):
    sign_in(USER_EMAIL, sub="same-person")
    browser = sign_in("new-address@example.com", sub="same-person")
    assert browser.get(ME).json()["data"]["email"] == USER_EMAIL


@pytest.mark.parametrize("verified", [False, None, "false"])
def test_unverified_email_is_refused(session: Session, sign_in, verified):
    create_admin(session, ADMIN_EMAIL, "The Admin")
    session.commit()
    assert_login_refused(sign_in(ADMIN_EMAIL, email_verified=verified), "EMAIL_NOT_VERIFIED")
    assert find(session, ADMIN_EMAIL).google_id is None


def test_another_google_account_cannot_take_over_an_email(sign_in):
    sign_in(USER_EMAIL, sub="first")
    assert_login_refused(sign_in(USER_EMAIL, sub="second"), "LOGIN_FAILED")


def test_deactivated_user_cannot_sign_in(session: Session, sign_in):
    sign_in(USER_EMAIL)
    UserRepository(session).soft_delete(find(session, USER_EMAIL))
    session.commit()
    assert_login_refused(sign_in(USER_EMAIL), "ACCOUNT_DEACTIVATED")


@pytest.mark.parametrize("query", ["", "?code=stolen&state=made-up", "?error=access_denied"])
def test_callback_without_a_real_login_is_refused(client: TestClient, query: str):
    # Uses the real Authlib client, so this checks its protection against forged logins.
    response = client.get(f"/api/v1/auth/google/callback{query}", follow_redirects=False)
    assert response.headers["location"] == "http://frontend.test/login?error=LOGIN_FAILED"


def test_login_page_shows_an_error_if_google_is_unreachable(app, client: TestClient):
    class Unreachable:
        async def authorize_redirect(self, *args, **kwargs):
            raise httpx.ConnectError("offline")

    app.dependency_overrides[get_google_client] = lambda: Unreachable()
    response = client.get("/api/v1/auth/google/login", follow_redirects=False)
    assert response.headers["location"] == "http://frontend.test/login?error=LOGIN_FAILED"


def test_login_sends_the_right_request_to_google(client: TestClient, monkeypatch):
    google = get_google_client()
    monkeypatch.setattr(
        google,
        "server_metadata",
        {"_loaded_at": 1, "authorization_endpoint": "https://google.test/auth"},
    )
    response = client.get("/api/v1/auth/google/login", follow_redirects=False)
    query = parse_qs(urlparse(response.headers["location"]).query)
    assert query["redirect_uri"] == ["http://localhost:8000/api/v1/auth/google/callback"]
    assert query["scope"] == ["openid email profile"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["state"] and query["nonce"]
    assert "test-client-secret" not in response.headers["location"]


# --- The session ---


def test_cookie_is_protected(sign_in):
    cookie = sign_in(USER_EMAIL).login_response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_cookie_needs_https_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    try:
        app = create_app()
    finally:
        get_settings.cache_clear()
    session_layer = next(m for m in app.user_middleware if "https_only" in m.kwargs)
    assert session_layer.kwargs["https_only"] is True


def test_changed_cookie_is_ignored(sign_in):
    browser = sign_in(USER_EMAIL)
    value = browser.cookies["session"]
    browser.cookies.clear()
    browser.cookies.set("session", ("A" if value[0] != "A" else "B") + value[1:])
    assert_error(browser.get(ME), 401, "NOT_LOGGED_IN")


def test_sign_out(sign_in):
    browser = sign_in(USER_EMAIL)
    assert browser.post("/api/v1/auth/logout").status_code == 200
    assert_error(browser.get(ME), 401, "NOT_LOGGED_IN")


def test_deactivated_user_is_blocked_on_the_next_request(session: Session, sign_in, admin):
    browser = sign_in(USER_EMAIL)
    user_id = find(session, USER_EMAIL).id
    assert admin.patch(f"{USERS}/{user_id}", json={"is_active": False}).status_code == 200
    assert_error(browser.get(ME), 401, "ACCOUNT_DEACTIVATED")


# --- Admin pages ---


def test_every_admin_url_is_only_for_admins(app, sign_in):
    visitor, user = TestClient(app), sign_in(USER_EMAIL)
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/admin"):
            continue
        url = re.sub(r"{\w+}", "1", path)
        for method in operations:
            assert_error(visitor.request(method, url), 401, "NOT_LOGGED_IN")
            assert_error(user.request(method, url), 403, "ADMINS_ONLY")
            checked += 1
    assert checked >= 19


def test_admin_sees_active_and_deactivated_users(session: Session, sign_in, admin):
    sign_in(USER_EMAIL)
    user_id = find(session, USER_EMAIL).id
    assert admin.delete(f"{USERS}/{user_id}").status_code == 200
    users = {user["email"]: user for user in admin.get(USERS).json()["data"]}
    assert users[ADMIN_EMAIL]["is_active"] is True
    assert users[USER_EMAIL]["is_active"] is False
    assert "google_id" not in users[USER_EMAIL]
    assert admin.get(f"{USERS}/{user_id}").json()["data"]["email"] == USER_EMAIL


def test_admin_changes_role_and_reactivates(session: Session, sign_in, admin):
    sign_in(USER_EMAIL)
    user = find(session, USER_EMAIL)
    changed = admin.patch(f"{USERS}/{user.id}", json={"role": "admin", "is_active": False})
    assert changed.json()["data"]["role"] == "admin"
    admin.patch(f"{USERS}/{user.id}", json={"is_active": True})
    assert user.is_active and user.role == UserRole.ADMIN
    assert user.modified_by == find(session, ADMIN_EMAIL).id


def test_admin_deletes_a_user_permanently(session: Session, sign_in, admin):
    browser = sign_in(USER_EMAIL)
    user_id = find(session, USER_EMAIL).id
    assert admin.delete(f"{USERS}/{user_id}?permanent=true").status_code == 200
    assert find(session, USER_EMAIL) is None
    assert_error(browser.get(ME), 401, "NOT_LOGGED_IN")


def test_admin_cannot_change_or_delete_themselves(session: Session, admin):
    url = f"{USERS}/{find(session, ADMIN_EMAIL).id}"
    assert_error(admin.patch(url, json={"role": "user"}), 409, "CANNOT_CHANGE_SELF")
    assert_error(admin.delete(url), 409, "CANNOT_CHANGE_SELF")
    assert_error(admin.delete(f"{url}?permanent=true"), 409, "CANNOT_CHANGE_SELF")
    assert find(session, ADMIN_EMAIL).role == UserRole.ADMIN


def test_bad_admin_requests(admin):
    assert_error(admin.get(f"{USERS}/999"), 404, "USER_NOT_FOUND")
    assert_error(admin.patch(f"{USERS}/999", json={"role": "owner"}), 422, "VALIDATION_ERROR")
    assert_error(admin.patch(f"{USERS}/999", json={"email": "x@y.z"}), 422, "VALIDATION_ERROR")
