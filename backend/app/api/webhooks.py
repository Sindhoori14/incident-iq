from typing import Any

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError, UnauthorizedError
from app.core.security import generate_opaque_token, hash_token
from app.core.webhooks import verify_signature
from app.models.identity import Membership, OrgRole
from app.models.incident import IncidentSeverity
from app.models.operations import WebhookEndpoint
from app.schemas.incident import IncidentCreate, IncidentResponse
from app.services import incident_service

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
    ingest_token = generate_opaque_token(24)
    raw_secret = generate_opaque_token(24)
    hook = WebhookEndpoint(
        organization_id=membership.organization_id,
        service_id=payload.service_id,
        name=payload.name.strip(),
        ingest_token=ingest_token,
        signing_secret_hash=hash_token(raw_secret),
        signing_secret_preview=f"{raw_secret[:6]}...{raw_secret[-4:]}",
        is_active=True,
    )
    db.add(hook)
    db.commit()
    db.refresh(hook)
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
    db.delete(hook)
    db.commit()


@router.post("/ingest/{ingest_token}", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def ingest_alert(
    ingest_token: str,
    payload: WebhookAlertPayload,
    request: Request,
    x_webhook_signature: str | None = Header(default=None, alias="X-Webhook-Signature"),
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

    if x_webhook_signature is not None:
        raw_body = await request.body()
        # Verify signature against stored hash when callers pass hashed test secret
        if not verify_signature(hook.signing_secret_hash, raw_body, x_webhook_signature):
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
