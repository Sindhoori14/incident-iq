from collections.abc import Callable

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.models.identity import Membership, OrgRole, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Authentication credentials were not provided.")
    payload = decode_token(credentials.credentials, expected_type="access")
    user = db.get(User, payload["sub"])
    if not user or not user.is_active:
        raise UnauthorizedError("Authenticated user no longer exists or is inactive.")
    return user


def get_current_membership(
    x_organization_id: str | None = Header(default=None, alias="X-Organization-ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Membership:
    if x_organization_id:
        membership = db.scalar(
            select(Membership).where(
                Membership.user_id == current_user.id,
                Membership.organization_id == x_organization_id,
            )
        )
        if not membership:
            raise ForbiddenError("You do not have access to the requested organization.")
        return membership

    membership = db.scalar(
        select(Membership)
        .where(Membership.user_id == current_user.id)
        .order_by(Membership.created_at.asc())
    )
    if not membership:
        raise ForbiddenError("User does not belong to any organization.")
    return membership


def require_roles(*allowed_roles: OrgRole) -> Callable[..., Membership]:
    def _checker(membership: Membership = Depends(get_current_membership)) -> Membership:
        if membership.role not in allowed_roles:
            allowed = ", ".join(role.value for role in allowed_roles)
            raise ForbiddenError(f"Insufficient permissions. Required role: {allowed}.")
        return membership

    return _checker
