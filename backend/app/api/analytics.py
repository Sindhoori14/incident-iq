from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership
from app.core.database import get_db
from app.models.identity import Membership
from app.services.analytics_service import compute_daily_trends, compute_overview_metrics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return compute_overview_metrics(db, membership.organization_id)


@router.get("/trends")
def get_trends(
    days: int = Query(default=14, ge=7, le=90),
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return compute_daily_trends(db, membership.organization_id, days=days)
