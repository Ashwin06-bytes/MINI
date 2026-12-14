"""Database engine and session management (SQLite dev + PostgreSQL 16 prod)."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from fedguard.config import get_settings
from fedguard.db.models import Base


def create_engine_from_url(database_url: str, *, echo: bool = False) -> Engine:
    """Create a dialect-portable SQLAlchemy 2.0 engine."""
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        database_url,
        echo=echo,
        future=True,
        pool_pre_ping=True,
        connect_args=connect_args,
    )

    if database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


@lru_cache
def get_engine() -> Engine:
    """Return cached default engine from application settings."""
    settings = get_settings()
    return create_engine_from_url(settings.database_url)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Return cached sessionmaker bound to the default engine."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def init_db(engine: Engine | None = None) -> None:
    """Create all tables on the target engine (used in dev/tests)."""
    target = engine or get_engine()
    Base.metadata.create_all(bind=target)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()
