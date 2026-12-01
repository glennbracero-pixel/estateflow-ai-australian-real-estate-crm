
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


def create_activity_log_table():
    """Create the activity log table if it does not exist."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS activity_logs (
                    activity_id UUID PRIMARY KEY,
                    lead_id UUID NOT NULL REFERENCES leads(lead_id)
                        ON DELETE CASCADE,
                    activity_type VARCHAR(100) NOT NULL,
                    description TEXT NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE
                        DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        connection.commit()

    finally:
        connection.close()


def log_activity(lead_id, activity_type, description):
    """Save one activity record for an existing lead."""

    activity_id = uuid4()

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO activity_logs (
                    activity_id,
                    lead_id,
                    activity_type,
                    description
                )
                VALUES (%s, %s, %s, %s);
                """,
                (
                    activity_id,
                    lead_id,
                    activity_type,
                    description,
                ),
            )

        connection.commit()

        return str(activity_id)

    finally:
        connection.close()


def get_lead_activities(lead_id):
    """Retrieve activity records for one lead."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM activity_logs
                WHERE lead_id = %s
                ORDER BY created_at DESC;
                """,
                (lead_id,),
            )

            return cursor.fetchall()

    finally:
        connection.close()
