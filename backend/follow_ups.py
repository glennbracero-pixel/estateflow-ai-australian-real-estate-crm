
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


def create_follow_ups_table():
    """Create the customer follow-up scheduling table."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS follow_ups (
                    follow_up_id UUID PRIMARY KEY,
                    lead_id UUID NOT NULL REFERENCES leads(lead_id)
                        ON DELETE CASCADE,
                    scheduled_for TIMESTAMP WITH TIME ZONE NOT NULL,
                    notes TEXT,
                    status VARCHAR(20) NOT NULL DEFAULT 'pending'
                        CHECK (
                            status IN (
                                'pending',
                                'completed',
                                'cancelled'
                            )
                        ),
                    created_at TIMESTAMP WITH TIME ZONE
                        DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP WITH TIME ZONE
                );
                """
            )

            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_follow_ups_scheduled_for
                ON follow_ups(scheduled_for);
                """
            )

            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_follow_ups_lead_id
                ON follow_ups(lead_id);
                """
            )

        connection.commit()

    finally:
        connection.close()


def create_follow_up(lead_id, scheduled_for, notes=None):
    """Schedule a follow-up for an existing customer lead."""

    follow_up_id = uuid4()

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO follow_ups (
                    follow_up_id,
                    lead_id,
                    scheduled_for,
                    notes
                )
                VALUES (%s, %s, %s, %s)
                RETURNING *;
                """,
                (
                    follow_up_id,
                    lead_id,
                    scheduled_for,
                    notes,
                ),
            )

            follow_up = cursor.fetchone()

        connection.commit()
        return follow_up

    finally:
        connection.close()


def get_follow_up_by_id(follow_up_id):
    """Retrieve one follow-up record."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM follow_ups
                WHERE follow_up_id = %s;
                """,
                (follow_up_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()


def fetch_follow_ups(status=None, lead_id=None):
    """Retrieve follow-ups, optionally filtered by status or lead."""

    conditions = []
    parameters = []

    if status is not None:
        conditions.append("f.status = %s")
        parameters.append(status)

    if lead_id is not None:
        conditions.append("f.lead_id = %s")
        parameters.append(lead_id)

    query = """
        SELECT
            f.*,
            l.customer_name,
            l.customer_email,
            l.suburb,
            l.state,
            l.assigned_agent_id
        FROM follow_ups f
        JOIN leads l ON f.lead_id = l.lead_id
    """

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY f.scheduled_for ASC;"

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, parameters)
            return cursor.fetchall()

    finally:
        connection.close()


def update_follow_up_status(follow_up_id, new_status):
    """Update a follow-up status and its completion timestamp."""

    allowed_statuses = {"pending", "completed", "cancelled"}

    if new_status not in allowed_statuses:
        raise ValueError("Invalid follow-up status.")

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM follow_ups
                WHERE follow_up_id = %s
                FOR UPDATE;
                """,
                (follow_up_id,),
            )

            follow_up = cursor.fetchone()

            if follow_up is None:
                connection.commit()
                return None

            if follow_up["status"] == "cancelled":
                raise ValueError(
                    "A cancelled follow-up cannot be changed."
                )

            if follow_up["status"] == "completed":
                if new_status != "completed":
                    raise ValueError(
                        "A completed follow-up cannot be reopened."
                    )

                connection.commit()
                return follow_up

            cursor.execute(
                """
                UPDATE follow_ups
                SET
                    status = %s,
                    completed_at = CASE
                        WHEN %s = 'completed'
                        THEN CURRENT_TIMESTAMP
                        ELSE NULL
                    END
                WHERE follow_up_id = %s
                RETURNING *;
                """,
                (
                    new_status,
                    new_status,
                    follow_up_id,
                ),
            )

            updated_follow_up = cursor.fetchone()

        connection.commit()
        return updated_follow_up

    finally:
        connection.close()
