from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.identity import Membership, OrgRole
from app.models.operations import OnCallSchedule
from app.schemas.oncall import (
    OnCallScheduleCreate,
    OnCallScheduleResponse,
    OnCallScheduleUpdate,
)
from app.services import oncall_service

router = APIRouter(prefix="/oncall", tags=["On-Call Schedules"])


@router.get("", response_model=list[OnCallScheduleResponse])
def list_schedules(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[OnCallScheduleResponse]:
    schedules = list(
        db.scalars(
            select(OnCallSchedule)
            .where(OnCallSchedule.organization_id == membership.organization_id)
            .order_by(OnCallSchedule.created_at.desc())
        ).all()
    )
    return [oncall_service.serialize_schedule(db, s) for s in schedules]


@router.post("", response_model=OnCallScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: OnCallScheduleCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> OnCallScheduleResponse:
    sched = oncall_service.create_schedule(db, membership.organization_id, payload)
    return oncall_service.serialize_schedule(db, sched)


@router.patch("/{schedule_id}", response_model=OnCallScheduleResponse)
def update_schedule(
    schedule_id: str,
    payload: OnCallScheduleUpdate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> OnCallScheduleResponse:
    sched = oncall_service.update_schedule(db, membership.organization_id, schedule_id, payload)
    return oncall_service.serialize_schedule(db, sched)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(
    schedule_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    sched = db.scalar(
        select(OnCallSchedule).where(
            OnCallSchedule.id == schedule_id,
            OnCallSchedule.organization_id == membership.organization_id,
        )
    )
    if not sched:
        raise NotFoundError("On-call schedule not found.")
    db.delete(sched)
    db.commit()
