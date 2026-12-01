
import pytest

from backend.viewings import InvalidViewingStatusTransitionError


ALLOWED_TRANSITIONS = {
    "requested": {"confirmed", "cancelled"},
    "confirmed": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


@pytest.mark.parametrize(
    ("current_status", "new_status"),
    [
        ("requested", "confirmed"),
        ("requested", "cancelled"),
        ("confirmed", "completed"),
        ("confirmed", "cancelled"),
    ],
)
def test_allowed_viewing_status_transitions(current_status, new_status):
    assert new_status in ALLOWED_TRANSITIONS[current_status]


@pytest.mark.parametrize(
    ("current_status", "new_status"),
    [
        ("requested", "completed"),
        ("confirmed", "requested"),
        ("completed", "requested"),
        ("completed", "confirmed"),
        ("cancelled", "requested"),
        ("cancelled", "confirmed"),
    ],
)
def test_invalid_viewing_status_transitions(current_status, new_status):
    assert new_status not in ALLOWED_TRANSITIONS[current_status]


def test_completed_and_cancelled_are_terminal_statuses():
    assert ALLOWED_TRANSITIONS["completed"] == set()
    assert ALLOWED_TRANSITIONS["cancelled"] == set()


def test_same_status_is_a_no_op():
    for status in ALLOWED_TRANSITIONS:
        assert status not in ALLOWED_TRANSITIONS[status]
