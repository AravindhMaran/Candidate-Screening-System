from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from src.models.base_model import Base


class BaseRepository[T: Base]:
    """Common queries. Soft-deleted rows are hidden unless asked for.

    Repositories never commit: the service decides when a piece of work is complete.
    """

    model: type[T]

    def __init__(self, session: Session) -> None:
        self.session = session

    def query(self, *, include_inactive: bool = False) -> Select[tuple[T]]:
        statement = select(self.model)
        return statement if include_inactive else statement.where(self.model.is_active)

    def get(self, row_id: int, *, include_inactive: bool = False) -> T | None:
        statement = self.query(include_inactive=include_inactive).where(self.model.id == row_id)
        return self.session.scalar(statement)

    def list_all(self, *, include_inactive: bool = False) -> list[T]:
        statement = self.query(include_inactive=include_inactive).order_by(self.model.id)
        return list(self.session.scalars(statement))

    def add(self, row: T) -> T:
        self.session.add(row)
        self.session.flush()
        return row

    def soft_delete(self, row: T) -> None:
        row.is_active = False
        self.session.flush()

    def restore(self, row: T) -> None:
        row.is_active = True
        self.session.flush()

    def hard_delete(self, row: T) -> None:
        """Remove the row for good. The database removes the rows that belong to it."""
        self.session.delete(row)
        self.session.flush()
        # Forget loaded copies of rows the database has just removed or changed.
        self.session.expire_all()
