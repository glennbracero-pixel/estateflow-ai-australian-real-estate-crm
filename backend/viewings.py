from datetime import timedelta, timezone
from uuid import uuid4

from psycopg.rows import dict_row

from backend.database import get_connection


VIEWING_DURATION_MINUTES = 60


class DuplicateViewingError(Exception):
    """Raised when an active viewing already exists for the exact appointment."""


class ViewingConflictError(Exception):
    """Raised when another active viewing overlaps on the same property."""


class InvalidViewingStatusTransitionError(Exception):
    """Raised when a viewing status change is not allowed."""


def create_viewings_table():
    """Create the property viewing requests table."""

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS viewing_requests (
                    viewing_id UUID PRIMARY KEY,
                    lead_id UUID NOT NULL REFERENCES leads(lead_id),
                    property_id UUID NOT NULL REFERENCES properties(property_id),
                    requested_date TIMESTAMP NOT NULL,
                    status VARCHAR(20) NOT NULL DEFAULT 'requested'
                        CHECK (
                            status IN (
                                'requested',
                                'confirmed',
                                'completed',
                                'cancelled'
                            )
                        ),
                    customer_notes TEXT,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        connection.commit()

    finally:
        connection.close()


def create_viewing_request(
    lead_id,
    property_id,
    requested_date,
    customer_notes=None,
):
    """
    Save a new property viewing request.

    Appointments have a fixed 60-minute duration. A property row lock
    serializes booking attempts for the same property, including requests
    from different buyers. A buyer lead row lock also serializes requests
    for the same buyer across different properties.

    Exact duplicate appointments are rejected separately from overlapping
    appointments. Cancelled requests do not block a new booking.
    """

    if requested_date.tzinfo is None or requested_date.utcoffset() is None:
        raise ValueError("Viewing date must include a timezone offset.")

    # The database column is TIMESTAMP WITHOUT TIME ZONE, so store UTC
    # consistently as a naive datetime rather than relying on server timezone.
    database_requested_date = (
        requested_date.astimezone(timezone.utc).replace(tzinfo=None)
    )
    database_viewing_end = database_requested_date + timedelta(
        minutes=VIEWING_DURATION_MINUTES
    )

    connection = get_connection()

    try:
        with connection.transaction():
            with connection.cursor(row_factory=dict_row) as cursor:
                # Lock the property first. This serializes bookings for the
                # same property even when different buyers submit requests.
                cursor.execute(
                    """
                    SELECT property_id
                    FROM properties
                    WHERE property_id = %s
                    FOR UPDATE;
                    """,
                    (property_id,),
                )

                property_row = cursor.fetchone()

                if property_row is None:
                    raise ValueError("Property not found.")

                # Also serialize requests made by the same buyer.
                cursor.execute(
                    """
                    SELECT lead_id
                    FROM leads
                    WHERE lead_id = %s
                    FOR UPDATE;
                    """,
                    (lead_id,),
                )

                lead_row = cursor.fetchone()

                if lead_row is None:
                    raise ValueError("Buyer lead not found.")

                # Preserve the existing exact-duplicate protection.
                cursor.execute(
                    """
                    SELECT viewing_id
                    FROM viewing_requests
                    WHERE lead_id = %s
                      AND property_id = %s
                      AND requested_date = %s
                      AND status <> 'cancelled'
                    LIMIT 1;
                    """,
                    (
                        lead_id,
                        property_id,
                        database_requested_date,
                    ),
                )

                existing_viewing = cursor.fetchone()

                if existing_viewing is not None:
                    raise DuplicateViewingError(
                        "An active viewing already exists for this appointment."
                    )

                # A new 60-minute slot conflicts when it intersects any
                # existing requested or confirmed 60-minute slot.
                cursor.execute(
                    """
                    SELECT viewing_id, requested_date, status
                    FROM viewing_requests
                    WHERE property_id = %s
                      AND status IN ('requested', 'confirmed')
                      AND requested_date < %s
                      AND requested_date + (%s * INTERVAL '1 minute') > %s
                    LIMIT 1;
                    """,
                    (
                        property_id,
                        database_viewing_end,
                        VIEWING_DURATION_MINUTES,
                        database_requested_date,
                    ),
                )

                conflicting_viewing = cursor.fetchone()

                if conflicting_viewing is not None:
                    raise ViewingConflictError(
                        "Another active viewing overlaps with this appointment."
                    )

                viewing_id = uuid4()

                cursor.execute(
                    """
                    INSERT INTO viewing_requests (
                        viewing_id,
                        lead_id,
                        property_id,
                        requested_date,
                        customer_notes
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING *;
                    """,
                    (
                        viewing_id,
                        lead_id,
                        property_id,
                        database_requested_date,
                        customer_notes,
                    ),
                )

                viewing = cursor.fetchone()

        return viewing

    finally:
        connection.close()


def get_viewing_requests():
    """Retrieve all property viewing requests."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    v.*,
                    l.customer_name,
                    l.customer_email,
                    p.address,
                    p.suburb,
                    p.state,
                    p.postcode,
                    p.price_aud
                FROM viewing_requests v
                JOIN leads l ON v.lead_id = l.lead_id
                JOIN properties p ON v.property_id = p.property_id
                ORDER BY v.requested_date ASC;
                """
            )

            return cursor.fetchall()

    finally:
        connection.close()


def get_viewing_request_by_id(viewing_id):
    """Retrieve one viewing request."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT *
                FROM viewing_requests
                WHERE viewing_id = %s;
                """,
                (viewing_id,),
            )

            return cursor.fetchone()

    finally:
        connection.close()


def update_viewing_status(viewing_id, new_status):
    """Update a viewing request status without adding history."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                UPDATE viewing_requests
                SET status = %s
                WHERE viewing_id = %s
                RETURNING *;
                """,
                (new_status, viewing_id),
            )

            viewing = cursor.fetchone()

        connection.commit()
        return viewing

    finally:
        connection.close()


def update_viewing_status_with_activity(viewing_id, new_status):
    """
    Update viewing status and insert its activity history atomically.

    Allowed transitions:
    requested -> confirmed or cancelled
    confirmed -> completed or cancelled
    completed -> no further transitions
    cancelled -> no further transitions

    Repeating the current status is an idempotent no-op and does not
    create an additional activity record.
    """

    allowed_transitions = {
        "requested": {"confirmed", "cancelled"},
        "confirmed": {"completed", "cancelled"},
        "completed": set(),
        "cancelled": set(),
    }

    connection = get_connection()

    try:
        with connection.transaction():
            with connection.cursor(row_factory=dict_row) as cursor:
                # Lock the viewing record to prevent concurrent status changes.
                cursor.execute(
                    """
                    SELECT *
                    FROM viewing_requests
                    WHERE viewing_id = %s
                    FOR UPDATE;
                    """,
                    (viewing_id,),
                )

                existing_viewing = cursor.fetchone()

                if existing_viewing is None:
                    return None

                previous_status = existing_viewing["status"]

                # Repeating the current status is harmless and creates no history.
                if previous_status == new_status:
                    return {
                        "viewing": existing_viewing,
                        "previous_status": previous_status,
                        "activity": None,
                        "activity_recorded": False,
                    }

                permitted = allowed_transitions.get(previous_status, set())
                if new_status not in permitted:
                    raise InvalidViewingStatusTransitionError(
                        f"Cannot change viewing status from "
                        f"'{previous_status}' to '{new_status}'."
                    )

                cursor.execute(
                    """
                    UPDATE viewing_requests
                    SET status = %s
                    WHERE viewing_id = %s
                    RETURNING *;
                    """,
                    (new_status, viewing_id),
                )

                updated_viewing = cursor.fetchone()

                # Keep the status update and its activity record in one transaction.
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
                        previous_status,
                        new_status,
                    ),
                )

                activity = cursor.fetchone()

                return {
                    "viewing": updated_viewing,
                    "previous_status": previous_status,
                    "activity": activity,
                    "activity_recorded": True,
                }

    finally:
        connection.close()


def get_agent_viewing_statistics(agent_id):
    """Calculate viewing appointment statistics for one agent."""

    connection = get_connection()

    try:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS total_viewings,

                    COUNT(*) FILTER (
                        WHERE v.status = 'requested'
                    ) AS requested_viewings,

                    COUNT(*) FILTER (
                        WHERE v.status = 'confirmed'
                    ) AS confirmed_viewings,

                    COUNT(*) FILTER (
                        WHERE v.status = 'completed'
                    ) AS completed_viewings,

                    COUNT(*) FILTER (
                        WHERE v.status = 'cancelled'
                    ) AS cancelled_viewings,

                    COUNT(*) FILTER (
                        WHERE v.status IN ('confirmed', 'completed')
                    ) AS accepted_viewings

                FROM viewing_requests v
                JOIN leads l ON v.lead_id = l.lead_id
                WHERE l.assigned_agent_id = %s;
                """,
                (agent_id,),
            )

            statistics = cursor.fetchone()

            total = statistics["total_viewings"]
            accepted = statistics["accepted_viewings"]

            statistics["confirmation_rate"] = (
                round((accepted / total) * 100, 2)
                if total > 0
                else 0.0
            )

            return statistics

    finally:
        connection.close()
