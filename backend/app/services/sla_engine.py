from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.models.incident import IncidentSeverity


@dataclass(frozen=True)
class SLATarget:
    ack_minutes: int
    resolve_minutes: int


SLA_TARGETS: dict[IncidentSeverity, SLATarget] = {
    IncidentSeverity.SEV1: SLATarget(ack_minutes=15, resolve_minutes=240),
    IncidentSeverity.SEV2: SLATarget(ack_minutes=30, resolve_minutes=480),
    IncidentSeverity.SEV3: SLATarget(ack_minutes=120, resolve_minutes=1440),
    IncidentSeverity.SEV4: SLATarget(ack_minutes=480, resolve_minutes=4320),
}


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def compute_sla_deadlines(
    severity: IncidentSeverity,
    created_at: datetime,
) -> tuple[datetime, datetime]:
    base = _as_utc(created_at) or datetime.now(UTC)
    target = SLA_TARGETS[severity]
    return (
        base + timedelta(minutes=target.ack_minutes),
        base + timedelta(minutes=target.resolve_minutes),
    )


def evaluate_sla_breaches(
    sla_ack_due_at: datetime | None,
    sla_resolve_due_at: datetime | None,
    acknowledged_at: datetime | None,
    resolved_at: datetime | None,
    now: datetime | None = None,
) -> dict[str, bool]:
    ref_now = _as_utc(now) or datetime.now(UTC)
    ack_due = _as_utc(sla_ack_due_at)
    res_due = _as_utc(sla_resolve_due_at)
    ack_at = _as_utc(acknowledged_at)
    res_at = _as_utc(resolved_at)

    ack_breached = False
    if ack_due is not None:
        check_ack = ack_at or res_at or ref_now
        ack_breached = check_ack > ack_due

    resolve_breached = False
    if res_due is not None:
        check_res = res_at or ref_now
        resolve_breached = check_res > res_due

    return {
        "ack_breached": ack_breached,
        "resolve_breached": resolve_breached,
    }
