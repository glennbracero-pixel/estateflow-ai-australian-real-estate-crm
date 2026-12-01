
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.database import get_connection


def create_confirmed_requirements_table():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS buyer_requirements (
                    lead_id UUID PRIMARY KEY
                        REFERENCES leads(lead_id)
                        ON DELETE CASCADE,

                    requirements JSONB NOT NULL,

                    agent_confirmed BOOLEAN NOT NULL
                        DEFAULT TRUE
                        CHECK (agent_confirmed = TRUE),

                    confirmed_at TIMESTAMP NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
                );
            """)

        connection.commit()
        print(
            "Confirmed buyer requirements table created successfully!"
        )

    finally:
        connection.close()


def save_confirmed_buyer_requirements(lead_id, requirements):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO buyer_requirements (
                    lead_id,
                    requirements,
                    agent_confirmed,
                    confirmed_at
                )
                VALUES (%s, %s, TRUE, CURRENT_TIMESTAMP)

                ON CONFLICT (lead_id)
                DO UPDATE SET
                    requirements = EXCLUDED.requirements,
                    agent_confirmed = TRUE,
                    confirmed_at = CURRENT_TIMESTAMP

                RETURNING *;
                """,
                (
                    lead_id,
                    Jsonb(requirements),
                ),
            )

            saved_record = cursor.fetchone()

        connection.commit()
        return saved_record

    finally:
        connection.close()


def get_confirmed_buyer_requirements(lead_id):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    lead_id,
                    requirements,
                    agent_confirmed,
                    confirmed_at
                FROM buyer_requirements
                WHERE lead_id = %s
                AND agent_confirmed = TRUE;
                """,
                (lead_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()
