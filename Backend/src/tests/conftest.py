import os

# Set before the app is imported, so tests never use the real .env file or database.
os.environ["APP_ENV"] = "development"
os.environ["LOG_LEVEL"] = "INFO"
os.environ["SESSION_SECRET"] = "test-only-secret-that-is-long-enough"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-client-secret"
os.environ["FRONTEND_URL"] = "http://frontend.test"

import shutil
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from scripts.create_admin import create_admin
from src.config.settings import BASE_DIR, get_settings
from src.database.database import create_db_engine, create_session_factory
from src.dependencies.database_dependencies import get_db
from src.main import create_app
from src.services.google_service import get_google_client
from src.tests.helpers import ADMIN_EMAIL
from src.utils import clock as app_clock


def sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


def alembic_config(path: Path) -> Config:
    config = Config(BASE_DIR / "alembic.ini")
    config.attributes["database_url"] = sqlite_url(path)
    return config


@pytest.fixture(autouse=True)
def resume_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Tests never write to the real resume folder."""
    folder = tmp_path / "resumes"
    monkeypatch.setattr(get_settings(), "resume_folder", folder)
    return folder


class FakeClock:
    """Time stands still until a test moves it."""

    def __init__(self) -> None:
        self.time = datetime(2026, 12, 23, 10, 0, tzinfo=UTC)

    def advance(self, **amount: float) -> None:
        self.time += timedelta(**amount)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(app_clock, "now", lambda: fake.time)
    return fake


@pytest.fixture
def app() -> FastAPI:
    return create_app()


class FakeGoogle:
    """Stands in for Google: says that whoever is in `account` has just signed in."""

    def __init__(self) -> None:
        self.account: dict = {}

    async def authorize_access_token(self, request) -> dict:
        return {"userinfo": self.account}


@pytest.fixture
def google(app: FastAPI) -> FakeGoogle:
    fake = FakeGoogle()
    app.dependency_overrides[get_google_client] = lambda: fake
    return fake


@pytest.fixture
def sign_in(app: FastAPI, session: Session, google: FakeGoogle):
    """Sign in through the real callback and return a browser that holds the cookie."""

    def one_session_per_test() -> Iterator[Session]:
        try:
            yield session
        finally:
            session.rollback()  # As in get_db, anything not committed is undone.

    app.dependency_overrides[get_db] = one_session_per_test

    def sign_in(email: str, **claims) -> TestClient:
        google.account = {
            "sub": f"google-{email}",
            "email": email,
            "email_verified": True,
            "name": "Test Person",
        } | claims
        browser = TestClient(app, raise_server_exceptions=False, follow_redirects=False)
        browser.login_response = browser.get("/api/v1/auth/google/callback")
        return browser

    return sign_in


@pytest.fixture
def admin(session: Session, sign_in) -> TestClient:
    create_admin(session, ADMIN_EMAIL, "The Admin")
    session.commit()
    return sign_in(ADMIN_EMAIL)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # Unexpected errors should become a 500 response, as they do on the real server.
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture(scope="session")
def migrated_database(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An empty database built by the real migrations, copied for each test."""
    path = tmp_path_factory.mktemp("database") / "migrated.db"
    command.upgrade(alembic_config(path), "head")
    return path


@pytest.fixture
def session(migrated_database: Path, tmp_path: Path) -> Iterator[Session]:
    path = tmp_path / "test.db"
    shutil.copy(migrated_database, path)
    engine = create_db_engine(sqlite_url(path))
    with create_session_factory(engine)() as session:
        yield session
    engine.dispose()
