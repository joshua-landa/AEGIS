import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

# Database configuration
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5433")),
    database=os.getenv("DB_NAME")
)

# Create database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


# Restricted database connection for AI tools

READER_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv(
        "DB_READER_USER",
        "aegis_reader"
    ),
    password=os.getenv("DB_READER_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5433")),
    database=os.getenv("DB_NAME")
)

reader_engine = create_engine(
    READER_DATABASE_URL,
    pool_pre_ping=True
)


def test_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT version();")
        )

        print("Successfully connected to PostgreSQL!")
        print(result.scalar())



def create_tables():

    query = text("""
        CREATE TABLE IF NOT EXISTS incidents (
            id BIGSERIAL PRIMARY KEY,
            incident_key TEXT UNIQUE NOT NULL,
            type TEXT NOT NULL,
            title TEXT NOT NULL,
            location TEXT,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            severity TEXT,
            magnitude DOUBLE PRECISION,
            magnitude_unit TEXT,
            timestamp TIMESTAMPTZ,
            source TEXT NOT NULL,
            geometry JSONB,
            affected_zones JSONB,
            first_seen TIMESTAMPTZ DEFAULT NOW(),
            last_seen TIMESTAMPTZ DEFAULT NOW()
        );
    """)

    with engine.begin() as connection:
        connection.execute(query)

    print("Incident table created successfully!")


if __name__ == "__main__":
    test_connection()
    create_tables()

