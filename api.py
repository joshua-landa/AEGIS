import math
import logging
import json

from threading import BoundedSemaphore
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import Response
from map_cache import get_cached_map, set_cached_map
from geometry_utils import simplify_geometry
from system_health import get_system_health
from logging_config import configure_logging
from security import SecurityHeadersMiddleware
from rate_limiter import RateLimitMiddleware
from pydantic import BaseModel, Field
from assistant import ask_assistant
from location_search import get_state_pattern
from fastapi.middleware.cors import CORSMiddleware
from priority import calculate_priority, get_priority_level
from fastapi import Query
from typing import Literal
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database import engine

configure_logging()

app = FastAPI(
    title="AEGIS Intelligence API",
    description="Emergency Response Intelligence System",
    version="1.0.0"
)

app.add_middleware(RateLimitMiddleware)

app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,
    compresslevel=5
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"]
)

app.add_middleware(SecurityHeadersMiddleware)

@app.get("/")
def root():

    return {
        "application": "AEGIS",
        "version": "1.0.0",
        "status": "online"
    }


@app.get("/health")
def health_check():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "api": "online",
            "database": "connected"
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

@app.get("/health/system")
def system_health():

    return get_system_health()

@app.get("/statistics")
def get_statistics():

    query = text("""
        SELECT type, COUNT(*) AS count
        FROM incidents
        GROUP BY type;
    """)

    try:
        with engine.connect() as connection:

            results = connection.execute(
                query
            ).mappings().all()

        counts = {
            row["type"]: row["count"]
            for row in results
        }

        return {
            "total": sum(counts.values()),
            "earthquakes": counts.get("Earthquake", 0),
            "weather": counts.get("Weather", 0),
            "wildfires": counts.get("Wildfire", 0)
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve statistics"
        )

@app.get("/incidents")
def get_incidents(

    incident_type: Literal[
        "Earthquake", "Weather", "Wildfire"
    ] | None = None,

    search: str = Query("", max_length=200),

    limit: int = Query(50, ge=1, le=500),

    offset: int = Query(0, ge=0, le=100000)
):

    conditions = []
    params = {}

    # Filter by incident type
    if incident_type:
        conditions.append("type = :incident_type")
        params["incident_type"] = incident_type

    
    # Intelligent location and incident search
    search = search.strip()

    if search:

        state_pattern = get_state_pattern(search)

        if state_pattern:

            conditions.append(
                "location ~* :state_pattern"
            )

            params["state_pattern"] = state_pattern

        else:

            conditions.append("""
                (
                    STRPOS(
                        LOWER(location),
                        LOWER(:search)
                    ) > 0
                    OR
                    STRPOS(
                        LOWER(title),
                        LOWER(:search)
                    ) > 0
                )
            """)

            params["search"] = search

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # Count matching incidents
    count_query = text(f"""
        SELECT COUNT(*)
        FROM incidents
        {where_clause};
    """)

    # Retrieve incident records
    query = text(f"""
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
        {where_clause}
        ORDER BY timestamp DESC NULLS LAST, incident_key
        LIMIT :limit OFFSET :offset;
    """)

    try:

        with engine.connect() as connection:

            total = connection.execute(
                count_query, params
            ).scalar()

            results = connection.execute(
                query,
                {
                    **params,
                    "limit": limit,
                    "offset": offset
                }
            ).mappings().all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "returned": len(results),
            "incidents": [
                dict(row) for row in results
            ]
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve incidents"
        )


@app.get("/incidents/map")
def get_map_data(
    incident_type: Literal[
        "Earthquake", "Weather", "Wildfire"
    ] | None = None
):

    cache_key = incident_type or "all"

    cached = get_cached_map(cache_key)

    if cached is not None:

        return Response(
            content=cached,
            media_type="application/json",
            headers={"X-Cache": "HIT"}
        )

    params = {}
    where_clause = ""

    if incident_type:
        where_clause = "WHERE type = :incident_type"
        params["incident_type"] = incident_type


    query = text(f"""
        SELECT
            incident_key,
            type,
            title,
            location,
            latitude,
            longitude,
            geometry,
            affected_zones,
            severity,
            magnitude,
            source
        FROM incidents
        {where_clause};
    """)


    cache_query = text("""
        SELECT zone_url, geometry
        FROM weather_zone_cache
        WHERE geometry IS NOT NULL;
    """)

    try:
        
        with engine.connect() as connection:

            results = connection.execute(
                query,
                params
            ).mappings().all()

            cached_zones = []

            if incident_type in (None, "Weather"):

                cached_zones = connection.execute(
                    cache_query
                ).mappings().all()

        zone_lookup = {
            row["zone_url"]: simplify_geometry(
                row["geometry"]
            )
            for row in cached_zones
        }

        features = []

        for row in results:

            geometries = []
            geometry = row["geometry"]

            # Use original incident geometry
            if isinstance(geometry, dict):

                if geometry.get("type") in [
                    "Polygon", "MultiPolygon", "Point"
                ]:
                    geometries.append(
                        simplify_geometry(geometry)
                    )

            # Recover missing weather boundaries
            if not geometries and row["type"] == "Weather":

                zones = row["affected_zones"]

                if isinstance(zones, list):

                    for url in dict.fromkeys(zones):

                        cached = zone_lookup.get(url)

                        if isinstance(cached, dict):

                            if cached.get("type") in [
                                "Polygon", "MultiPolygon"
                            ]:
                                geometries.append(cached)

            # Fall back to latitude and longitude
            if not geometries:

                lat = row["latitude"]
                lon = row["longitude"]

                if lat is not None and lon is not None:

                    if (
                        -90 <= lat <= 90
                        and -180 <= lon <= 180
                    ):

                        geometries.append({
                            "type": "Point",
                            "coordinates": [lon, lat]
                        })

            magnitude = row["magnitude"]

            if magnitude is not None:
                if not math.isfinite(magnitude):
                    magnitude = None

            for geometry in geometries:

                features.append({
                    "type": "Feature",
                    "geometry": geometry,
                    "properties": {
                        "incident_key": row["incident_key"],
                        "type": row["type"],
                        "title": row["title"],
                        "location": row["location"],
                        "severity": row["severity"],
                        "magnitude": magnitude,
                        "source": row["source"]
                    }
                })

        
        result = {
            "type": "FeatureCollection",
            "features": features
        }

        payload = json.dumps(
            result,
            separators=(",", ":"),
            allow_nan=False
        ).encode("utf-8")

        set_cached_map(cache_key, payload)

        return Response(
            content=payload,
            media_type="application/json",
            headers={"X-Cache": "MISS"}
        )

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve geographic data"
        )


@app.get("/incidents/priority")
def get_priority_incidents(

    limit: int = Query(20, ge=1, le=100),

    minimum_score: int = Query(60, ge=0, le=100)

):

    query = text("""
        SELECT
            incident_key,
            type,
            title,
            location,
            severity,
            magnitude,
            timestamp,
            source
        FROM incidents
        WHERE type IN ('Earthquake', 'Weather')
        ORDER BY timestamp DESC NULLS LAST;
    """)

    try:

        with engine.connect() as connection:
            results = connection.execute(
                query
            ).mappings().all()

        ranked = []

        for row in results:

            incident = dict(row)

            magnitude = incident["magnitude"]

            if magnitude is not None:
                if not math.isfinite(magnitude):
                    incident["magnitude"] = None

            score = calculate_priority(incident)

            if score is None:
                continue

            if score < minimum_score:
                continue

            incident["priority_score"] = score

            incident["priority_level"] = (
                get_priority_level(score)
            )

            ranked.append(incident)

        ranked.sort(
            key=lambda incident: incident["priority_score"],
            reverse=True
        )

        return {
            "total": len(ranked),
            "returned": min(limit, len(ranked)),
            "incidents": ranked[:limit]
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve priority incidents"
        )


@app.get("/analytics/history")
def get_historical_analytics():

    query = text("""
        SELECT
            (first_seen AT TIME ZONE 'UTC')::date AS date,
            type,
            COUNT(*) AS count
        FROM incidents
        GROUP BY date, type
        ORDER BY date, type;
    """)

    try:

        with engine.connect() as connection:
            results = connection.execute(
                query
            ).mappings().all()

        return {
            "history": [
                dict(row) for row in results
            ]
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve historical analytics"
        )

# Allow only one active AI request per API process
assistant_slots = BoundedSemaphore(value=1)

class ConversationMessage(BaseModel):

    role: str = Field(
        pattern="^(user|assistant)$"
    )

    content: str = Field(
        min_length=1,
        max_length=4000
    )


class AssistantRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    history: list[ConversationMessage] = Field(
        default_factory=list,
        max_length=12
    )



@app.post("/assistant")
def assistant_endpoint(request: AssistantRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty"
        )

    # Reject simultaneous assistant requests
    if not assistant_slots.acquire(blocking=False):

        raise HTTPException(
            status_code=429,
            detail=(
                "AEGIS is currently processing another "
                "request. Please try again shortly."
            ),
            headers={"Retry-After": "10"}
        )

    try:

        result = ask_assistant(
            question,
            history=[
                message.model_dump()
                for message in request.history
            ]
        )

        return {
            "question": question,
            "answer": result["answer"],
            "tools_used": result["tools_used"],
            "model": result["model"]
        }

    except Exception:

        logging.exception(
            "Assistant request failed"
        )

        raise HTTPException(
            status_code=503,
            detail="AI assistant is currently unavailable"
        )

    finally:

        assistant_slots.release()

