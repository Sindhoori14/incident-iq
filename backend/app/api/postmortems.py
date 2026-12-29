from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError
from app.models.identity import Membership, OrgRole
from app.models.incident import Incident
from app.models.operations import ActionItem, Postmortem
from app.schemas.postmortem import (
    ActionItemCreate,
    ActionItemResponse,
    ActionItemUpdate,
    PostmortemCreate,
    PostmortemResponse,
    PostmortemUpdate,
)

router = APIRouter(prefix="/postmortems", tags=["Postmortems"])


def _serialize(db: Session, pm: Postmortem) -> PostmortemResponse:
    inc = db.get(Incident, pm.incident_id)
    items = list(
        db.scalars(
            select(ActionItem)
            .where(ActionItem.postmortem_id == pm.id)
            .order_by(ActionItem.created_at.asc())
        ).all()
    )
    return PostmortemResponse(
        id=pm.id,
        organization_id=pm.organization_id,
        incident_id=pm.incident_id,
        incident_key=inc.incident_key if inc else None,
        author_id=pm.author_id,
        title=pm.title,
        summary=pm.summary,
        root_cause=pm.root_cause,
        impact=pm.impact,
        lessons_learned=pm.lessons_learned,
        published=pm.published,
        action_items=[ActionItemResponse.model_validate(i) for i in items],
        created_at=pm.created_at,
        updated_at=pm.updated_at,
    )


def _get_or_404(db: Session, org_id: str, postmortem_id: str) -> Postmortem:
    pm = db.scalar(
        select(Postmortem).where(
            Postmortem.id == postmortem_id,
            Postmortem.organization_id == org_id,
        )
    )
    if not pm:
        raise NotFoundError("Postmortem not found.")
    return pm


@router.get("", response_model=list[PostmortemResponse])
def list_postmortems(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[PostmortemResponse]:
    rows = list(
        db.scalars(
            select(Postmortem)
            .where(Postmortem.organization_id == membership.organization_id)
            .order_by(Postmortem.created_at.desc())
        ).all()
    )
    return [_serialize(db, pm) for pm in rows]


@router.post("", response_model=PostmortemResponse, status_code=status.HTTP_201_CREATED)
def create_postmortem(
    payload: PostmortemCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> PostmortemResponse:
    inc = db.scalar(
        select(Incident).where(
            Incident.id == payload.incident_id,
            Incident.organization_id == membership.organization_id,
        )
    )
    if not inc:
        raise NotFoundError("Incident not found in this organization.")
    if db.scalar(select(Postmortem).where(Postmortem.incident_id == inc.id)):
        raise ConflictError("A postmortem already exists for this incident.")

    pm = Postmortem(
        organization_id=membership.organization_id,
        incident_id=inc.id,
        author_id=membership.user_id,
        title=payload.title.strip(),
        summary=payload.summary,
        root_cause=payload.root_cause,
        impact=payload.impact,
        lessons_learned=payload.lessons_learned,
        published=payload.published,
    )
    db.add(pm)
    db.commit()
    db.refresh(pm)
    return _serialize(db, pm)


@router.patch("/{postmortem_id}", response_model=PostmortemResponse)
def update_postmortem(
    postmortem_id: str,
    payload: PostmortemUpdate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> PostmortemResponse:
    pm = _get_or_404(db, membership.organization_id, postmortem_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(pm, field, value)
    db.commit()
    db.refresh(pm)
    return _serialize(db, pm)


@router.delete("/{postmortem_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_postmortem(
    postmortem_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    pm = _get_or_404(db, membership.organization_id, postmortem_id)
    db.delete(pm)
    db.commit()


@router.post(
    "/{postmortem_id}/action-items",
    response_model=ActionItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_action_item(
    postmortem_id: str,
    payload: ActionItemCreate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> ActionItemResponse:
    pm = _get_or_404(db, membership.organization_id, postmortem_id)
    if payload.owner_id:
        owner_mem = db.scalar(
            select(Membership).where(
                Membership.user_id == payload.owner_id,
                Membership.organization_id == membership.organization_id,
            )
        )
        if not owner_mem:
            raise NotFoundError("Action item owner is not a member of this organization.")
    item = ActionItem(
        postmortem_id=pm.id,
        title=payload.title.strip(),
        owner_id=payload.owner_id,
        due_date=payload.due_date,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return ActionItemResponse.model_validate(item)


@router.patch("/{postmortem_id}/action-items/{item_id}", response_model=ActionItemResponse)
def update_action_item(
    postmortem_id: str,
    item_id: str,
    payload: ActionItemUpdate,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN, OrgRole.RESPONDER)),
    db: Session = Depends(get_db),
) -> ActionItemResponse:
    pm = _get_or_404(db, membership.organization_id, postmortem_id)
    item = db.scalar(
        select(ActionItem).where(ActionItem.id == item_id, ActionItem.postmortem_id == pm.id)
    )
    if not item:
        raise NotFoundError("Action item not found.")
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("owner_id"):
        owner_mem = db.scalar(
            select(Membership).where(
                Membership.user_id == updates["owner_id"],
                Membership.organization_id == membership.organization_id,
            )
        )
        if not owner_mem:
            raise NotFoundError("Action item owner is not a member of this organization.")
    for field, value in updates.items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return ActionItemResponse.model_validate(item)
