import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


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


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def get_db():
    with SessionLocal() as session:
        yield session