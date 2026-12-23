"""Database access for the health check. SQL lives only in repositories."""

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def database_answers(session: Session) -> bool:
    """Run a trivial query. False when the database cannot be reached."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("health check: the database did not answer", exc_info=True)
        return False
    return True
