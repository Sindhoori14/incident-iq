import pytest

from app.core.exceptions import ValidationAppError
from app.models.incident import IncidentStatus
from app.services.state_machine import can_transition, validate_transition


def test_valid_transitions() -> None:
    assert can_transition(IncidentStatus.INVESTIGATING, IncidentStatus.IDENTIFIED)
    assert can_transition(IncidentStatus.IDENTIFIED, IncidentStatus.MONITORING)
    assert can_transition(IncidentStatus.MONITORING, IncidentStatus.RESOLVED)
    assert can_transition(IncidentStatus.RESOLVED, IncidentStatus.REOPENED)
    assert can_transition(IncidentStatus.REOPENED, IncidentStatus.INVESTIGATING)


def test_self_transition_is_allowed() -> None:
    validate_transition(IncidentStatus.INVESTIGATING, IncidentStatus.INVESTIGATING)


def test_invalid_transition_raises() -> None:
    assert not can_transition(IncidentStatus.RESOLVED, IncidentStatus.MONITORING)
    with pytest.raises(ValidationAppError):
        validate_transition(IncidentStatus.RESOLVED, IncidentStatus.MONITORING)
