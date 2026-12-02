
import os

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


# Load private configuration from the project root .env file.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Check that your project .env file exists."
    )


def get_connection():
    return psycopg.connect(DATABASE_URL)


def create_tables():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    lead_id UUID PRIMARY KEY,
                    customer_name VARCHAR(100) NOT NULL,
                    customer_email VARCHAR(255) NOT NULL,
                    lead_type VARCHAR(10) NOT NULL,
                    state VARCHAR(3) NOT NULL,
                    suburb VARCHAR(80) NOT NULL,
                    postcode VARCHAR(4) NOT NULL,
                    property_type VARCHAR(20),
                    budget_min NUMERIC(12, 2),
                    budget_max NUMERIC(12, 2),
                    buying_or_selling_timeframe VARCHAR(100),
                    customer_message TEXT NOT NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'new',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

        connection.commit()
        print("Leads table created successfully!")

    finally:
        connection.close()


def insert_lead(lead_data):
    # Preserve compatibility with submissions that have no agent assigned.
    lead_data = dict(lead_data)
    lead_data.setdefault("assigned_agent_id", None)

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO leads (
                    lead_id,
                    customer_name,
                    customer_email,
                    lead_type,
                    state,
                    suburb,
                    postcode,
                    property_type,
                    budget_min,
                    budget_max,
                    buying_or_selling_timeframe,
                    customer_message,
                    status,
                    assigned_agent_id
                )
                VALUES (
                    %(lead_id)s,
                    %(customer_name)s,
                    %(customer_email)s,
                    %(lead_type)s,
                    %(state)s,
                    %(suburb)s,
                    %(postcode)s,
                    %(property_type)s,
                    %(budget_min)s,
                    %(budget_max)s,
                    %(buying_or_selling_timeframe)s,
                    %(customer_message)s,
                    %(status)s,
                    %(assigned_agent_id)s
                )
                RETURNING *;
                """,
                lead_data,
            )

            saved_lead = cursor.fetchone()

        connection.commit()
        return saved_lead

    finally:
        connection.close()



def fetch_leads():
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM leads
                ORDER BY created_at DESC;
                """
            )

            return cursor.fetchall()

    finally:
        connection.close()

def get_lead_by_id(lead_id):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM leads
                WHERE lead_id = %s;
                """,
                (lead_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()



def get_buyer_lead_by_id(lead_id):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    lead_id,
                    lead_type,
                    customer_message,
                    state,
                    suburb,
                    postcode,
                    property_type,
                    budget_min,
                    budget_max,
                    buying_or_selling_timeframe,
                    status,
                    created_at
                FROM leads
                WHERE lead_id = %s
                AND lead_type = 'buyer';
                """,
                (lead_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()
