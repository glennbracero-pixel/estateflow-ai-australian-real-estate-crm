
from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from backend import follow_ups


class FakeConnection:
    def __init__(self, follow_up=None):
        self.follow_up = follow_up
        self.closed = False
        self.commits = 0
        self.executed_sql = []
        self.last_params = None

    @contextmanager
    def cursor(self, row_factory=None):
        cursor = MagicMock()

        def execute(sql, params=None):
            self.executed_sql.append(" ".join(sql.split()))
            self.last_params = params

        cursor.execute.side_effect = execute

        def fetchone():
            sql = self.executed_sql[-1]

            if "SELECT * FROM follow_ups" in sql:
                return self.follow_up

            if "UPDATE follow_ups" in sql:
                return {
                    **self.follow_up,
                    "status": self.last_params[0],
                }

            return None

        cursor.fetchone.side_effect = fetchone
        yield cursor

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def test_pending_follow_up_can_be_completed(mocker):
    follow_up = {
        "follow_up_id": "test-id",
        "status": "pending",
    }

    connection = FakeConnection(follow_up)
    mocker.patch.object(
        follow_ups,
        "get_connection",
        return_value=connection,
    )

    result = follow_ups.update_follow_up_status(
        "test-id",
        "completed",
    )

    assert result["status"] == "completed"
    assert any(
        "UPDATE follow_ups" in sql
        for sql in connection.executed_sql
    )
    assert connection.commits == 1
    assert connection.closed is True


def test_pending_follow_up_can_be_cancelled(mocker):
    follow_up = {
        "follow_up_id": "test-id",
        "status": "pending",
    }

    connection = FakeConnection(follow_up)
    mocker.patch.object(
        follow_ups,
        "get_connection",
        return_value=connection,
    )

    result = follow_ups.update_follow_up_status(
        "test-id",
        "cancelled",
    )

    assert result["status"] == "cancelled"
    assert connection.closed is True


def test_completed_follow_up_cannot_be_reopened(mocker):
    follow_up = {
        "follow_up_id": "test-id",
        "status": "completed",
    }

    connection = FakeConnection(follow_up)
    mocker.patch.object(
        follow_ups,
        "get_connection",
        return_value=connection,
    )

    with pytest.raises(
        ValueError,
        match="cannot be reopened",
    ):
        follow_ups.update_follow_up_status(
            "test-id",
            "pending",
        )

    assert not any(
        "UPDATE follow_ups" in sql
        for sql in connection.executed_sql
    )
    assert connection.closed is True


def test_cancelled_follow_up_cannot_be_changed(mocker):
    follow_up = {
        "follow_up_id": "test-id",
        "status": "cancelled",
    }

    connection = FakeConnection(follow_up)
    mocker.patch.object(
        follow_ups,
        "get_connection",
        return_value=connection,
    )

    with pytest.raises(
        ValueError,
        match="cannot be changed",
    ):
        follow_ups.update_follow_up_status(
            "test-id",
            "completed",
        )

    assert not any(
        "UPDATE follow_ups" in sql
        for sql in connection.executed_sql
    )
    assert connection.closed is True


def test_missing_follow_up_returns_none(mocker):
    connection = FakeConnection(follow_up=None)
    mocker.patch.object(
        follow_ups,
        "get_connection",
        return_value=connection,
    )

    result = follow_ups.update_follow_up_status(
        "missing-id",
        "completed",
    )

    assert result is None
    assert connection.closed is True


def test_invalid_status_is_rejected(mocker):
    get_connection = mocker.patch.object(
        follow_ups,
        "get_connection",
    )

    with pytest.raises(
        ValueError,
        match="Invalid follow-up status",
    ):
        follow_ups.update_follow_up_status(
            "test-id",
            "unknown",
        )

    get_connection.assert_not_called()
