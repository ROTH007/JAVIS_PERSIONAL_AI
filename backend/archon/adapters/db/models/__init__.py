"""ORM models. Phase 1 has only the declarative Base; tables come with their phases."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
