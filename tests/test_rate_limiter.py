
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

import rate_limiter

from rate_limiter import (
    RateLimiter,
    RateLimitMiddleware
)


# Simulated clock

@pytest.fixture
def clock(monkeypatch):

    current = {"time": 0}

    monkeypatch.setattr(
        rate_limiter.time,
        "monotonic",
        lambda: current["time"]
    )

    return current


# =====================================
# RATE LIMITER UNIT TESTS
# =====================================

def test_request_allowed():

    limiter = RateLimiter()

    assert limiter.check("client", 5) == (True, 0)


def test_limit_enforced(clock):

    limiter = RateLimiter()

    for _ in range(5):

        assert limiter.check(
            "client", 5
        )[0] is True

    allowed, retry_after = limiter.check(
        "client", 5
    )

    assert allowed is False
    assert retry_after == 60


def test_window_expiration(clock):

    limiter = RateLimiter()

    for _ in range(5):

        limiter.check("client", 5)

    clock["time"] = 60

    assert limiter.check(
        "client", 5
    ) == (True, 0)


def test_retry_after_calculation(clock):

    limiter = RateLimiter()

    limiter.check("client", 1)

    clock["time"] = 45

    allowed, retry_after = limiter.check(
        "client", 1
    )

    assert allowed is False
    assert retry_after == 15


def test_independent_clients():

    limiter = RateLimiter()

    limiter.check("client-a", 1)

    assert limiter.check(
        "client-a", 1
    )[0] is False

    assert limiter.check(
        "client-b", 1
    )[0] is True


def test_independent_categories():

    limiter = RateLimiter()

    limiter.check(
        ("client", "assistant"), 1
    )

    assert limiter.check(
        ("client", "assistant"), 1
    )[0] is False

    assert limiter.check(
        ("client", "general"), 1
    )[0] is True


def test_expired_client_cleanup(clock):

    limiter = RateLimiter()

    limiter.check("old-client", 5)

    clock["time"] = 61

    limiter.check("new-client", 5)

    assert "old-client" not in limiter.requests
    assert "new-client" in limiter.requests


def test_blocked_requests_not_recorded(clock):

    limiter = RateLimiter()

    limiter.check("client", 1)

    for _ in range(10):

        limiter.check("client", 1)

    assert len(
        limiter.requests["client"]
    ) == 1


# =====================================
# ISOLATED TEST API
# =====================================

@pytest.fixture
def client():

    app = FastAPI()

    app.add_middleware(
        RateLimitMiddleware
    )

    @app.get("/")
    def root():
        return {"status": "online"}

    @app.get("/health")
    def health():
        return {"status": "healthy"}

    @app.post("/assistant")
    def assistant():
        return {"answer": "Test response"}

    @app.get("/incidents/map")
    def map_data():
        return {"features": []}

    @app.options("/")
    def preflight():
        return {"status": "allowed"}

    with TestClient(app) as test_client:

        yield test_client


# =====================================
# HTTP MIDDLEWARE TESTS
# =====================================

def test_assistant_rate_limit(client):

    for _ in range(5):

        response = client.post("/assistant")

        assert response.status_code == 200

    response = client.post("/assistant")

    assert response.status_code == 429


def test_map_rate_limit(client):

    for _ in range(30):

        response = client.get("/incidents/map")

        assert response.status_code == 200

    response = client.get("/incidents/map")

    assert response.status_code == 429


def test_general_rate_limit(client):

    for _ in range(120):

        response = client.get("/")

        assert response.status_code == 200

    response = client.get("/")

    assert response.status_code == 429


def test_retry_after_header(client):

    for _ in range(5):

        client.post("/assistant")

    response = client.post("/assistant")

    assert response.status_code == 429
    assert "Retry-After" in response.headers

    retry_after = int(
        response.headers["Retry-After"]
    )

    assert 1 <= retry_after <= 60

    assert response.json()["retry_after"] == (
        retry_after
    )


def test_health_endpoint_exempt(client):

    for _ in range(130):

        response = client.get("/health")

        assert response.status_code == 200


def test_preflight_exempt(client):

    for _ in range(130):

        response = client.options("/")

        assert response.status_code == 200


def test_endpoint_categories_isolated(client):

    for _ in range(5):

        client.post("/assistant")

    assert client.post(
        "/assistant"
    ).status_code == 429

    assert client.get("/").status_code == 200

    assert client.get(
        "/incidents/map"
    ).status_code == 200

    assert client.get(
        "/health"
    ).status_code == 200
