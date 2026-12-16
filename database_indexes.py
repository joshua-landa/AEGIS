
from sqlalchemy import text
from database import engine


INDEXES = [

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_type
    ON incidents (type);
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_timestamp
    ON incidents (timestamp DESC);
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_type_timestamp
    ON incidents (type, timestamp DESC);
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_first_seen
    ON incidents (first_seen);
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_last_seen
    ON incidents (last_seen);
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_magnitude
    ON incidents (magnitude DESC)
    WHERE type = 'Earthquake';
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_incidents_affected_zones
    ON incidents USING GIN (affected_zones);
    """

]


def create_indexes():

    with engine.begin() as connection:

        for index in INDEXES:

            connection.execute(text(index))

            print("Index created or already exists.")

        connection.execute(
            text("ANALYZE incidents;")
        )

    print("\nDatabase optimization complete.")


if __name__ == "__main__":

    create_indexes()
