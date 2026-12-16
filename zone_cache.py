import json
import time
import requests

from sqlalchemy import text
from database import engine
from http_client import resilient_get


def create_zone_table():

    query = text("""
        CREATE TABLE IF NOT EXISTS weather_zone_cache (
            zone_url TEXT PRIMARY KEY,
            geometry JSONB,
            fetched_at TIMESTAMPTZ DEFAULT NOW()
        );
    """)

    with engine.begin() as connection:
        connection.execute(query)


def fetch_zone_geometry(url):

    if not url.startswith(
        "https://api.weather.gov/zones/"
    ):
        return None

    headers = {
        "User-Agent": "AEGIS-Educational-Project/0.1",
        "Accept": "application/geo+json"
    }

    response = resilient_get(
        url,
        headers=headers,
        timeout=10,
        allow_redirects=False
    )


    geometry = response.json().get("geometry")

    if isinstance(geometry, dict):

        if geometry.get("type") in [
            "Polygon", "MultiPolygon"
        ]:
            return geometry

    return None


def populate_zone_cache(limit=50):

    create_zone_table()

    query = text("""
        SELECT DISTINCT z.zone_url
        FROM incidents AS i
        CROSS JOIN LATERAL
            jsonb_array_elements_text(
                i.affected_zones
            ) AS z(zone_url)
        LEFT JOIN weather_zone_cache AS c
            ON c.zone_url = z.zone_url
        WHERE i.type = 'Weather'
        AND i.geometry IS NULL
        AND (
            c.zone_url IS NULL
            OR (
                c.geometry IS NULL
                AND c.fetched_at <
                    NOW() - INTERVAL '1 hour'
            )
        )
        ORDER BY z.zone_url
        LIMIT :limit;
    """)

    with engine.connect() as connection:

        urls = connection.execute(
            query,
            {"limit": limit}
        ).scalars().all()

    saved = 0
    failed = 0

    for index, url in enumerate(urls, start=1):

        geometry = None

        try:

            geometry = fetch_zone_geometry(url)

        except (requests.RequestException, ValueError) as error:

            print(f"Request failed: {error}")

        with engine.begin() as connection:

            connection.execute(
                text("""
                    INSERT INTO weather_zone_cache (
                        zone_url,
                        geometry,
                        fetched_at
                    )
                    VALUES (
                        :url,
                        CAST(:geometry AS JSONB),
                        NOW()
                    )
                    ON CONFLICT (zone_url)
                    DO UPDATE SET
                        geometry = EXCLUDED.geometry,
                        fetched_at = NOW();
                """),
                {
                    "url": url,
                    "geometry": (
                        json.dumps(geometry)
                        if geometry is not None
                        else None
                    )
                }
            )

        if geometry is not None:

            saved += 1
            print(f"[{index}/{len(urls)}] Cached: {url}")

        else:

            failed += 1
            print(f"[{index}/{len(urls)}] Unavailable: {url}")

        time.sleep(1)

    print("\nWeather zone synchronization complete.")
    print(f"Boundaries saved: {saved}")
    print(f"Unavailable boundaries: {failed}")


if __name__ == "__main__":

    populate_zone_cache()
