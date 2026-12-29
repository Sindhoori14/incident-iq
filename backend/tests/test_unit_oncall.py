from datetime import UTC, datetime, timedelta

from app.services.oncall_service import compute_current_oncall_index


def test_empty_team_returns_negative_one() -> None:
    anchor = datetime(2026, 1, 1, tzinfo=UTC)
    assert compute_current_oncall_index(anchor, 24, 0, anchor) == -1


def test_round_robin_wraps_correctly() -> None:
    anchor = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    assert compute_current_oncall_index(anchor, 24, 3, anchor) == 0
    assert compute_current_oncall_index(anchor, 24, 3, anchor + timedelta(hours=25)) == 1
    assert compute_current_oncall_index(anchor, 24, 3, anchor + timedelta(hours=49)) == 2
    assert compute_current_oncall_index(anchor, 24, 3, anchor + timedelta(hours=73)) == 0
