from typing import Any

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.core.security import generate_opaque_token
from app.core.webhooks import decrypt_secret, encrypt_secret, is_timestamp_fresh, verify_signature
from app.models.identity import Membership, OrgRole
from app.models.incident import IncidentSeverity, Service
from app.models.operations import WebhookEndpoint
from app.schemas.incident import IncidentCreate, IncidentResponse
from app.services import audit_service, incident_service

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


class WebhookCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    service_id: str | None = None


class WebhookAlertPayload(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(default="", max_length=5000)
    severity: IncidentSeverity = IncidentSeverity.SEV2
    source: str = Field(default="webhook", max_length=40)


@router.get("")
def list_webhooks(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    hooks = list(
        db.scalars(
            select(WebhookEndpoint)
            .where(WebhookEndpoint.organization_id == membership.organization_id)
            .order_by(WebhookEndpoint.created_at.desc())
        ).all()
    )
    return [
        {
            "id": h.id,
            "name": h.name,
            "service_id": h.service_id,
            "ingest_token": h.ingest_token,
            "signing_secret_preview": h.signing_secret_preview,
            "is_active": h.is_active,
            "created_at": h.created_at.isoformat(),
        }
        for h in hooks
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_webhook(
    payload: WebhookCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.service_id:
        svc = db.scalar(
            select(Service).where(
                Service.id == payload.service_id,
                Service.organization_id == membership.organization_id,
            )
        )
        if not svc:
            raise NotFoundError("Referenced service not found in this organization.")

    ingest_token = generate_opaque_token(24)
    raw_secret = generate_opaque_token(24)
    hook = WebhookEndpoint(
        organization_id=membership.organization_id,
        service_id=payload.service_id,
        name=payload.name.strip(),
        ingest_token=ingest_token,
        signing_secret_hash=encrypt_secret(raw_secret),
        signing_secret_preview=f"{raw_secret[:6]}...{raw_secret[-4:]}",
        is_active=True,
    )
    db.add(hook)
    db.commit()
    db.refresh(hook)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="webhook.created",
        resource_type="webhook",
        resource_id=hook.id,
        details={"name": hook.name},
    )
    return {
        "id": hook.id,
        "name": hook.name,
        "service_id": hook.service_id,
        "ingest_token": hook.ingest_token,
        "signing_secret": raw_secret,
        "signing_secret_preview": hook.signing_secret_preview,
        "is_active": hook.is_active,
        "ingest_path": f"/api/v1/webhooks/ingest/{hook.ingest_token}",
        "created_at": hook.created_at.isoformat(),
    }


@router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(
    webhook_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    hook = db.scalar(
        select(WebhookEndpoint).where(
            WebhookEndpoint.id == webhook_id,
            WebhookEndpoint.organization_id == membership.organization_id,
        )
    )
    if not hook:
        raise NotFoundError("Webhook endpoint not found.")
    hook_id = hook.id
    db.delete(hook)
    db.commit()
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="webhook.deleted",
        resource_type="webhook",
        resource_id=hook_id,
    )


@router.post("/ingest/{ingest_token}", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def ingest_alert(
    ingest_token: str,
    payload: WebhookAlertPayload,
    request: Request,
    x_webhook_signature: str | None = Header(default=None, alias="X-Webhook-Signature"),
    x_webhook_timestamp: str | None = Header(default=None, alias="X-Webhook-Timestamp"),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    hook = db.scalar(
        select(WebhookEndpoint).where(
            WebhookEndpoint.ingest_token == ingest_token,
            WebhookEndpoint.is_active.is_(True),
        )
    )
    if not hook:
        raise NotFoundError("Webhook endpoint not found or disabled.")

    if not x_webhook_signature or not x_webhook_timestamp:
        raise UnauthorizedError("Missing required webhook signature or timestamp headers.")

    if not is_timestamp_fresh(x_webhook_timestamp):
        raise UnauthorizedError("Webhook timestamp is expired or outside allowed skew window.")

    raw_secret = decrypt_secret(hook.signing_secret_hash)
    if not raw_secret:
        raise UnauthorizedError("Webhook signing secret could not be verified.")

    raw_body = await request.body()
    if not verify_signature(raw_secret, raw_body, x_webhook_signature, timestamp=x_webhook_timestamp):
        raise UnauthorizedError("Invalid webhook HMAC signature.")

    inc = incident_service.create_incident(
        db,
        hook.organization_id,
        IncidentCreate(
            title=payload.title,
            description=payload.description,
            severity=payload.severity,
            service_id=hook.service_id,
            source=payload.source,
        ),
        actor_id=None,
    )
    return incident_service.serialize_incident(db, inc)
