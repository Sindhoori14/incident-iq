from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.models.identity import Membership, OrgRole, User
from app.schemas.auth import InviteMemberRequest, MemberResponse, UpdateMemberRoleRequest
from app.services import audit_service

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("/members", response_model=list[MemberResponse])
def list_members(
    membership: Membership = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> list[MemberResponse]:
    rows = db.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == membership.organization_id)
        .order_by(Membership.created_at.asc())
    ).all()
    return [
        MemberResponse(
            id=mem.id,
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            job_title=user.job_title,
            role=mem.role,
            created_at=mem.created_at,
        )
        for mem, user in rows
    ]


@router.post("/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def invite_member(
    payload: InviteMemberRequest,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> MemberResponse:
    email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        user = User(
            email=email,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(payload.temporary_password),
            is_active=True,
        )
        db.add(user)
        db.flush()

    existing = db.scalar(
        select(Membership).where(
            Membership.user_id == user.id,
            Membership.organization_id == membership.organization_id,
        )
    )
    if existing:
        raise ConflictError("User is already a member of this organization.")

    new_mem = Membership(
        user_id=user.id,
        organization_id=membership.organization_id,
        role=payload.role,
    )
    db.add(new_mem)
    db.commit()
    db.refresh(new_mem)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="member.invited",
        resource_type="membership",
        resource_id=new_mem.id,
        details={"email": user.email, "role": new_mem.role.value},
    )
    return MemberResponse(
        id=new_mem.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        job_title=user.job_title,
        role=new_mem.role,
        created_at=new_mem.created_at,
    )


@router.patch("/members/{member_id}", response_model=MemberResponse)
def update_member_role(
    member_id: str,
    payload: UpdateMemberRoleRequest,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> MemberResponse:
    target = db.scalar(
        select(Membership).where(
            Membership.id == member_id,
            Membership.organization_id == membership.organization_id,
        )
    )
    if not target:
        raise NotFoundError("Member not found in this organization.")
    if (target.role == OrgRole.OWNER or payload.role == OrgRole.OWNER) and membership.role != OrgRole.OWNER:
        raise ForbiddenError("Only owners can grant or modify the owner role.")
    old_role = target.role.value
    target.role = payload.role
    db.commit()
    db.refresh(target)
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="member.role_updated",
        resource_type="membership",
        resource_id=target.id,
        details={"from": old_role, "to": target.role.value},
    )
    user = db.get(User, target.user_id)
    assert user is not None
    return MemberResponse(
        id=target.id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        job_title=user.job_title,
        role=target.role,
        created_at=target.created_at,
    )


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    member_id: str,
    membership: Membership = Depends(require_roles(OrgRole.OWNER, OrgRole.ADMIN)),
    db: Session = Depends(get_db),
) -> None:
    target = db.scalar(
        select(Membership).where(
            Membership.id == member_id,
            Membership.organization_id == membership.organization_id,
        )
    )
    if not target:
        raise NotFoundError("Member not found in this organization.")
    if target.id == membership.id:
        raise ForbiddenError("You cannot remove yourself from the organization.")
    if target.role == OrgRole.OWNER and membership.role != OrgRole.OWNER:
        raise ForbiddenError("Only owners can remove another owner.")
    target_id = target.id
    db.delete(target)
    db.commit()
    audit_service.record_audit_event(
        db,
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action="member.removed",
        resource_type="membership",
        resource_id=target_id,
    )
