
import os
import requests

from datetime import datetime, timezone
from sqlalchemy import text

from database import engine, reader_engine


def check_database():

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {"status": "healthy"}

    except Exception:

        return {"status": "unavailable"}


def check_reader_database():

    try:

        with reader_engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {"status": "healthy"}

    except Exception:

        return {"status": "unavailable"}


def check_ai():

    url = os.getenv(
        "OLLAMA_URL",
        "http://127.0.0.1:11434"
    )

    try:

        response = requests.get(
            f"{url.rstrip('/')}/api/tags",
            timeout=5
        )

        response.raise_for_status()

        models = response.json().get("models", [])

        available = any(
            model.get("name") == "qwen2.5:7b"
            for model in models
        )

        return {
            "status": (
                "healthy" if available
                else "degraded"
            ),
            "model_available": available
        }

    except Exception:

        return {
            "status": "unavailable",
            "model_available": False
        }


def check_data_freshness():

    try:

        with engine.connect() as connection:

            rows = connection.execute(
                text("""
                    SELECT
                        type,
                        MAX(last_seen) AS last_update
                    FROM incidents
                    GROUP BY type;
                """)
            ).mappings().all()

        sources = {
            "Earthquake": {"status": "unavailable"},
            "Weather": {"status": "unavailable"},
            "Wildfire": {"status": "unavailable"}
        }

        now = datetime.now(timezone.utc)

        for row in rows:

            last_update = row["last_update"]

            if last_update is None:
                continue

            age = max(
                0,
                (now - last_update).total_seconds()
            )

            sources[row["type"]] = {
                "status": (
                    "healthy" if age <= 900
                    else "stale"
                ),
                "last_update": last_update.isoformat(),
                "age_seconds": round(age)
            }

        healthy = all(
            source["status"] == "healthy"
            for source in sources.values()
        )

        return {
            "status": (
                "healthy" if healthy
                else "degraded"
            ),
            "sources": sources
        }

    except Exception:

        return {"status": "unavailable"}


def get_system_health():

    services = {
        "database": check_database(),
        "ai_database": check_reader_database(),
        "ai": check_ai(),
        "data_freshness": check_data_freshness()
    }

    healthy = all(
        service["status"] == "healthy"
        for service in services.values()
    )

    return {
        "application": "AEGIS",
        "status": (
            "healthy" if healthy
            else "degraded"
        ),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "services": services
    }
