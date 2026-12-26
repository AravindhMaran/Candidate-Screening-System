import logging
import uuid
from datetime import datetime

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

from src.config.settings import Settings, get_settings
from src.main import create_app
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import APP_LOGGER

SECRET_TEXT = "private-resume-text"


class Item(BaseModel):
    count: int


@pytest.fixture
def app(app: FastAPI) -> FastAPI:
    """The real app plus routes that fail in each way we need to check."""

    @app.get("/test/expected")
    def expected() -> None:
        raise CustomAppException(status.HTTP_409_CONFLICT, ErrorCode.BAD_REQUEST, "Clear reason.")

    @app.get("/test/bug")
    def bug() -> None:
        raise RuntimeError(SECRET_TEXT)

    @app.post("/test/items")
    def items(item: Item) -> None:
        return None

    return app


@pytest.fixture
def app_logs(caplog: pytest.LogCaptureFixture, app: FastAPI):
    logger = logging.getLogger(APP_LOGGER)
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)


def assert_error(response, status_code: int, error_code: str) -> dict:
    body = response.json()
    assert response.status_code == status_code
    assert set(body) == {"request_id", "timestamp", "code", "error_code", "message", "data"}
    assert body["code"] == status_code
    assert body["error_code"] == error_code
    uuid.UUID(body["request_id"])
    assert datetime.fromisoformat(body["timestamp"]).tzinfo is not None
    return body


def test_health_uses_the_standard_success_format(client: TestClient):
    response = client.get("/api/v1/health")
    body = response.json()
    assert response.status_code == 200
    assert set(body) == {"request_id", "timestamp", "code", "message", "data"}
    assert body["code"] == 200
    uuid.UUID(body["request_id"])


def test_each_request_gets_its_own_id(client: TestClient):
    first = client.get("/api/v1/health").json()["request_id"]
    second = client.get("/api/v1/health").json()["request_id"]
    assert first != second


def test_health_is_only_available_under_the_prefix(client: TestClient):
    assert_error(client.get("/health"), 404, "NOT_FOUND")


def test_expected_error(client: TestClient):
    body = assert_error(client.get("/test/expected"), 409, "BAD_REQUEST")
    assert body["message"] == "Clear reason."


def test_invalid_data_names_the_field_but_not_the_value(client: TestClient):
    response = client.post("/test/items", json={"count": SECRET_TEXT})
    body = assert_error(response, 422, "VALIDATION_ERROR")
    assert body["data"]["fields"][0]["field"] == "body.count"
    assert SECRET_TEXT not in response.text


def test_wrong_method(client: TestClient):
    response = client.post("/api/v1/health")
    assert_error(response, 405, "METHOD_NOT_ALLOWED")
    assert "GET" in response.headers["allow"]


def test_bug_is_logged_but_not_shown(client: TestClient, app_logs):
    response = client.get("/test/bug")
    body = assert_error(response, 500, "INTERNAL_ERROR")
    assert SECRET_TEXT not in response.text

    record = next(r for r in app_logs.records if r.getMessage() == "Unexpected error")
    assert record.exc_info
    assert record.request_id == body["request_id"]


def test_query_string_is_not_logged(client: TestClient, app_logs):
    client.get("/api/v1/health?code=google-login-code")
    messages = [r.getMessage() for r in app_logs.records]
    assert any("/api/v1/health" in m for m in messages)
    assert not any("google-login-code" in m for m in messages)
    assert logging.getLogger("uvicorn.access").disabled


@pytest.mark.parametrize("secret", ["", "too-short"])
def test_bad_setting_is_named_without_its_value(monkeypatch, secret: str):
    monkeypatch.setenv("SESSION_SECRET", secret)
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit) as error:
            get_settings()
    finally:
        get_settings.cache_clear()
    assert "SESSION_SECRET" in str(error.value)
    assert "too-short" not in str(error.value)


def test_missing_setting_is_named(monkeypatch):
    monkeypatch.delenv("SESSION_SECRET")
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit, match="SESSION_SECRET"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_docs_are_off_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())
    finally:
        get_settings.cache_clear()
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
