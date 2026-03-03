import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

USERS_DB_URL = os.getenv("USERS_DB_URL")

if USERS_DB_URL and "sqlite://" in USERS_DB_URL:
    engine = create_engine(
        USERS_DB_URL,
        connect_args={"check_same_thread": False},
    )
elif USERS_DB_URL and "postgres" in USERS_DB_URL:
    db_url = USERS_DB_URL
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    engine = create_engine(db_url, pool_pre_ping=True)
else:
    raise ValueError("USERS_DB_URL environment variable is required")

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
