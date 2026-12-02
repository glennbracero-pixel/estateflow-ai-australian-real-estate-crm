
from backend.database import create_tables
from backend.properties import create_properties_table
from backend.confirmed_requirements import (
    create_confirmed_requirements_table,
)
from backend.follow_ups import create_follow_ups_table


if __name__ == "__main__":
    create_tables()
    create_properties_table()
    create_confirmed_requirements_table()
    create_follow_ups_table()

    print("EstateFlow database initialization completed.")
