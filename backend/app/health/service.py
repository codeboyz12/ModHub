"""Business logic of the health check: decide whether the service is ready."""

from sqlalchemy.orm import Session

from app.health import repository
from app.shared.config import get_settings
from app.shared.errors import ServiceUnavailableError


def check_health(session: Session) -> dict[str, str]:
    if not repository.database_answers(session):
        raise ServiceUnavailableError("The database does not answer.")
    return {"status": "ok", "db": "ok", "version": get_settings().app_version}
