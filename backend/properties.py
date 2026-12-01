
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


def create_properties_table():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS properties (
                    property_id UUID PRIMARY KEY,
                    address VARCHAR(200) NOT NULL,
                    suburb VARCHAR(80) NOT NULL,
                    state VARCHAR(3) NOT NULL,
                    postcode VARCHAR(4) NOT NULL,
                    property_type VARCHAR(20) NOT NULL,
                    bedrooms INTEGER NOT NULL,
                    bathrooms INTEGER NOT NULL,
                    price_aud NUMERIC(12, 2) NOT NULL,
                    listing_status VARCHAR(20) NOT NULL DEFAULT 'available',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

        connection.commit()
        print("Properties table created successfully!")

    finally:
        connection.close()


def insert_property(property_data):
    connection = get_connection()

    try:
        property_record = {
            "property_id": uuid4(),
            **property_data,
        }

        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                INSERT INTO properties (
                    property_id,
                    address,
                    suburb,
                    state,
                    postcode,
                    property_type,
                    bedrooms,
                    bathrooms,
                    price_aud,
                    listing_status
                )
                VALUES (
                    %(property_id)s,
                    %(address)s,
                    %(suburb)s,
                    %(state)s,
                    %(postcode)s,
                    %(property_type)s,
                    %(bedrooms)s,
                    %(bathrooms)s,
                    %(price_aud)s,
                    %(listing_status)s
                )
                RETURNING *;
                """,
                property_record,
            )

            saved_property = cursor.fetchone()

        connection.commit()
        return saved_property

    finally:
        connection.close()


def fetch_properties():
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("""
                SELECT *
                FROM properties
                ORDER BY created_at DESC;
            """)

            return cursor.fetchall()

    finally:
        connection.close()


def search_properties(
    suburb=None,
    state=None,
    property_type=None,
    listing_status=None,
):
    connection = get_connection()

    try:
        query = """
            SELECT *
            FROM properties
            WHERE
                (%s::text IS NULL OR suburb ILIKE %s)
                AND (%s::text IS NULL OR state = %s)
                AND (%s::text IS NULL OR property_type = %s)
                AND (%s::text IS NULL OR listing_status = %s)
            ORDER BY created_at DESC;
        """

        parameters = (
            suburb,
            f"%{suburb}%" if suburb else None,
            state,
            state,
            property_type,
            property_type,
            listing_status,
            listing_status,
        )

        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, parameters)
            return cursor.fetchall()

    finally:
        connection.close()


def get_property_by_id(property_id):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM properties
                WHERE property_id = %s;
                """,
                (property_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()


def update_property_status(property_id, listing_status):
    """
    Update a property's listing status and record the change
    in the same database transaction.
    """

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:

            cursor.execute(
                """
                SELECT listing_status
                FROM properties
                WHERE property_id = %s
                FOR UPDATE;
                """,
                (property_id,),
            )

            existing_property = cursor.fetchone()

            if existing_property is None:
                connection.rollback()
                return None

            previous_status = existing_property["listing_status"]

            cursor.execute(
                """
                UPDATE properties
                SET listing_status = %s
                WHERE property_id = %s
                RETURNING *;
                """,
                (listing_status, property_id),
            )

            updated_property = cursor.fetchone()

            activity_id = None

            if previous_status != listing_status:
                activity_id = uuid4()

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
                        "property_status_changed",
                        (
                            "Property listing status changed from "
                            f"{previous_status} to {listing_status}."
                        ),
                    ),
                )

            connection.commit()

            updated_property["previous_status"] = previous_status
            updated_property["activity_recorded"] = activity_id is not None
            updated_property["activity_id"] = (
                str(activity_id) if activity_id else None
            )

            return updated_property

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def find_matching_properties(
    suburb,
    state,
    property_type,
    budget_min,
    budget_max,
    min_bedrooms=0,
    min_bathrooms=0,
    postcode=None,
):
    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM properties
                WHERE
                    suburb ILIKE %s
                    AND state = %s
                    AND property_type = %s
                    AND price_aud BETWEEN %s AND %s
                    AND bedrooms >= %s
                    AND bathrooms >= %s
                    AND (%s::text IS NULL OR postcode = %s)
                    AND listing_status = 'available'
                ORDER BY price_aud ASC;
                """,
                (
                    suburb,
                    state,
                    property_type,
                    budget_min,
                    budget_max,
                    min_bedrooms,
                    min_bathrooms,
                    postcode,
                    postcode,
                ),
            )

            return cursor.fetchall()

    finally:
        connection.close()
