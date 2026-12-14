
import requests
import pandas as pd

def load_earthquakes():
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"

    response = requests.get(url, timeout=15)
    response.raise_for_status()
    data = response.json()

    records = []

    for earthquake in data["features"]:
        properties = earthquake["properties"]
        coordinates = earthquake["geometry"]["coordinates"]

        records.append({
            "location": properties["place"],
            "magnitude": properties["mag"],
            "latitude": coordinates[1],
            "longitude": coordinates[0],
            "depth_km": coordinates[2],
            "time": properties["time"],
            "id": earthquake["id"],
        })

    return pd.DataFrame(records)

if __name__ == "__main__":
    df = load_earthquakes()
    print(df)
