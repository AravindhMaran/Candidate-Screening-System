from functools import lru_cache

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from src.config.settings import get_settings
from src.models.base_model import Base
from src.utils import clock


class AuditedSession(Session):
    """Fills in the audit columns. Set `session.info["user_id"]` to the logged-in user."""


@event.listens_for(AuditedSession, "before_flush")
def fill_audit_columns(session: Session, flush_context: object, instances: object) -> None:
    now = clock.now()
    user_id = session.info.get("user_id")
    for row in session.new:
        if isinstance(row, Base):
            row.created_at = row.modified_at = now
            row.created_by = row.modified_by = user_id
    for row in session.dirty:
        if isinstance(row, Base) and session.is_modified(row):
            row.modified_at = now
            row.modified_by = user_id


def create_db_engine(url: str, *, enforce_foreign_keys: bool = True) -> Engine:
    # hide_parameters keeps resume text and other private values out of error messages.
    engine = create_engine(url, hide_parameters=True)
    if enforce_foreign_keys:

        @event.listens_for(engine, "connect")
        def switch_on_foreign_keys(connection, record) -> None:
            # SQLite ignores foreign keys unless every connection asks for them.
            connection.execute("PRAGMA foreign_keys = ON")

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[AuditedSession]:
    return sessionmaker(engine, class_=AuditedSession)


@lru_cache
def get_session_factory() -> sessionmaker[AuditedSession]:
    return create_session_factory(create_db_engine(get_settings().database_url))
