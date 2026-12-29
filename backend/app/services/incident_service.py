import csv
import io
import math
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.identity import Membership, User
from app.models.incident import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentTimelineEvent,
    Service,
    TimelineEventType,
)
from app.schemas.incident import (
    IncidentCreate,
    IncidentResponse,
    IncidentUpdate,
    TimelineEventResponse,
)
from app.services.sla_engine import compute_sla_deadlines, evaluate_sla_breaches
from app.services.state_machine import validate_transition

SEVERITY_ORDER = [
    IncidentSeverity.SEV4,
    IncidentSeverity.SEV3,
    IncidentSeverity.SEV2,
    IncidentSeverity.SEV1,
]


def _next_incident_key(db: Session, org_id: str) -> str:
    count = db.scalar(select(func.count(Incident.id)).where(Incident.organization_id == org_id)) or 0
    candidate = f"INC-{1001 + count}"
    while db.scalar(select(Incident.id).where(Incident.incident_key == candidate)):
        count += 1
        candidate = f"INC-{1001 + count}"
    return candidate


def serialize_incident(
    db: Session,
    incident: Incident,
    *,
    service_map: dict[str, str] | None = None,
    user_map: dict[str, str] | None = None,
) -> IncidentResponse:
    if service_map is not None:
        service_name = service_map.get(incident.service_id) if incident.service_id else None
    else:
        svc = db.get(Service, incident.service_id) if incident.service_id else None
        service_name = svc.name if svc else None
    if user_map is not None:
        assignee_name = user_map.get(incident.assignee_id) if incident.assignee_id else None
    else:
        assignee = db.get(User, incident.assignee_id) if incident.assignee_id else None
        assignee_name = assignee.full_name if assignee else None
    breaches = evaluate_sla_breaches(
        incident.sla_ack_due_at,
        incident.sla_resolve_due_at,
        incident.acknowledged_at,
        incident.resolved_at,
    )
    return IncidentResponse(
        id=incident.id,
        organization_id=incident.organization_id,
        service_id=incident.service_id,
        service_name=service_name,
        incident_key=incident.incident_key,
        title=incident.title,
        description=incident.description,
        severity=incident.severity,
        status=incident.status,
        source=incident.source,
        created_by_id=incident.created_by_id,
        assignee_id=incident.assignee_id,
        assignee_name=assignee_name,
        sla_ack_due_at=incident.sla_ack_due_at,
        sla_resolve_due_at=incident.sla_resolve_due_at,
        ack_breached=breaches["ack_breached"],
        resolve_breached=breaches["resolve_breached"],
        acknowledged_at=incident.acknowledged_at,
        resolved_at=incident.resolved_at,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )


def serialize_incidents_batch(db: Session, incidents: list[Incident]) -> list[IncidentResponse]:
    """Serialize a list of incidents with batched service and user lookups (avoids N+1 queries)."""
    service_ids = {i.service_id for i in incidents if i.service_id}
    user_ids = {i.assignee_id for i in incidents if i.assignee_id}
    svc_map = (
        dict(db.execute(select(Service.id, Service.name).where(Service.id.in_(service_ids))).all())
        if service_ids
        else {}
    )
    usr_map = (
        dict(db.execute(select(User.id, User.full_name).where(User.id.in_(user_ids))).all())
        if user_ids
        else {}
    )
    return [serialize_incident(db, inc, service_map=svc_map, user_map=usr_map) for inc in incidents]


def get_incident_or_404(db: Session, org_id: str, incident_id: str) -> Incident:
    incident = db.scalar(
        select(Incident).where(Incident.id == incident_id, Incident.organization_id == org_id)
    )
    if not incident:
        raise NotFoundError("Incident not found.")
    return incident


def create_incident(
    db: Session,
    org_id: str,
    payload: IncidentCreate,
    actor_id: str | None,
) -> Incident:
    if payload.service_id:
        svc = db.scalar(
            select(Service).where(Service.id == payload.service_id, Service.organization_id == org_id)
        )
        if not svc:
            raise NotFoundError("Referenced service not found in this organization.")
    if payload.assignee_id:
        member = db.scalar(
            select(Membership).where(
                Membership.user_id == payload.assignee_id,
                Membership.organization_id == org_id,
            )
        )
        if not member:
            raise NotFoundError("Assignee is not a member of this organization.")

    now = datetime.now(UTC)
    ack_due, resolve_due = compute_sla_deadlines(payload.severity, now)
    last_error: Exception | None = None
    for _attempt in range(5):
        incident = Incident(
            organization_id=org_id,
            service_id=payload.service_id,
            incident_key=_next_incident_key(db, org_id),
            title=payload.title.strip(),
            description=payload.description.strip(),
            severity=payload.severity,
            status=IncidentStatus.INVESTIGATING,
            source=payload.source,
            created_by_id=actor_id,
            assignee_id=payload.assignee_id,
            sla_ack_due_at=ack_due,
            sla_resolve_due_at=resolve_due,
            created_at=now,
            updated_at=now,
        )
        db.add(incident)
        try:
            db.flush()
            db.add(
                IncidentTimelineEvent(
                    incident_id=incident.id,
                    author_id=actor_id,
                    event_type=TimelineEventType.CREATED,
                    message=f"Incident opened with severity {payload.severity.value}.",
                )
            )
            db.commit()
            db.refresh(incident)
            return incident
        except IntegrityError as exc:
            db.rollback()
            last_error = exc
    raise ValidationAppError("Could not allocate a unique incident key.") from last_error


def list_incidents_paginated(
    db: Session,
    org_id: str,
    *,
    status_filter: IncidentStatus | None = None,
    severity_filter: IncidentSeverity | None = None,
    service_id: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Incident], int, int]:
    stmt = select(Incident).where(Incident.organization_id == org_id)
    count_stmt = select(func.count(Incident.id)).where(Incident.organization_id == org_id)

    if status_filter:
        stmt = stmt.where(Incident.status == status_filter)
        count_stmt = count_stmt.where(Incident.status == status_filter)
    if severity_filter:
        stmt = stmt.where(Incident.severity == severity_filter)
        count_stmt = count_stmt.where(Incident.severity == severity_filter)
    if service_id:
        stmt = stmt.where(Incident.service_id == service_id)
        count_stmt = count_stmt.where(Incident.service_id == service_id)
    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(
            Incident.title.ilike(pattern),
            Incident.description.ilike(pattern),
            Incident.incident_key.ilike(pattern),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = db.scalar(count_stmt) or 0
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size
    items = list(
        db.scalars(
            stmt.order_by(Incident.created_at.desc()).offset(offset).limit(page_size)
        ).all()
    )
    return items, total, total_pages


def update_incident(
    db: Session,
    org_id: str,
    incident_id: str,
    payload: IncidentUpdate,
    actor_id: str,
) -> Incident:
    incident = get_incident_or_404(db, org_id, incident_id)
    old_severity = incident.severity
    data = payload.model_dump(exclude_unset=True)
    if data.get("service_id"):
        svc = db.scalar(
            select(Service).where(Service.id == data["service_id"], Service.organization_id == org_id)
        )
        if not svc:
            raise NotFoundError("Referenced service not found in this organization.")
    for field, value in data.items():
        setattr(incident, field, value)

    if "severity" in data and data["severity"] != old_severity:
        ack_due, resolve_due = compute_sla_deadlines(incident.severity, incident.created_at)
        incident.sla_ack_due_at = ack_due
        incident.sla_resolve_due_at = resolve_due
        db.add(
            IncidentTimelineEvent(
                incident_id=incident.id,
                author_id=actor_id,
                event_type=TimelineEventType.SEVERITY_CHANGE,
                message=f"Severity updated from {old_severity.value} to {incident.severity.value}.",
            )
        )
    db.commit()
    db.refresh(incident)
    return incident


def transition_incident(
    db: Session,
    org_id: str,
    incident_id: str,
    target_status: IncidentStatus,
    actor_id: str,
    message: str | None = None,
) -> Incident:
    incident = get_incident_or_404(db, org_id, incident_id)
    validate_transition(incident.status, target_status)
    previous = incident.status
    incident.status = target_status
    now = datetime.now(UTC)
    if target_status == IncidentStatus.RESOLVED:
        incident.resolved_at = now
        if incident.acknowledged_at is None:
            incident.acknowledged_at = now
    elif target_status == IncidentStatus.REOPENED:
        incident.resolved_at = None

    note = message.strip() if message else f"Status changed from {previous.value} to {target_status.value}."
    db.add(
        IncidentTimelineEvent(
            incident_id=incident.id,
            author_id=actor_id,
            event_type=TimelineEventType.STATUS_CHANGE,
            message=note,
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


def acknowledge_incident(db: Session, org_id: str, incident_id: str, actor_id: str) -> Incident:
    incident = get_incident_or_404(db, org_id, incident_id)
    if incident.acknowledged_at is None:
        incident.acknowledged_at = datetime.now(UTC)
    if incident.assignee_id is None:
        incident.assignee_id = actor_id
    db.add(
        IncidentTimelineEvent(
            incident_id=incident.id,
            author_id=actor_id,
            event_type=TimelineEventType.ACKNOWLEDGED,
            message="Incident acknowledged.",
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


def assign_incident(
    db: Session,
    org_id: str,
    incident_id: str,
    assignee_id: str | None,
    actor_id: str,
    message: str | None = None,
) -> Incident:
    incident = get_incident_or_404(db, org_id, incident_id)
    incident.assignee_id = assignee_id
    target_name = "Unassigned"
    if assignee_id:
        member = db.scalar(
            select(Membership).where(
                Membership.user_id == assignee_id,
                Membership.organization_id == org_id,
            )
        )
        if not member:
            raise NotFoundError("Assignee is not a member of this organization.")
        user = db.get(User, assignee_id)
        target_name = user.full_name if user else "Unknown" 
    note = message.strip() if message else f"Assigned to {target_name}."
    db.add(
        IncidentTimelineEvent(
            incident_id=incident.id,
            author_id=actor_id,
            event_type=TimelineEventType.ASSIGNED,
            message=note,
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


def escalate_incident(db: Session, org_id: str, incident_id: str, actor_id: str) -> Incident:
    incident = get_incident_or_404(db, org_id, incident_id)
    if incident.status == IncidentStatus.RESOLVED:
        raise ValidationAppError("Cannot escalate a resolved incident. Reopen it first.")
    idx = SEVERITY_ORDER.index(incident.severity)
    if idx < len(SEVERITY_ORDER) - 1:
        old = incident.severity
        incident.severity = SEVERITY_ORDER[idx + 1]
        ack_due, resolve_due = compute_sla_deadlines(incident.severity, incident.created_at)
        incident.sla_ack_due_at = ack_due
        incident.sla_resolve_due_at = resolve_due
        msg = f"Escalated severity from {old.value} to {incident.severity.value}."
    else:
        msg = "Escalation ping sent (already at highest severity SEV-1)."
    db.add(
        IncidentTimelineEvent(
            incident_id=incident.id,
            author_id=actor_id,
            event_type=TimelineEventType.ESCALATED,
            message=msg,
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


def list_timeline(db: Session, org_id: str, incident_id: str) -> list[TimelineEventResponse]:
    incident = get_incident_or_404(db, org_id, incident_id)
    events = list(
        db.scalars(
            select(IncidentTimelineEvent)
            .where(IncidentTimelineEvent.incident_id == incident.id)
            .order_by(IncidentTimelineEvent.created_at.asc())
        ).all()
    )
    author_ids = {ev.author_id for ev in events if ev.author_id}
    author_map = (
        dict(db.execute(select(User.id, User.full_name).where(User.id.in_(author_ids))).all())
        if author_ids
        else {}
    )
    result: list[TimelineEventResponse] = []
    for ev in events:
        result.append(
            TimelineEventResponse(
                id=ev.id,
                incident_id=ev.incident_id,
                author_id=ev.author_id,
                author_name=author_map.get(ev.author_id, "System") if ev.author_id else "System",
                event_type=ev.event_type,
                message=ev.message,
                created_at=ev.created_at,
            )
        )
    return result


def add_comment(db: Session, org_id: str, incident_id: str, actor_id: str, message: str) -> TimelineEventResponse:
    incident = get_incident_or_404(db, org_id, incident_id)
    ev = IncidentTimelineEvent(
        incident_id=incident.id,
        author_id=actor_id,
        event_type=TimelineEventType.COMMENT,
        message=message.strip(),
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    author = db.get(User, actor_id)
    return TimelineEventResponse(
        id=ev.id,
        incident_id=ev.incident_id,
        author_id=actor_id,
        author_name=author.full_name if author else "User",
        event_type=ev.event_type,
        message=ev.message,
        created_at=ev.created_at,
    )


def export_incidents_csv(db: Session, org_id: str) -> str:
    incidents = list(
        db.scalars(
            select(Incident)
            .where(Incident.organization_id == org_id)
            .order_by(Incident.created_at.desc())
        ).all()
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "incident_key",
        "title",
        "severity",
        "status",
        "service_name",
        "assignee_name",
        "source",
        "created_at",
        "acknowledged_at",
        "resolved_at",
        "ack_breached",
        "resolve_breached",
    ])
    def _safe_csv(val: str) -> str:
        return f"'{val}" if val and val[0] in ("=", "+", "-", "@", "\t", "\r") else val

    for data in serialize_incidents_batch(db, incidents):
        writer.writerow([
            data.incident_key,
            _safe_csv(data.title),
            data.severity.value,
            data.status.value,
            _safe_csv(data.service_name or ""),
            _safe_csv(data.assignee_name or ""),
            data.source,
            data.created_at.isoformat(),
            data.acknowledged_at.isoformat() if data.acknowledged_at else "",
            data.resolved_at.isoformat() if data.resolved_at else "",
            str(data.ack_breached).lower(),
            str(data.resolve_breached).lower(),
        ])
    return output.getvalue()
