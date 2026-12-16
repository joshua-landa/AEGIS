
import pytest
import requests

from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, MagicMock

from fastapi.testclient import TestClient
from api import app

import system_health as health


# Database connectivity tests

@pytest.mark.parametrize(
    "engine_name, checker",
    [
        ("engine", health.check_database),
        ("reader_engine", health.check_reader_database)
    ]
)
def test_database_healthy(
    monkeypatch,
    engine_name,
    checker
):

    engine = MagicMock()

    monkeypatch.setattr(
        health, engine_name, engine
    )

    assert checker()["status"] == "healthy"


@pytest.mark.parametrize(
    "engine_name, checker",
    [
        ("engine", health.check_database),
        ("reader_engine", health.check_reader_database)
    ]
)
def test_database_unavailable(
    monkeypatch,
    engine_name,
    checker
):

    engine = MagicMock()

    engine.connect.side_effect = ConnectionError(
        "Database unavailable"
    )

    monkeypatch.setattr(
        health, engine_name, engine
    )

    assert checker()["status"] == "unavailable"


# Ollama model availability

@pytest.mark.parametrize(
    "models, expected",
    [
        (
            [{"name": "qwen2.5:7b"}],
            True
        ),
        (
            [{"name": "another-model"}],
            False
        ),
        (
            [],
            False
        )
    ]
)
def test_ai_model_availability(
    monkeypatch,
    models,
    expected
):

    response = Mock()

    response.json.return_value = {
        "models": models
    }

    monkeypatch.setattr(
        health.requests,
        "get",
        Mock(return_value=response)
    )

    result = health.check_ai()

    assert result["model_available"] is expected

    assert result["status"] == (
        "healthy" if expected else "degraded"
    )


def test_ollama_unavailable(monkeypatch):

    monkeypatch.setattr(
        health.requests,
        "get",
        Mock(
            side_effect=requests.ConnectionError(
                "Ollama unavailable"
            )
        )
    )

    result = health.check_ai()

    assert result["status"] == "unavailable"
    assert result["model_available"] is False


# Simulated data freshness

@pytest.fixture
def mock_freshness_database(monkeypatch):

    engine = MagicMock()

    monkeypatch.setattr(
        health,
        "engine",
        engine
    )

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    return connection


def test_fresh_incident_data(
    mock_freshness_database
):

    now = datetime.now(timezone.utc)

    rows = [
        {
            "type": incident_type,
            "last_update": now - timedelta(seconds=30)
        }
        for incident_type in [
            "Earthquake",
            "Weather",
            "Wildfire"
        ]
    ]

    mock_freshness_database.execute.return_value \
        .mappings.return_value \
        .all.return_value = rows

    result = health.check_data_freshness()

    assert result["status"] == "healthy"

    for source in result["sources"].values():

        assert source["status"] == "healthy"
        assert 0 <= source["age_seconds"] <= 900


def test_stale_incident_data(
    mock_freshness_database
):

    now = datetime.now(timezone.utc)

    rows = [
        {
            "type": "Earthquake",
            "last_update": now - timedelta(hours=1)
        },
        {
            "type": "Weather",
            "last_update": now
        },
        {
            "type": "Wildfire",
            "last_update": now
        }
    ]

    mock_freshness_database.execute.return_value \
        .mappings.return_value \
        .all.return_value = rows

    result = health.check_data_freshness()

    assert result["status"] == "degraded"

    assert result["sources"]["Earthquake"][
        "status"
    ] == "stale"

    assert result["sources"]["Weather"][
        "status"
    ] == "healthy"


def test_empty_incident_database(
    mock_freshness_database
):

    mock_freshness_database.execute.return_value \
        .mappings.return_value \
        .all.return_value = []

    result = health.check_data_freshness()

    assert result["status"] == "degraded"

    for source in result["sources"].values():

        assert source["status"] == "unavailable"


def test_missing_update_timestamp(
    mock_freshness_database
):

    mock_freshness_database.execute.return_value \
        .mappings.return_value \
        .all.return_value = [
            {
                "type": "Earthquake",
                "last_update": None
            }
        ]

    result = health.check_data_freshness()

    assert result["sources"]["Earthquake"][
        "status"
    ] == "unavailable"


def test_freshness_query_failure(
    mock_freshness_database
):

    mock_freshness_database.execute.side_effect = (
        RuntimeError("Database query failed")
    )

    result = health.check_data_freshness()

    assert result["status"] == "unavailable"


# Combined system health

@pytest.mark.parametrize(
    "ai_status, expected",
    [
        ("healthy", "healthy"),
        ("degraded", "degraded"),
        ("unavailable", "degraded")
    ]
)
def test_combined_system_health(
    monkeypatch,
    ai_status,
    expected
):

    for checker in [
        "check_database",
        "check_reader_database",
        "check_data_freshness"
    ]:

        monkeypatch.setattr(
            health,
            checker,
            Mock(return_value={
                "status": "healthy"
            })
        )

    monkeypatch.setattr(
        health,
        "check_ai",
        Mock(return_value={
            "status": ai_status
        })
    )

    result = health.get_system_health()

    assert result["application"] == "AEGIS"
    assert result["status"] == expected
    assert "timestamp" in result
    assert len(result["services"]) == 4


# FastAPI monitoring endpoint

def test_system_health_endpoint(monkeypatch):

    simulated_health = {
        "application": "AEGIS",
        "status": "healthy",
        "services": {
            "database": {
                "status": "healthy"
            }
        }
    }

    monkeypatch.setattr(
        "api.get_system_health",
        Mock(return_value=simulated_health)
    )

    app.middleware_stack = None

    with TestClient(app) as client:

        response = client.get("/health/system")

    assert response.status_code == 200

    assert response.json() == simulated_health

