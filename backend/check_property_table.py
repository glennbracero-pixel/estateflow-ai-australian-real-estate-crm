
from backend.database import get_connection

connection = get_connection()

try:
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_name = 'property_activity_logs';
        """)

        result = cursor.fetchone()

        print("Database table:", result)

finally:
    connection.close()
