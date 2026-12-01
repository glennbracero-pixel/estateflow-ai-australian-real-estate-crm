
from backend.activity_log import (
    create_activity_log_table,
    get_lead_activities,
    log_activity,
)

TEST_LEAD_ID = "2605c0b5-ed87-4e81-a8ca-89799f1da089"


def test_activity_log_can_be_created_and_retrieved():
    create_activity_log_table()

    activity_id = log_activity(
        TEST_LEAD_ID,
        "test_activity",
        "Automated activity log test.",
    )

    activities = get_lead_activities(TEST_LEAD_ID)

    matching_activities = [
        activity
        for activity in activities
        if str(activity["activity_id"]) == activity_id
    ]

    assert len(matching_activities) == 1

    activity = matching_activities[0]

    assert activity["activity_type"] == "test_activity"
    assert activity["description"] == "Automated activity log test."
    assert str(activity["lead_id"]) == TEST_LEAD_ID
    assert activity["created_at"] is not None


def test_activity_history_is_newest_first():
    activities = get_lead_activities(TEST_LEAD_ID)

    timestamps = [
        activity["created_at"]
        for activity in activities
    ]

    assert timestamps == sorted(timestamps, reverse=True)
