import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.incident import Service
from app.schemas.service import ServiceCreate, ServiceUpdate
from app.services.auth_service import slugify


def list_services(db: Session, org_id: str) -> list[Service]:
    return list(
        db.scalars(
            select(Service)
            .where(Service.organization_id == org_id)
            .order_by(Service.tier.asc(), Service.name.asc())
        ).all()
    )


def get_service_or_404(db: Session, org_id: str, service_id: str) -> Service:
    service = db.scalar(
        select(Service).where(Service.id == service_id, Service.organization_id == org_id)
    )
    if not service:
        raise NotFoundError("Service not found.")
    return service


def create_service(db: Session, org_id: str, payload: ServiceCreate) -> Service:
    base_slug = slugify(payload.name)
    slug = base_slug
    exists = db.scalar(
        select(Service).where(Service.organization_id == org_id, Service.slug == slug)
    )
    if exists:
        slug = f"{base_slug}-{uuid.uuid4().hex[:5]}"

    service = Service(
        organization_id=org_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        tier=payload.tier,
        health_status=payload.health_status,
        owner_team=payload.owner_team,
        repository_url=payload.repository_url,
    )
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


def update_service(db: Session, org_id: str, service_id: str, payload: ServiceUpdate) -> Service:
    service = get_service_or_404(db, org_id, service_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    db.commit()
    db.refresh(service)
    return service


def delete_service(db: Session, org_id: str, service_id: str) -> None:
    service = get_service_or_404(db, org_id, service_id)
    db.delete(service)
    db.commit()
