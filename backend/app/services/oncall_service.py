from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.identity import Membership, User
from app.models.operations import OnCallRotation, OnCallSchedule
from app.schemas.oncall import (
    OnCallScheduleCreate,
    OnCallScheduleResponse,
    OnCallScheduleUpdate,
    RotationMemberResponse,
)


def compute_current_oncall_index(
    anchor_time: datetime,
    rotation_hours: int,
    member_count: int,
    now: datetime | None = None,
) -> int:
    """Compute deterministic round-robin index for the active on-call responder."""
    if member_count <= 0:
        return -1
    ref_anchor = anchor_time.replace(tzinfo=UTC) if anchor_time.tzinfo is None else anchor_time.astimezone(UTC)
    ref_now = now or datetime.now(UTC)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=UTC)
    elapsed_hours = max(0.0, (ref_now - ref_anchor).total_seconds() / 3600.0)
    slot = int(elapsed_hours // max(1, rotation_hours))
    return slot % member_count


def serialize_schedule(db: Session, schedule: OnCallSchedule) -> OnCallScheduleResponse:
    rotations = list(
        db.scalars(
            select(OnCallRotation)
            .where(OnCallRotation.schedule_id == schedule.id)
            .order_by(OnCallRotation.position.asc())
        ).all()
    )
    members: list[RotationMemberResponse] = []
    for rot in rotations:
        user = db.get(User, rot.user_id)
        if user:
            members.append(
                RotationMemberResponse(
                    user_id=user.id,
                    full_name=user.full_name,
                    email=user.email,
                    position=rot.position,
                )
            )
    idx = compute_current_oncall_index(schedule.anchor_time, schedule.rotation_hours, len(members))
    current = members[idx] if 0 <= idx < len(members) else None
    return OnCallScheduleResponse(
        id=schedule.id,
        organization_id=schedule.organization_id,
        name=schedule.name,
        description=schedule.description,
        timezone=schedule.timezone,
        rotation_hours=schedule.rotation_hours,
        anchor_time=schedule.anchor_time,
        rotations=members,
        current_oncall=current,
        created_at=schedule.created_at,
    )


def _validate_org_members(db: Session, org_id: str, user_ids: list[str]) -> None:
    if not user_ids:
        return
    valid_ids = set(
        db.scalars(
            select(Membership.user_id).where(
                Membership.organization_id == org_id,
                Membership.user_id.in_(user_ids),
            )
        ).all()
    )
    missing = [uid for uid in user_ids if uid not in valid_ids]
    if missing:
        raise NotFoundError("One or more rotation members do not belong to this organization.")


def create_schedule(db: Session, org_id: str, payload: OnCallScheduleCreate) -> OnCallSchedule:
    _validate_org_members(db, org_id, payload.member_user_ids)
    schedule = OnCallSchedule(
        organization_id=org_id,
        name=payload.name.strip(),
        description=payload.description,
        timezone=payload.timezone,
        rotation_hours=payload.rotation_hours,
    )
    db.add(schedule)
    db.flush()
    for idx, uid in enumerate(payload.member_user_ids):
        db.add(OnCallRotation(schedule_id=schedule.id, user_id=uid, position=idx))
    db.commit()
    db.refresh(schedule)
    return schedule


def update_schedule(
    db: Session, org_id: str, schedule_id: str, payload: OnCallScheduleUpdate
) -> OnCallSchedule:
    schedule = db.scalar(
        select(OnCallSchedule).where(
            OnCallSchedule.id == schedule_id,
            OnCallSchedule.organization_id == org_id,
        )
    )
    if not schedule:
        raise NotFoundError("On-call schedule not found.")
    data = payload.model_dump(exclude_unset=True)
    member_ids = data.pop("member_user_ids", None)
    for field, value in data.items():
        setattr(schedule, field, value)
    if member_ids is not None:
        _validate_org_members(db, org_id, member_ids)
        existing = list(
            db.scalars(select(OnCallRotation).where(OnCallRotation.schedule_id == schedule.id)).all()
        )
        for item in existing:
            db.delete(item)
        db.flush()
        for idx, uid in enumerate(member_ids):
            db.add(OnCallRotation(schedule_id=schedule.id, user_id=uid, position=idx))
    db.commit()
    db.refresh(schedule)
    return schedule
