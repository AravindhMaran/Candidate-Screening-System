from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.database.database import get_session_factory


def get_db() -> Iterator[Session]:
    """One database session per request. Anything a service has not committed is undone."""
    with get_session_factory()() as session:
        yield session


DbSession = Annotated[Session, Depends(get_db)]
