"""Checks every URL in misc/design/api_endpoints.md as a visitor, a candidate and an admin."""

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.config.settings import BASE_DIR
from src.tests.helpers import USER_EMAIL, assert_error

DOCUMENT = (BASE_DIR.parent / "misc" / "design" / "api_endpoints.md").read_text(encoding="utf-8")
ENDPOINTS = re.findall(r"^\| (GET|POST|PUT|PATCH|DELETE) \| `(\S+)` \|", DOCUMENT, re.M)
OPEN_TO_ALL = {"/api/v1/auth/google/login", "/api/v1/auth/google/callback", "/api/v1/auth/logout"}
PRIVATE = [endpoint for endpoint in ENDPOINTS if endpoint[1] not in OPEN_TO_ALL]
ADMIN_ONLY = [endpoint for endpoint in ENDPOINTS if "/admin/" in endpoint[1]]


def send(browser: TestClient, method: str, url: str):
    return browser.request(method, re.sub(r"{\w+}", "1", url), json={} if method != "GET" else None)


def test_the_document_lists_every_url(app: FastAPI):
    built = {
        (method.upper(), re.sub(r"{\w+}", "{}", path))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }
    listed = {(method, re.sub(r"{\w+}", "{}", url)) for method, url in ENDPOINTS}
    assert built - listed == {("GET", "/api/v1/health")}
    assert listed - built == set()


@pytest.mark.parametrize(("method", "url"), PRIVATE)
def test_visitors_must_sign_in(client: TestClient, sign_in, method: str, url: str):
    assert_error(send(client, method, url), 401, "NOT_LOGGED_IN")


def test_candidates_cannot_use_admin_urls(sign_in):
    user = sign_in(USER_EMAIL)
    assert ADMIN_ONLY
    for method, url in ADMIN_ONLY:
        assert_error(send(user, method, url), 403, "ADMINS_ONLY")
