
import uuid

from psycopg.rows import dict_row

from backend.database import get_connection


def create_agents_table():
    """Create the real estate agents table."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS agents (
                    agent_id UUID PRIMARY KEY,
                    agent_name VARCHAR(100) NOT NULL,
                    agent_email VARCHAR(255) NOT NULL UNIQUE,
                    is_active BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        connection.commit()
        print("Agents table created successfully!")

    finally:
        connection.close()


def create_agent(agent_name, agent_email):
    """Create a new agent record."""

    agent_id = uuid.uuid4()
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO agents (
                    agent_id,
                    agent_name,
                    agent_email
                )
                VALUES (%s, %s, %s)
                RETURNING agent_id;
                """,
                (agent_id, agent_name, agent_email),
            )

            result = cursor.fetchone()

        connection.commit()
        return result[0]

    finally:
        connection.close()


def fetch_agents():
    """Retrieve all agents, newest first."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM agents
                ORDER BY created_at DESC;
                """
            )

            return cursor.fetchall()

    finally:
        connection.close()


def add_agent_assignment_to_leads():
    """Add an optional agent assignment to existing leads."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                ALTER TABLE leads
                ADD COLUMN IF NOT EXISTS assigned_agent_id UUID
                REFERENCES agents(agent_id);
                """
            )

        connection.commit()
        print("Lead agent assignment column created successfully!")

    finally:
        connection.close()
def update_lead_agent_assignment(lead_id, agent_id):
    """Assign or reassign an existing lead to an agent."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE leads
                SET assigned_agent_id = %s
                WHERE lead_id = %s
                RETURNING lead_id, assigned_agent_id;
                """,
                (agent_id, lead_id),
            )

            result = cursor.fetchone()

        connection.commit()
        return result

    finally:
        connection.close()

def get_agent_by_id(agent_id):
    """Retrieve one agent by ID."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM agents
                WHERE agent_id = %s;
                """,
                (agent_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()


def fetch_leads_by_agent(agent_id):
    """Retrieve all leads assigned to a specific agent."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM leads
                WHERE assigned_agent_id = %s
                ORDER BY created_at DESC;
                """,
                (agent_id,),
            )

            return cursor.fetchall()

    finally:
        connection.close()


def get_agent_lead_statistics(agent_id):
    """Calculate lead statistics for one agent."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS total_leads,
                    COUNT(*) FILTER (
                        WHERE status = 'new'
                    ) AS new_leads,
                    COUNT(*) FILTER (
                        WHERE status = 'contacted'
                    ) AS contacted_leads,
                    COUNT(*) FILTER (
                        WHERE status = 'qualified'
                    ) AS qualified_leads,
                    COUNT(*) FILTER (
                        WHERE status = 'closed'
                    ) AS closed_leads
                FROM leads
                WHERE assigned_agent_id = %s;
                """,
                (agent_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()
