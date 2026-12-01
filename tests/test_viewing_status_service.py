
from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from backend import viewings


class FakeConnection:
    def __init__(self, viewing=None, activity=None):
        self.viewing = viewing
        self.activity = activity
        self.closed = False
        self.executed_sql = []
        self.last_params = None

    @contextmanager
    def transaction(self):
        yield

    @contextmanager
    def cursor(self, row_factory=None):
        cursor = MagicMock()

        def execute(sql, params=None):
            self.executed_sql.append(" ".join(sql.split()))
            self.last_params = params

        cursor.execute.side_effect = execute

        def fetchone():
            sql = self.executed_sql[-1]

            if "SELECT *" in sql:
                return self.viewing

            if "UPDATE viewing_requests" in sql:
                return {
                    **self.viewing,
                    "status": self.last_params[0],
                }

            if "INSERT INTO viewing_activity_logs" in sql:
                return self.activity

            return None

        cursor.fetchone.side_effect = fetchone
        yield cursor

    def close(self):
        self.closed = True


def test_valid_transition_updates_status_and_records_activity(mocker):
    viewing = {"viewing_id": "test-id", "status": "requested"}
    activity = {"old_status": "requested", "new_status": "confirmed"}

    connection = FakeConnection(viewing, activity)
    mocker.patch.object(viewings, "get_connection", return_value=connection)

    result = viewings.update_viewing_status_with_activity(
        "test-id", "confirmed"
    )

    assert result["viewing"]["status"] == "confirmed"
    assert result["previous_status"] == "requested"
    assert result["activity"] == activity
    assert result["activity_recorded"] is True
    assert any("UPDATE viewing_requests" in sql for sql in connection.executed_sql)
    assert any("INSERT INTO viewing_activity_logs" in sql for sql in connection.executed_sql)
    assert connection.closed is True


def test_invalid_transition_does_not_update_or_record_activity(mocker):
    viewing = {"viewing_id": "test-id", "status": "confirmed"}

    connection = FakeConnection(viewing)
    mocker.patch.object(viewings, "get_connection", return_value=connection)

    with pytest.raises(viewings.InvalidViewingStatusTransitionError):
        viewings.update_viewing_status_with_activity(
            "test-id", "requested"
        )

    assert not any("UPDATE viewing_requests" in sql for sql in connection.executed_sql)
    assert not any("INSERT INTO viewing_activity_logs" in sql for sql in connection.executed_sql)
    assert connection.closed is True


def test_repeating_status_does_not_create_activity(mocker):
    viewing = {"viewing_id": "test-id", "status": "confirmed"}

    connection = FakeConnection(viewing)
    mocker.patch.object(viewings, "get_connection", return_value=connection)

    result = viewings.update_viewing_status_with_activity(
        "test-id", "confirmed"
    )

    assert result["activity_recorded"] is False
    assert result["activity"] is None
    assert not any("UPDATE viewing_requests" in sql for sql in connection.executed_sql)
    assert not any("INSERT INTO viewing_activity_logs" in sql for sql in connection.executed_sql)
    assert connection.closed is True


def test_missing_viewing_returns_none(mocker):
    connection = FakeConnection(viewing=None)
    mocker.patch.object(viewings, "get_connection", return_value=connection)

    result = viewings.update_viewing_status_with_activity(
        "missing-id", "confirmed"
    )

    assert result is None
    assert connection.closed is True
