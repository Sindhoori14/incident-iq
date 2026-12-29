import re
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.identity import Membership, Organization, OrgRole, RefreshToken, User
from app.schemas.auth import (
    LoginRequest,
    OrganizationSummary,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "workspace"


def build_user_response(db: Session, user: User) -> UserResponse:
    rows = db.execute(
        select(Organization, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user.id)
    ).all()
    orgs = [
        OrganizationSummary(id=org.id, name=org.name, slug=org.slug, role=role)
        for org, role in rows
    ]
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        job_title=user.job_title,
        is_active=user.is_active,
        created_at=user.created_at,
        organizations=orgs,
    )


def _issue_token_pair(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    access_token, _ajti, _aexp = create_access_token(
        subject=user.id, extra_claims={"email": user.email}
    )
    refresh_token, rjti, rexp = create_refresh_token(subject=user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            jti=rjti,
            expires_at=rexp,
            revoked=False,
        )
    )
    db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=build_user_response(db, user),
    )


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    normalized_email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise ConflictError("An account with this email already exists.")

    base_slug = slugify(payload.organization_name)
    slug = base_slug
    if db.scalar(select(Organization).where(Organization.slug == slug)):
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        job_title=payload.job_title.strip() if payload.job_title else None,
        is_active=True,
    )
    org = Organization(name=payload.organization_name.strip(), slug=slug)
    db.add_all([user, org])
    db.flush()

    membership = Membership(user_id=user.id, organization_id=org.id, role=OrgRole.OWNER)
    db.add(membership)
    db.commit()
    db.refresh(user)
    return _issue_token_pair(db, user)


def authenticate_user(db: Session, payload: LoginRequest) -> TokenResponse:
    normalized_email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("Account is disabled.")
    return _issue_token_pair(db, user)


def refresh_tokens(db: Session, raw_refresh_token: str) -> TokenResponse:
    claims = decode_token(raw_refresh_token, expected_type="refresh")
    token_digest = hash_token(raw_refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    now = datetime.now(UTC)

    if not stored or stored.revoked:
        raise UnauthorizedError("Refresh token has been revoked or is invalid.")
    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at < now:
        raise UnauthorizedError("Refresh token has expired.")

    user = db.get(User, claims["sub"])
    if not user or not user.is_active:
        raise UnauthorizedError("User account is no longer active.")

    # Rotate refresh token
    stored.revoked = True
    db.flush()
    return _issue_token_pair(db, user)


def revoke_refresh_token(db: Session, raw_refresh_token: str) -> None:
    token_digest = hash_token(raw_refresh_token)
    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    if stored and not stored.revoked:
        stored.revoked = True
        db.commit()
