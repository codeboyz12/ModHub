"""HTTP layer of the instructor area: /api/instructor/*, as in docs/api/openapi.yaml."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth import require_role

# The guard is on the router, so every endpoint added here is instructor-only.
router = APIRouter(
    prefix="/instructor",
    tags=["instructor"],
    dependencies=[Depends(require_role("instructor"))],
)


class Ping(BaseModel):
    """Schema `Ping` in the contract."""

    status: Literal["ok"] = "ok"


@router.get("/ping")
def ping() -> Ping:
    """Does nothing but answer: it proves that the role guard works."""
    return Ping()
