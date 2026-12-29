from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.incident import Incident, IncidentSeverity, IncidentStatus, Service
from app.services.sla_engine import evaluate_sla_breaches


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def compute_overview_metrics(db: Session, org_id: str) -> dict[str, Any]:
    incidents = list(db.scalars(select(Incident).where(Incident.organization_id == org_id)).all())
    services_count = len(list(db.scalars(select(Service.id).where(Service.organization_id == org_id)).all()))

    total = len(incidents)
    active = sum(1 for i in incidents if i.status != IncidentStatus.RESOLVED)
    resolved = sum(1 for i in incidents if i.status == IncidentStatus.RESOLVED)

    ack_durations: list[float] = []
    resolve_durations: list[float] = []
    compliant = 0
    severity_counts: dict[str, int] = {s.value: 0 for s in IncidentSeverity}
    status_counts: dict[str, int] = {s.value: 0 for s in IncidentStatus}

    for inc in incidents:
        severity_counts[inc.severity.value] += 1
        status_counts[inc.status.value] += 1
        created = _utc(inc.created_at)
        if inc.acknowledged_at:
            diff_min = max(0.0, (_utc(inc.acknowledged_at) - created).total_seconds() / 60.0)
            ack_durations.append(diff_min)
        if inc.resolved_at:
            diff_min = max(0.0, (_utc(inc.resolved_at) - created).total_seconds() / 60.0)
            resolve_durations.append(diff_min)
        breaches = evaluate_sla_breaches(
            inc.sla_ack_due_at,
            inc.sla_resolve_due_at,
            inc.acknowledged_at,
            inc.resolved_at,
        )
        if not breaches["ack_breached"] and not breaches["resolve_breached"]:
            compliant += 1

    mtta = round(sum(ack_durations) / len(ack_durations), 1) if ack_durations else 0.0
    mttr = round(sum(resolve_durations) / len(resolve_durations), 1) if resolve_durations else 0.0
    sla_rate = round((compliant / total) * 100.0, 1) if total > 0 else 100.0

    return {
        "total_incidents": total,
        "active_incidents": active,
        "resolved_incidents": resolved,
        "services_count": services_count,
        "mtta_minutes": mtta,
        "mttr_minutes": mttr,
        "sla_compliance_rate": sla_rate,
        "by_severity": severity_counts,
        "by_status": status_counts,
    }


def compute_daily_trends(db: Session, org_id: str, days: int = 14) -> list[dict[str, Any]]:
    now = datetime.now(UTC)
    start = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    incidents = list(
        db.scalars(
            select(Incident).where(
                Incident.organization_id == org_id,
                or_(Incident.created_at >= start, Incident.resolved_at >= start),
            )
        ).all()
    )
    opened_map: dict[str, int] = defaultdict(int)
    resolved_map: dict[str, int] = defaultdict(int)
    for inc in incidents:
        if _utc(inc.created_at) >= start:
            opened_map[_utc(inc.created_at).strftime("%Y-%m-%d")] += 1
        if inc.resolved_at and _utc(inc.resolved_at) >= start:
            resolved_map[_utc(inc.resolved_at).strftime("%Y-%m-%d")] += 1

    series: list[dict[str, Any]] = []
    for offset in range(days):
        day = (start + timedelta(days=offset)).strftime("%Y-%m-%d")
        series.append({
            "date": day,
            "opened": opened_map.get(day, 0),
            "resolved": resolved_map.get(day, 0),
        })
    return series
