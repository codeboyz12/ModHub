"""HTTP layer of the health check: GET /api/health, as in docs/api/openapi.yaml."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.health import service
from app.shared.db import get_session

router = APIRouter(tags=["platform"])


class Health(BaseModel):
    """Schema `Health` in the contract."""

    status: Literal["ok"]
    db: Literal["ok"]
    version: str


@router.get("/health")
def get_health(session: Annotated[Session, Depends(get_session)]) -> Health:
    return Health(**service.check_health(session))
