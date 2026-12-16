
import os
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

import pandas as pd

from incident_storage import save_incidents


def seed_database():

    if (
        os.getenv("GITHUB_ACTIONS") != "true"
        or os.getenv("DB_NAME") != "aegis_test"
    ):
        raise RuntimeError(
            "CI seed script requires an isolated test database."
        )

    now = pd.Timestamp.now(tz="UTC")

    records = [
        {
            "incident_key": "CI:EARTHQUAKE:001",
            "type": "Earthquake",
            "title": "Simulated Earthquake",
            "location": "Los Angeles, CA",
            "latitude": 34.05,
            "longitude": -118.24,
            "severity": "Unclassified",
            "magnitude": 6.5,
            "magnitude_unit": "Earthquake magnitude",
            "timestamp": now,
            "source": "USGS"
        },
        {
            "incident_key": "CI:EARTHQUAKE:002",
            "type": "Earthquake",
            "title": "Simulated Earthquake",
            "location": "California",
            "latitude": 37.77,
            "longitude": -122.42,
            "severity": "Unclassified",
            "magnitude": 4.2,
            "magnitude_unit": "Earthquake magnitude",
            "timestamp": now,
            "source": "USGS"
        },
        {
            "incident_key": "CI:WEATHER:001",
            "type": "Weather",
            "title": "Simulated Flood Warning",
            "location": "Florida",
            "severity": "Severe",
            "timestamp": now,
            "source": "NWS",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [-81, 27],
                    [-80, 27],
                    [-80, 28],
                    [-81, 28],
                    [-81, 27]
                ]]
            },
            "affected_zones": []
        },
        {
            "incident_key": "CI:WILDFIRE:001",
            "type": "Wildfire",
            "title": "Simulated Wildfire",
            "location": "California",
            "latitude": 34.2,
            "longitude": -118.5,
            "severity": "Unclassified",
            "magnitude": 500,
            "magnitude_unit": "acres",
            "timestamp": now,
            "source": "NASA EONET"
        }
    ]

    count = save_incidents(
        pd.DataFrame(records)
    )

    print(f"Seeded {count} simulated incidents.")


if __name__ == "__main__":
    seed_database()
