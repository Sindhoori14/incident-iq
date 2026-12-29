from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.identity import Membership, Organization, OrgRole, User
from app.models.incident import (
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentTimelineEvent,
    Service,
    ServiceHealth,
    TimelineEventType,
)
from app.models.operations import ActionItem, OnCallRotation, OnCallSchedule, Postmortem
from app.services.sla_engine import compute_sla_deadlines


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = db.scalar(select(Organization).where(Organization.slug == "acme-cloud"))
        if org:
            print("Seed data already present (org: acme-cloud).")
            return

        org = Organization(
            name="Acme Cloud Engineering",
            slug="acme-cloud",
            description="Platform reliability and incident response workspace",
        )
        db.add(org)
        db.flush()

        owner = User(
            email="demo@incidentiq.dev",
            full_name="Priya Sharma",
            password_hash=hash_password("IncidentIQ2026!"),
            job_title="Staff SRE",
        )
        responder = User(
            email="alex@incidentiq.dev",
            full_name="Alex Chen",
            password_hash=hash_password("Responder2026!"),
            job_title="Senior Backend Engineer",
        )
        viewer = User(
            email="maya@incidentiq.dev",
            full_name="Maya Patel",
            password_hash=hash_password("Viewer2026!"),
            job_title="Engineering Manager",
        )
        db.add_all([owner, responder, viewer])
        db.flush()

        db.add_all([
            Membership(user_id=owner.id, organization_id=org.id, role=OrgRole.OWNER),
            Membership(user_id=responder.id, organization_id=org.id, role=OrgRole.RESPONDER),
            Membership(user_id=viewer.id, organization_id=org.id, role=OrgRole.VIEWER),
        ])

        api_gw = Service(
            organization_id=org.id,
            name="API Gateway",
            slug="api-gateway",
            description="Edge routing, TLS termination, and rate limiting",
            tier=1,
            health_status=ServiceHealth.OPERATIONAL,
            owner_team="Platform Core",
        )
        payments = Service(
            organization_id=org.id,
            name="Payments Service",
            slug="payments-service",
            description="Billing, invoices, and payment processor webhooks",
            tier=1,
            health_status=ServiceHealth.DEGRADED,
            owner_team="FinTech",
        )
        auth_svc = Service(
            organization_id=org.id,
            name="Auth & Identity",
            slug="auth-identity",
            description="OAuth2/JWT issuer and RBAC policy service",
            tier=1,
            health_status=ServiceHealth.OPERATIONAL,
            owner_team="Security",
        )
        db.add_all([api_gw, payments, auth_svc])
        db.flush()

        now = datetime.now(UTC)
        samples = [
            ("INC-1001", "Elevated p99 latency on checkout API", IncidentSeverity.SEV1, IncidentStatus.INVESTIGATING, payments, 2),
            ("INC-1002", "Intermittent Redis timeouts in EU-West", IncidentSeverity.SEV2, IncidentStatus.MONITORING, api_gw, 18),
            ("INC-1003", "Token refresh spike after deploy v2.14", IncidentSeverity.SEV3, IncidentStatus.RESOLVED, auth_svc, 72),
            ("INC-1004", "Webhook delivery retry backlog", IncidentSeverity.SEV2, IncidentStatus.RESOLVED, payments, 120),
        ]
        created_incidents: list[Incident] = []
        for key, title, sev, status, svc, hours_ago in samples:
            created = now - timedelta(hours=hours_ago)
            ack_due, res_due = compute_sla_deadlines(sev, created)
            resolved = created + timedelta(minutes=95) if status == IncidentStatus.RESOLVED else None
            acked = created + timedelta(minutes=8) if status != IncidentStatus.INVESTIGATING else None
            inc = Incident(
                organization_id=org.id,
                service_id=svc.id,
                incident_key=key,
                title=title,
                description=f"Automated telemetry detected anomaly affecting {svc.name}.",
                severity=sev,
                status=status,
                created_by_id=owner.id,
                assignee_id=responder.id,
                sla_ack_due_at=ack_due,
                sla_resolve_due_at=res_due,
                acknowledged_at=acked,
                resolved_at=resolved,
                created_at=created,
                updated_at=created,
            )
            db.add(inc)
            db.flush()
            db.add(IncidentTimelineEvent(
                incident_id=inc.id,
                author_id=owner.id,
                event_type=TimelineEventType.CREATED,
                message=f"Incident opened with severity {sev.value}.",
                created_at=created,
            ))
            created_incidents.append(inc)

        sched = OnCallSchedule(
            organization_id=org.id,
            name="Primary Infrastructure On-Call",
            description="24/7 weekly rotation for tier-1 production services",
            timezone="UTC",
            rotation_hours=168,
        )
        db.add(sched)
        db.flush()
        db.add_all([
            OnCallRotation(schedule_id=sched.id, user_id=owner.id, position=0),
            OnCallRotation(schedule_id=sched.id, user_id=responder.id, position=1),
        ])

        pm = Postmortem(
            organization_id=org.id,
            incident_id=created_incidents[2].id,
            author_id=owner.id,
            title="Postmortem: Token Refresh Spike (v2.14)",
            summary="A cache TTL misconfiguration forced clients to refresh tokens simultaneously.",
            root_cause="TTL value was deployed in seconds instead of minutes.",
            impact="3% of mobile requests received transient 401 responses for 14 minutes.",
            lessons_learned="Add config schema validation asserting TTL ranges before rollout.",
            published=True,
        )
        db.add(pm)
        db.flush()
        db.add_all([
            ActionItem(postmortem_id=pm.id, title="Add Pydantic range validator on JWT TTL", owner_id=owner.id, completed=True),
            ActionItem(postmortem_id=pm.id, title="Add synthetic canary alert for 401 surge", owner_id=responder.id, completed=False),
        ])
        db.commit()
        print("Seeded IncidentIQ demo workspace successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
