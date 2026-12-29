from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.identity import Membership, OrgRole, User
from app.models.operations import AuditLog

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("")
def list_audit_logs(
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(AuditLog).where(AuditLog.organization_id == membership.organization_id)
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
    logs = list(db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit)).all())
    actor_ids = {entry.actor_id for entry in logs if entry.actor_id}
    actor_map = (
        dict(db.execute(select(User.id, User.full_name).where(User.id.in_(actor_ids))).all())
        if actor_ids
        else {}
    )
    result: list[dict[str, Any]] = []
    for entry in logs:
        result.append({
            "id": entry.id,
            "action": entry.action,
            "resource_type": entry.resource_type,
            "resource_id": entry.resource_id,
            "actor_name": actor_map.get(entry.actor_id, "System") if entry.actor_id else "System",
            "details_json": entry.details_json,
            "created_at": entry.created_at.isoformat(),
        })
    return result
