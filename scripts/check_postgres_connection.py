import os

import psycopg
from dotenv import load_dotenv


load_dotenv()

database_url = os.environ["NEON_POSTGRES_URI"]


def main():

    with psycopg.connect(
        database_url,
        connect_timeout=10
    ) as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    version()
            """)

            database, user, version = cursor.fetchone()

            print("Connection: SUCCESS")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"Version: {version}")


if __name__ == "__main__":
    main()