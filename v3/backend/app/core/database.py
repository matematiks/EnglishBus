from __future__ import annotations

from typing import Generator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    """Tum SQLAlchemy 2.0 ORM modellerinin ortak taban sinifi."""


def create_sqlite_engine(database_url: str) -> Engine:
    """SQLite icin foreign key ve WAL destekli engine olusturur."""
    engine = create_engine(
        database_url,
        connect_args={
            "check_same_thread": False,
            "timeout": 30,
        },
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
        except Exception:
            # Bellek ici (:memory:) veritabanlarinda WAL desteklenmeyebilir
            pass
        cursor.close()

    return engine


DATABASE_URL = f"sqlite:///{settings.DB_PATH}"
engine = create_sqlite_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(target_engine: Engine = engine) -> None:
    """Veritabani tablolarini olusturur."""
    import app.models.entities  # noqa: F401

    Base.metadata.create_all(bind=target_engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI endpoint'leri icin SQLAlchemy session saglayicisi."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
