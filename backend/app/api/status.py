from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.identity import Organization
from app.models.incident import Incident, IncidentStatus, Service, ServiceHealth
from app.schemas.service import PublicIncidentSummary, PublicStatusResponse, ServiceResponse

router = APIRouter(prefix="/status", tags=["Public Status"])

HEALTH_RANK = {
    ServiceHealth.OPERATIONAL: 0,
    ServiceHealth.DEGRADED: 1,
    ServiceHealth.PARTIAL_OUTAGE: 2,
    ServiceHealth.MAJOR_OUTAGE: 3,
}


@router.get("/{org_slug}", response_model=PublicStatusResponse)
def get_public_status(org_slug: str, db: Session = Depends(get_db)) -> PublicStatusResponse:
    org = db.scalar(select(Organization).where(Organization.slug == org_slug))
    if not org:
        raise NotFoundError("Status page not found.")

    services = list(
        db.scalars(
            select(Service)
            .where(Service.organization_id == org.id)
            .order_by(Service.tier.asc(), Service.name.asc())
        ).all()
    )
    svc_map = {s.id: s.name for s in services}
    overall = ServiceHealth.OPERATIONAL
    for svc in services:
        if HEALTH_RANK[svc.health_status] > HEALTH_RANK[overall]:
            overall = svc.health_status

    active = list(
        db.scalars(
            select(Incident)
            .where(
                Incident.organization_id == org.id,
                Incident.status != IncidentStatus.RESOLVED,
            )
            .order_by(Incident.created_at.desc())
            .limit(10)
        ).all()
    )
    resolved = list(
        db.scalars(
            select(Incident)
            .where(
                Incident.organization_id == org.id,
                Incident.status == IncidentStatus.RESOLVED,
            )
            .order_by(Incident.resolved_at.desc())
            .limit(10)
        ).all()
    )

    def _to_summary(inc: Incident) -> PublicIncidentSummary:
        return PublicIncidentSummary(
            incident_key=inc.incident_key,
            title=inc.title,
            severity=inc.severity,
            status=inc.status,
            service_name=svc_map.get(inc.service_id) if inc.service_id else None,
            created_at=inc.created_at,
            resolved_at=inc.resolved_at,
        )

    return PublicStatusResponse(
        organization_name=org.name,
        organization_slug=org.slug,
        overall_status=overall,
        services=[ServiceResponse.model_validate(s) for s in services],
        active_incidents=[_to_summary(i) for i in active],
        recent_resolved_incidents=[_to_summary(i) for i in resolved],
    )
