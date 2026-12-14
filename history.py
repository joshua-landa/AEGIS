
import pandas as pd

from sqlalchemy import text
from database import engine


def load_history():

    query = text("""
        SELECT
            incident_key,
            type,
            title,
            location,
            latitude,
            longitude,
            severity,
            magnitude,
            magnitude_unit,
            timestamp,
            source,
            first_seen,
            last_seen
        FROM incidents
        ORDER BY first_seen DESC;
    """)

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


if __name__ == "__main__":

    df = load_history()

    print(df.head(10).to_string(index=False))
    print(f"\nTotal stored incidents: {len(df)}")
