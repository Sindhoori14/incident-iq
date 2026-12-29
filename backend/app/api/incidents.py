from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.models.identity import Membership, OrgRole
from app.models.incident import IncidentSeverity, IncidentStatus
from app.schemas.incident import (
    IncidentAssignRequest,
    IncidentCreate,
    IncidentResponse,
    IncidentTransitionRequest,
    IncidentUpdate,
    PaginatedIncidentsResponse,
    TimelineCommentCreate,
    TimelineEventResponse,
)
from app.services import audit_service, incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("/export/csv")
def export_csv(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> Response:
    csv_text = incident_service.export_incidents_csv(db, membership.organization_id)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="incidentiq-incidents.csv"'},
    )


@router.get("", response_model=PaginatedIncidentsResponse)
def list_incidents(
    status_filter: IncidentStatus | None = Query(default=None, alias="status"),
    severity_filter: IncidentSeverity | None = Query(default=None, alias="severity"),
    service_id: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> PaginatedIncidentsResponse:
    items, total, total_pages = incident_service.list_incidents_paginated(
        db,
        membership.organization_id,
        status_filter=status_filter,
        severity_filter=severity_filter,
        service_id=service_id,
        search=search,
        page=page,
        page_size=page_size,
    )
    return PaginatedIncidentsResponse(
        items=[incident_service.serialize_incident(db, inc) for inc in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.create_incident(db, membership.organization_id, payload, membership.user_id)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="incident.created",
        resource_type="incident",
        resource_id=inc.id,
        details={"key": inc.incident_key, "severity": inc.severity.value},
    )
    return incident_service.serialize_incident(db, inc)


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: str,
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.get_incident_or_404(db, membership.organization_id, incident_id)
    return incident_service.serialize_incident(db, inc)


@router.patch("/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: str,
    payload: IncidentUpdate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.update_incident(
        db, membership.organization_id, incident_id, payload, membership.user_id
    )
    return incident_service.serialize_incident(db, inc)


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(
    incident_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    inc = incident_service.get_incident_or_404(db, membership.organization_id, incident_id)
    inc_key = inc.incident_key
    db.delete(inc)
    db.commit()
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="incident.deleted",
        resource_type="incident",
        resource_id=incident_id,
        details={"key": inc_key},
    )


@router.post("/{incident_id}/transition", response_model=IncidentResponse)
def transition_incident(
    incident_id: str,
    payload: IncidentTransitionRequest,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.transition_incident(
        db,
        membership.organization_id,
        incident_id,
        payload.status,
        membership.user_id,
        payload.message,
    )
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="incident.transitioned",
        resource_type="incident",
        resource_id=inc.id,
        details={"key": inc.incident_key, "status": payload.status.value},
    )
    return incident_service.serialize_incident(db, inc)


@router.post("/{incident_id}/acknowledge", response_model=IncidentResponse)
def acknowledge_incident(
    incident_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.acknowledge_incident(
        db, membership.organization_id, incident_id, membership.user_id
    )
    return incident_service.serialize_incident(db, inc)


@router.post("/{incident_id}/assign", response_model=IncidentResponse)
def assign_incident(
    incident_id: str,
    payload: IncidentAssignRequest,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.assign_incident(
        db,
        membership.organization_id,
        incident_id,
        payload.assignee_id,
        membership.user_id,
        payload.message,
    )
    return incident_service.serialize_incident(db, inc)


@router.post("/{incident_id}/escalate", response_model=IncidentResponse)
def escalate_incident(
    incident_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    inc = incident_service.escalate_incident(
        db, membership.organization_id, incident_id, membership.user_id
    )
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="incident.escalated",
        resource_type="incident",
        resource_id=inc.id,
        details={"key": inc.incident_key, "severity": inc.severity.value},
    )
    return incident_service.serialize_incident(db, inc)


@router.get("/{incident_id}/timeline", response_model=list[TimelineEventResponse])
def get_timeline(
    incident_id: str,
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[TimelineEventResponse]:
    return incident_service.list_timeline(db, membership.organization_id, incident_id)


@router.post(
    "/{incident_id}/timeline",
    response_model=TimelineEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_comment(
    incident_id: str,
    payload: TimelineCommentCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> TimelineEventResponse:
    return incident_service.add_comment(
        db, membership.organization_id, incident_id, membership.user_id, payload.message
    )
