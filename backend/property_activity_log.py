
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


def create_property_activity_log_table():
    """Create a separate activity table for property listings."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS property_activity_logs (
                    activity_id UUID PRIMARY KEY,
                    property_id UUID NOT NULL
                        REFERENCES properties(property_id)
                        ON DELETE CASCADE,
                    activity_type VARCHAR(100) NOT NULL,
                    description TEXT NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE
                        DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        connection.commit()

        print("Property activity log table created successfully!")

    finally:
        connection.close()


def log_property_activity(
    property_id,
    activity_type,
    description,
):
    """Save an activity for an existing property."""

    activity_id = uuid4()

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO property_activity_logs (
                    activity_id,
                    property_id,
                    activity_type,
                    description
                )
                VALUES (%s, %s, %s, %s);
                """,
                (
                    activity_id,
                    property_id,
                    activity_type,
                    description,
                ),
            )

        connection.commit()

        return str(activity_id)

    finally:
        connection.close()


def get_property_activities(property_id):
    """Retrieve activity history for one property."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM property_activity_logs
                WHERE property_id = %s
                ORDER BY created_at DESC;
                """,
                (property_id,),
            )

            return cursor.fetchall()

    finally:
        connection.close()
