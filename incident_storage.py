
import json
import pandas as pd

from sqlalchemy import text
from database import engine, create_tables
from incidents import load_incidents


def clean_value(value):

    if isinstance(value, (dict, list)):
        return json.dumps(value)

    if pd.isna(value):
        return None

    return value


def save_incidents(df):

    query = text("""
        INSERT INTO incidents (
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
            geometry,
            affected_zones
        )
        VALUES (
            :incident_key,
            :type,
            :title,
            :location,
            :latitude,
            :longitude,
            :severity,
            :magnitude,
            :magnitude_unit,
            :timestamp,
            :source,
            CAST(:geometry AS JSONB),
            CAST(:affected_zones AS JSONB)
        )
        ON CONFLICT (incident_key)
        DO UPDATE SET
            title = EXCLUDED.title,
            location = EXCLUDED.location,
            latitude = EXCLUDED.latitude,
            longitude = EXCLUDED.longitude,
            severity = EXCLUDED.severity,
            magnitude = EXCLUDED.magnitude,
            magnitude_unit = EXCLUDED.magnitude_unit,
            timestamp = EXCLUDED.timestamp,
            geometry = EXCLUDED.geometry,
            affected_zones = EXCLUDED.affected_zones,
            last_seen = NOW();
    """)

    records = []

    for _, row in df.iterrows():

        record = {
            column: clean_value(row.get(column))
            for column in [
                "incident_key",
                "type",
                "title",
                "location",
                "latitude",
                "longitude",
                "severity",
                "magnitude",
                "magnitude_unit",
                "timestamp",
                "source",
                "geometry",
                "affected_zones"
            ]
        }

        records.append(record)

    if not records:
        return 0

    with engine.begin() as connection:
        connection.execute(query, records)

    return len(records)


if __name__ == "__main__":

    create_tables()

    df, errors = load_incidents()

    saved = save_incidents(df)

    print(f"Processed {saved} incident records.")

    if errors:
        print("Data source errors:", errors)
