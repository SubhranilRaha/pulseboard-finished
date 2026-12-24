"""Database connection and table creation."""

import logging
import time
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


def get_session() -> Iterator[Session]:
    """Give each API request its own database session."""
    with SessionLocal() as session:
        yield session


def create_tables(attempts: int = 30, wait_seconds: float = 2) -> None:
    """Create missing tables. Retry, because the database may still be starting."""
    for attempt in range(1, attempts + 1):
        try:
            Base.metadata.create_all(engine)
            return
        except OperationalError:
            if attempt == attempts:
                raise
            logger.warning("Database is not ready (attempt %s of %s)", attempt, attempts)
            time.sleep(wait_seconds)
