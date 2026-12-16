
import pytest

from fastapi.testclient import TestClient
from api import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_rate_limiter():

    from rate_limiter import RateLimitMiddleware

    middleware = app.middleware_stack

    while middleware is not None:

        if isinstance(
            middleware,
            RateLimitMiddleware
        ):

            with middleware.limiter.lock:

                middleware.limiter.requests.clear()

            break

        middleware = getattr(
            middleware, "app", None
        )

    yield


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "AEGIS"
    assert response.json()["status"] == "online"


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_statistics_endpoint():

    response = client.get("/statistics")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] >= 0

    assert data["total"] == (
        data["earthquakes"]
        + data["weather"]
        + data["wildfires"]
    )


def test_incident_retrieval():

    response = client.get("/incidents?limit=10")

    assert response.status_code == 200

    data = response.json()

    assert len(data["incidents"]) <= 10
    assert data["returned"] == len(data["incidents"])


@pytest.mark.parametrize(
    "incident_type",
    ["Earthquake", "Weather", "Wildfire"]
)
def test_incident_filtering(incident_type):

    response = client.get(
        "/incidents",
        params={
            "incident_type": incident_type,
            "limit": 10
        }
    )

    assert response.status_code == 200

    for incident in response.json()["incidents"]:

        assert incident["type"] == incident_type


def test_invalid_incident_type():

    response = client.get(
        "/incidents?incident_type=Invalid"
    )

    assert response.status_code == 422


@pytest.mark.parametrize("limit", [0, -1, 501])
def test_invalid_record_limit(limit):

    response = client.get(
        "/incidents",
        params={"limit": limit}
    )

    assert response.status_code == 422


def test_invalid_offset():

    response = client.get("/incidents?offset=-1")

    assert response.status_code == 422


def test_empty_search_results():

    response = client.get(
        "/incidents",
        params={
            "search": "NonexistentLocationXYZ123"
        }
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["incidents"] == []


def test_geographic_endpoint():

    response = client.get("/incidents/map")

    assert response.status_code == 200

    data = response.json()

    assert data["type"] == "FeatureCollection"
    assert isinstance(data["features"], list)


def test_priority_endpoint():

    response = client.get(
        "/incidents/priority?minimum_score=60&limit=10"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["incidents"]) <= 10

    scores = []

    for incident in data["incidents"]:

        score = incident["priority_score"]

        assert 60 <= score <= 100

        scores.append(score)

    assert scores == sorted(scores, reverse=True)


@pytest.mark.parametrize("score", [-1, 101])
def test_invalid_priority_score(score):

    response = client.get(
        "/incidents/priority",
        params={"minimum_score": score}
    )

    assert response.status_code == 422


def test_historical_analytics():

    response = client.get("/analytics/history")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["history"], list)

    for record in data["history"]:

        assert record["count"] > 0
        assert "date" in record
        assert "type" in record


@pytest.mark.parametrize(
    "question",
    ["", "   ", "a" * 2001]
)
def test_invalid_assistant_question(question):

    response = client.post(
        "/assistant",
        json={"question": question}
    )

    assert response.status_code == 422


def test_assistant_endpoint(monkeypatch):

    def mock_assistant(question, history=None):

        return {
            "answer": "Database analysis successful.",
            "tools_used": [
                "get_incident_statistics"
            ],
            "model": "qwen2.5:7b"
        }

    monkeypatch.setattr(
        "api.ask_assistant",
        mock_assistant
    )

    response = client.post(
        "/assistant",
        json={
            "question": "How many incidents exist?"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "Database analysis successful."
    )

    assert "get_incident_statistics" in (
        data["tools_used"]
    )


def test_assistant_failure_recovery(monkeypatch):

    def failed_assistant(question, history=None):

        raise RuntimeError(
            "Simulated model failure"
        )

    monkeypatch.setattr(
        "api.ask_assistant",
        failed_assistant
    )

    response = client.post(
        "/assistant",
        json={"question": "Analyze incidents"}
    )

    assert response.status_code == 503
