from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.models.identity import Membership, OrgRole
from app.schemas.service import ServiceCreate, ServiceResponse, ServiceUpdate
from app.services import audit_service, service_catalog

router = APIRouter(prefix="/services", tags=["Services"])


@router.get("", response_model=list[ServiceResponse])
def list_services(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[ServiceResponse]:
    return [
        ServiceResponse.model_validate(svc)
        for svc in service_catalog.list_services(db, membership.organization_id)
    ]


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> ServiceResponse:
    svc = service_catalog.create_service(db, membership.organization_id, payload)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="service.created",
        resource_type="service",
        resource_id=svc.id,
        details={"name": svc.name, "tier": svc.tier},
    )
    return ServiceResponse.model_validate(svc)


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(
    service_id: str,
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> ServiceResponse:
    svc = service_catalog.get_service_or_404(db, membership.organization_id, service_id)
    return ServiceResponse.model_validate(svc)


@router.patch("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: str,
    payload: ServiceUpdate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> ServiceResponse:
    svc = service_catalog.update_service(db, membership.organization_id, service_id, payload)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="service.updated",
        resource_type="service",
        resource_id=svc.id,
        details=payload.model_dump(exclude_unset=True, mode="json"),
    )
    return ServiceResponse.model_validate(svc)


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    service_catalog.delete_service(db, membership.organization_id, service_id)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="service.deleted",
        resource_type="service",
        resource_id=service_id,
    )
