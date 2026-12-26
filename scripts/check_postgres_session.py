from sqlalchemy import text

from app.db_pg.session import engine, SessionLocal


def main():

    try:
        with SessionLocal() as session:

            result = session.execute(text("""
                SELECT
                    current_database() AS database,
                    current_user AS username,
                    CURRENT_TIMESTAMP AS server_time
            """)).mappings().one()

            print("Database Session: SUCCESS")

            for key, value in result.items():
                print(f"{key}: {value}")

        print("Database Session: CLOSED")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()