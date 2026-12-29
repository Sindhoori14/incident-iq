from datetime import UTC, datetime, timedelta

from app.models.incident import IncidentSeverity
from app.services.sla_engine import compute_sla_deadlines, evaluate_sla_breaches


def test_compute_sla_deadlines_sev1() -> None:
    start = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    ack_due, res_due = compute_sla_deadlines(IncidentSeverity.SEV1, start)
    assert ack_due == start + timedelta(minutes=15)
    assert res_due == start + timedelta(minutes=240)


def test_sla_compliant_when_acked_and_resolved_early() -> None:
    start = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    ack_due, res_due = compute_sla_deadlines(IncidentSeverity.SEV2, start)
    result = evaluate_sla_breaches(
        ack_due,
        res_due,
        acknowledged_at=start + timedelta(minutes=10),
        resolved_at=start + timedelta(minutes=120),
    )
    assert result == {"ack_breached": False, "resolve_breached": False}


def test_sla_breached_when_late() -> None:
    start = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    ack_due, res_due = compute_sla_deadlines(IncidentSeverity.SEV1, start)
    result = evaluate_sla_breaches(
        ack_due,
        res_due,
        acknowledged_at=start + timedelta(minutes=45),
        resolved_at=start + timedelta(minutes=300),
    )
    assert result == {"ack_breached": True, "resolve_breached": True}
