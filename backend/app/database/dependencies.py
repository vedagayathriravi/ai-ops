"""FastAPI dependencies that manage request-scoped database resources."""

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Provide a session for one request and always return its connection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
