from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: Literal["development", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'app.db').as_posix()}"
    session_secret: SecretStr = Field(min_length=32)
    google_client_id: str = Field(min_length=1)
    google_client_secret: SecretStr = Field(min_length=1)
    resume_folder: Path = BASE_DIR / "storage" / "resumes"
    # Must be exactly the redirect URI entered in Google Cloud Console.
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/google/callback"
    # Where the browser goes after signing in.
    frontend_url: str = "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        # Name the settings only. The full error could print a secret value.
        names = ", ".join(sorted({str(e["loc"][0]).upper() for e in error.errors()}))
        raise SystemExit(
            f"Missing or invalid settings: {names}. Check Backend/.env against .env.example."
        ) from None
