"""Health checks used by Docker, load balancers and monitoring."""

from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from app.core.deps import SessionDep

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable"] | None = None


@router.get("/health", response_model=HealthOut)
async def liveness() -> HealthOut:
    """The process is up. Does not touch the database."""
    return HealthOut(status="ok")


@router.get("/health/ready", response_model=HealthOut)
async def readiness(session: SessionDep, response: Response) -> HealthOut:
    """The API can serve traffic (database reachable)."""
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthOut(status="unavailable", database="unavailable")
    return HealthOut(status="ok", database="ok")
