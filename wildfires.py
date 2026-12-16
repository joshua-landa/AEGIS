import requests
import pandas as pd

from http_client import resilient_get

def load_wildfires():

    url = "https://eonet.gsfc.nasa.gov/api/v3/events"

    params = {
        "category": "wildfires",
        "status": "open"
    }

    response = resilient_get(
        url, params=params, timeout=30
    )

    data = response.json()

    records = []

    for event in data["events"]:

        geometries = event.get("geometry", [])

        if not geometries:
            continue

        # Select the latest geographic observation
        geometry = max(
            geometries,
            key=lambda item: item.get("date", "")
        )

        latitude = None
        longitude = None

        if geometry["type"] == "Point":
            coordinates = geometry["coordinates"]

            longitude = coordinates[0]
            latitude = coordinates[1]

        records.append({
            "id": event["id"],
            "title": event["title"],
            "latitude": latitude,
            "longitude": longitude,
            "date": geometry["date"],
            "geometry_type": geometry["type"],
            "magnitude": geometry.get("magnitudeValue"),
            "magnitude_unit": geometry.get("magnitudeUnit"),
            "source": "NASA EONET"
        })

    return pd.DataFrame(records, columns=[
        "id", "title", "latitude", "longitude",
        "date", "geometry_type", "magnitude",
        "magnitude_unit", "source"
    ])


if __name__ == "__main__":

    df = load_wildfires()

    print(df.to_string(index=False))
    print(f"\nTotal wildfire events: {len(df)}")
