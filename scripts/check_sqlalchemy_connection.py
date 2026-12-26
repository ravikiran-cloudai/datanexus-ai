import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

load_dotenv()

database_url = make_url(
    os.environ["NEON_POSTGRES_URI"]
).set(drivername="postgresql+psycopg")


engine = create_engine(
    database_url,
    pool_size=2,
    max_overflow=3,
    pool_pre_ping=True,
    pool_timeout=10,
    connect_args={"connect_timeout": 10}
)


def main():

    try:
        with engine.connect() as conn:

            result = conn.execute(text("""
                SELECT
                    current_database() AS database,
                    current_user AS username,
                    version() AS version
            """)).mappings().one()

            print("SQLAlchemy Connection: SUCCESS")

            for key, value in result.items():
                print(f"{key}: {value}")

        print("\nConnection Pool:")
        print(engine.pool.status())

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()