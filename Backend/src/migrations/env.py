from alembic import context
from alembic.autogenerate.api import AutogenContext

from src.config.settings import get_settings
from src.database.database import create_db_engine
from src.database.types import UTCDateTime
from src.models import Base


def render_item(kind: str, item: object, autogen_context: AutogenContext) -> str | bool:
    """Write our date type as a plain DateTime, so old migrations never import app code."""
    if kind == "type" and isinstance(item, UTCDateTime):
        return "sa.DateTime()"
    return False


def run_migrations() -> None:
    # SQLite changes a table by copying it and dropping the original. With foreign keys
    # on, that drop would delete the linked rows, so they are off here and checked after.
    url = context.config.attributes.get("database_url") or get_settings().database_url
    engine = create_db_engine(url, enforce_foreign_keys=False)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=True,
            render_item=render_item,
        )
        with context.begin_transaction():
            context.run_migrations()
        broken = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
    engine.dispose()
    if broken:
        raise RuntimeError(f"The migration left {len(broken)} broken links between tables.")


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported.")
run_migrations()
