
from sqlalchemy import text
from database import reader_engine as engine
from location_search import get_state_pattern


def get_incident_statistics() -> dict:
    """
    Retrieve total stored incident counts by disaster type.
    """

    query = text("""
        SELECT type, COUNT(*) AS count
        FROM incidents
        GROUP BY type;
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query
        ).mappings().all()

    counts = {
        row["type"]: row["count"]
        for row in rows
    }

    return {
    "scope": "All stored incident records, not exclusively active emergencies",
    "total": sum(counts.values()),
    "earthquakes": counts.get("Earthquake", 0),
    "weather": counts.get("Weather", 0),
    "wildfires": counts.get("Wildfire", 0)
}


def search_incidents(
    location: str = "",
    incident_type: str = "",
    limit: int = 10
) -> dict:
    """
    Search stored incidents by location and disaster type.

    Args:
        location: City, state, country or location.
        incident_type: Earthquake, Weather or Wildfire.
        limit: Maximum number of records to return.
    """

    conditions = []
    params = {}

    limit = max(1, min(int(limit), 50))

    if incident_type:
        if incident_type not in [
            "Earthquake", "Weather", "Wildfire"
        ]:
            return {"error": "Invalid incident type"}

        conditions.append("type = :incident_type")
        params["incident_type"] = incident_type

    if location.strip():

        pattern = get_state_pattern(location)

        if pattern:
            conditions.append(
                "location ~* :pattern"
            )

            params["pattern"] = pattern

        else:
            conditions.append("""
                STRPOS(
                    LOWER(location),
                    LOWER(:location)
                ) > 0
            """)

            params["location"] = location.strip()

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(
            conditions
        )

    count_query = text(f"""
        SELECT COUNT(*)
        FROM incidents
        {where_clause};
    """)

    query = text(f"""
        SELECT
            type,
            title,
            location,
            severity,
            magnitude,
            magnitude_unit,
            timestamp,
            source
        FROM incidents
        {where_clause}
        ORDER BY timestamp DESC NULLS LAST,
                 incident_key
        LIMIT :limit;
    """)

    with engine.connect() as connection:

        total = connection.execute(
            count_query, params
        ).scalar()

        rows = connection.execute(
            query,
            {**params, "limit": limit}
        ).mappings().all()

    return {
    "scope": "All matching stored records, without a date filter",
    "location_filter": location,
    "incident_type_filter": incident_type or "All",
    "total_matches": total,
    "returned": len(rows),
    "sample_only": len(rows) < total,
    "incidents": [
        dict(row) for row in rows
    ]
}


def get_strongest_earthquakes(
    limit: int = 5
) -> dict:
    """
    Retrieve the strongest earthquakes in stored records.

    Args:
        limit: Number of earthquakes to return.
    """

    limit = max(1, min(int(limit), 20))

    query = text("""
        SELECT
            title,
            location,
            magnitude,
            magnitude_unit,
            timestamp,
            source
        FROM incidents
        WHERE type = 'Earthquake'
        AND magnitude IS NOT NULL
        ORDER BY magnitude DESC, timestamp DESC
        LIMIT :limit;
    """)

    with engine.connect() as connection:

        rows = connection.execute(
            query,
            {"limit": limit}
        ).mappings().all()

    return {
    "scope": "Strongest earthquakes among all stored records",
    "returned": len(rows),
    "earthquakes": [
        dict(row) for row in rows
    ]
}


def get_regional_statistics(location: str) -> dict:
    """
    Retrieve incident counts by type for a specific region.

    Args:
        location: City, state, or country name.
    """

    location = location.strip()

    if not location:
        return {"error": "A location is required"}

    pattern = get_state_pattern(location)

    if pattern:

        condition = "location ~* :pattern"
        params = {"pattern": pattern}

    else:

        condition = """
            STRPOS(
                LOWER(location),
                LOWER(:location)
            ) > 0
        """

        params = {"location": location}

    query = text(f"""
        SELECT type, COUNT(*) AS count
        FROM incidents
        WHERE {condition}
        GROUP BY type;
    """)

    with engine.connect() as connection:

        rows = connection.execute(
            query, params
        ).mappings().all()

    counts = {
        row["type"]: row["count"]
        for row in rows
    }

    return {
        "location": location,
        "total": sum(counts.values()),
        "earthquakes": counts.get("Earthquake", 0),
        "weather": counts.get("Weather", 0),
        "wildfires": counts.get("Wildfire", 0)
    }


def get_severe_weather(limit: int = 10) -> dict:
    """
    Retrieve stored severe and extreme weather alerts.

    Args:
        limit: Maximum number of alerts to return.
    """

    limit = max(1, min(int(limit), 30))

    query = text("""
        SELECT
            title,
            location,
            severity,
            timestamp,
            source
        FROM incidents
        WHERE type = 'Weather'
        AND LOWER(severity) IN (
            'extreme', 'severe'
        )
        ORDER BY
            CASE LOWER(severity)
                WHEN 'extreme' THEN 1
                WHEN 'severe' THEN 2
                ELSE 3
            END,
            timestamp DESC NULLS LAST
        LIMIT :limit;
    """)

    with engine.connect() as connection:

        rows = connection.execute(
            query,
            {"limit": limit}
        ).mappings().all()

    return {
        "returned": len(rows),
        "scope": "Stored historical weather alerts",
        "alerts": [dict(row) for row in rows]
    }




if __name__ == "__main__":

    print("\nGLOBAL STATISTICS")
    print(get_incident_statistics())

    print("\nCALIFORNIA EARTHQUAKES")
    print(search_incidents(
        location="California",
        incident_type="Earthquake",
        limit=3
    ))

    print("\nSTRONGEST EARTHQUAKES")
    print(get_strongest_earthquakes(limit=3))
