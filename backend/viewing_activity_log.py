
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


def create_viewing_activity_log_table():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS viewing_activity_logs (
                    activity_id UUID PRIMARY KEY,
                    viewing_id UUID NOT NULL
                        REFERENCES viewing_requests(viewing_id),
                    old_status VARCHAR(20) NOT NULL,
                    new_status VARCHAR(20) NOT NULL,
                    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        connection.commit()

    finally:
        connection.close()


def log_viewing_activity(viewing_id, old_status, new_status):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO viewing_activity_logs (
                    activity_id,
                    viewing_id,
                    old_status,
                    new_status
                )
                VALUES (%s, %s, %s, %s)
                RETURNING *;
                """,
                (
                    uuid4(),
                    viewing_id,
                    old_status,
                    new_status,
                ),
            )

            activity = cursor.fetchone()

        connection.commit()
        return activity

    finally:
        connection.close()


def get_viewing_activities(viewing_id):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM viewing_activity_logs
                WHERE viewing_id = %s
                ORDER BY changed_at DESC;
                """,
                (viewing_id,),
            )

            return cursor.fetchall()

    finally:
        connection.close()
