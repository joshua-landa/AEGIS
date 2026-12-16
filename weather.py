
import requests
import pandas as pd

from http_client import resilient_get

def load_weather():
    url = "https://api.weather.gov/alerts/active"

    headers = {
        "User-Agent": "AEGIS-Educational-Project/0.1",
        "Accept": "application/geo+json"
    }

    response = resilient_get(
        url, headers=headers, timeout=30
    )

    data = response.json()

    records = []

    for alert in data["features"]:
        properties = alert["properties"]

        records.append({
            "event": properties["event"],
            "location": properties["areaDesc"],
            "severity": properties["severity"],
            "urgency": properties["urgency"],
            "certainty": properties["certainty"],
            "headline": properties["headline"],
            "description": properties["description"],
            "start_time": properties["onset"],
            "end_time": properties["expires"],
            "source": "NWS",
            "geometry": alert.get("geometry"),
            "affected_zones": properties.get("affectedZones", []),
            "id": alert["id"],
        })

    return pd.DataFrame(records)

if __name__ == "__main__":
    df = load_weather()
    print(df)
    print(f"Total weather alerts: {len(df)}")
