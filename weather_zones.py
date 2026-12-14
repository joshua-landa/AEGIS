
import requests
import streamlit as st


@st.cache_data(ttl=86400, persist="disk")
def load_zone_geometry(url):

    if not url.startswith("https://api.weather.gov/zones/"):
        return None

    headers = {
        "User-Agent": "AEGIS-Educational-Project/0.1",
        "Accept": "application/geo+json"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=5
    )

    response.raise_for_status()

    return response.json().get("geometry")


def get_weather_geometries(
    alert,
    include_zones=False,
    zone_budget=None
):

    geometry = alert.get("geometry")

    if isinstance(geometry, dict):
        if geometry.get("type") in [
            "Polygon", "MultiPolygon"
        ]:
            return [geometry]

    if not include_zones:
        return []

    zones = alert.get("affected_zones")

    if not isinstance(zones, list):
        return []

    geometries = []

    for url in zones:

        if url not in zone_budget:

            if len(zone_budget) >= 20:
                continue

            try:
                zone_budget[url] = load_zone_geometry(url)

            except (requests.RequestException, ValueError):
                zone_budget[url] = None

        zone_geometry = zone_budget[url]

        if isinstance(zone_geometry, dict):
            if zone_geometry.get("type") in [
                "Polygon", "MultiPolygon"
            ]:
                geometries.append(zone_geometry)

    return geometries
