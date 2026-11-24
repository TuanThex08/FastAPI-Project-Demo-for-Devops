"""Health, liveness and readiness probes.

- /healthz  -> liveness  (is the process up?)   — used by Kubernetes livenessProbe
- /readyz   -> readiness (can it serve traffic? e.g. DB reachable) — readinessProbe
- /health   -> simple alias for liveness
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import HealthStatus, ReadinessStatus

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthStatus)
@router.get("/healthz", response_model=HealthStatus)
def liveness() -> HealthStatus:
    return HealthStatus(status="ok")


@router.get("/readyz", response_model=ReadinessStatus)
def readiness(db: Session = Depends(get_db)) -> ReadinessStatus:
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        logger.error("Readiness check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="database unavailable",
        ) from exc
    return ReadinessStatus(status="ready", database="connected")
