
import pandas as pd
import requests

from earthquakes import load_earthquakes
from weather import load_weather
from wildfires import load_wildfires


COLUMNS = [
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
    "geometry"
]


# Normalize earthquake data
def normalize_earthquakes(df):

    records = pd.DataFrame({
        "incident_key": "USGS:" + df["id"].astype(str),
        "type": "Earthquake",
        "title": "Earthquake",
        "location": df["location"],
        "latitude": df["latitude"],
        "longitude": df["longitude"],
        "severity": "Unclassified",
        "magnitude": df["magnitude"],
        "magnitude_unit": "Earthquake magnitude",
        "timestamp": pd.to_datetime(
            df["time"], unit="ms",
            utc=True, errors="coerce"
        ),
        "source": "USGS",
    })

    return records


# Normalize weather data
def normalize_weather(df):

    records = pd.DataFrame({
        "incident_key": "NWS:" + df["id"].astype(str),
        "type": "Weather",
        "title": df["event"],
        "location": df["location"],
        "latitude": None,
        "longitude": None,
        "severity": df["severity"],
        "magnitude": None,
        "magnitude_unit": None,
        "timestamp": pd.to_datetime(
            df["start_time"],
            utc=True, errors="coerce"
        ),
        "source": "NWS",
        "geometry": df["geometry"],
        "affected_zones": df["affected_zones"],
    })

    return records


# Normalize wildfire data
def normalize_wildfires(df):

    records = pd.DataFrame({
        "incident_key": "NASA:" + df["id"].astype(str),
        "type": "Wildfire",
        "title": df["title"],
        "location": df["title"],
        "latitude": df["latitude"],
        "longitude": df["longitude"],
        "severity": "Unclassified",
        "magnitude": df["magnitude"],
        "magnitude_unit": df["magnitude_unit"],
        "timestamp": pd.to_datetime(
            df["date"],
            utc=True, errors="coerce"
        ),
        "source": "NASA EONET",
    })

    return records


# Combine all data sources
def load_incidents():

    datasets = []
    errors = {}

    sources = [
        ("USGS", load_earthquakes, normalize_earthquakes),
        ("NWS", load_weather, normalize_weather),
        ("NASA", load_wildfires, normalize_wildfires)
    ]

    for name, loader, normalizer in sources:

        try:
            df = loader()

            if not df.empty:
                datasets.append(normalizer(df))

        except (requests.RequestException, KeyError, ValueError) as error:
            errors[name] = str(error)

    if not datasets:
        return pd.DataFrame(columns=COLUMNS), errors

    combined = pd.concat(
        datasets,
        ignore_index=True
    )

    combined = combined.sort_values(
        "timestamp",
        ascending=False
    ).reset_index(drop=True)

    return combined, errors


# Test the integration layer
if __name__ == "__main__":

    df, errors = load_incidents()

    print(df.head(15).to_string(index=False))

    print("\nIncidents by type:")
    print(df["type"].value_counts())

    print(f"\nTotal records: {len(df)}")

    if errors:
        print("\nData source errors:")
        print(errors)
