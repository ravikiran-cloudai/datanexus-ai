import os

from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


load_dotenv()


# The engine is created on first use, not at import. The API can then start,
# and its tests can run, without a database address.
@lru_cache
def get_engine():

    database_url = make_url(
        os.environ["NEON_POSTGRES_URI"]
    ).set(drivername="postgresql+psycopg")

    return create_engine(
        database_url,
        pool_size=2,
        max_overflow=3,
        pool_pre_ping=True,
        pool_timeout=10,
        connect_args={"connect_timeout": 10}
    )


@lru_cache
def get_session_factory():

    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False
    )


# Keeps "from app.db_pg.session import engine, SessionLocal" working.
def __getattr__(name):

    if name == "engine":
        return get_engine()

    if name == "SessionLocal":
        return get_session_factory()

    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}"
    )


def get_db():
    with get_session_factory()() as session:
        yield session
