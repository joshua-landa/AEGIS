
import pytest

from fastapi.testclient import TestClient
from api import app


client = TestClient(app)


@pytest.mark.parametrize(
    "header, expected",
    [
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Referrer-Policy", "no-referrer"),
        (
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()"
        ),
        ("Cache-Control", "no-store")
    ]
)
def test_security_headers(header, expected):

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers[header] == expected


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]
)
def test_allowed_origins(origin):

    response = client.get(
        "/",
        headers={"Origin": origin}
    )

    assert response.headers[
        "Access-Control-Allow-Origin"
    ] == origin


def test_unapproved_origin():

    response = client.get(
        "/",
        headers={
            "Origin": "https://example.com"
        }
    )

    assert (
        "Access-Control-Allow-Origin"
        not in response.headers
    )


def test_allowed_preflight():

    response = client.options(
        "/assistant",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"
        }
    )

    assert response.status_code == 200


def test_disallowed_http_method():

    response = client.options(
        "/assistant",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "DELETE"
        }
    )

    assert response.status_code == 400


def test_disallowed_request_header():

    response = client.options(
        "/assistant",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-Unknown-Header"
        }
    )

    assert response.status_code == 400


def test_credentials_not_allowed():

    response = client.get(
        "/",
        headers={
            "Origin": "http://localhost:5173"
        }
    )

    assert (
        "Access-Control-Allow-Credentials"
        not in response.headers
    )


def test_retry_header_exposed():

    response = client.get(
        "/",
        headers={
            "Origin": "http://localhost:5173"
        }
    )

    assert "Retry-After" in response.headers[
        "Access-Control-Expose-Headers"
    ]


def test_security_headers_on_error():

    response = client.get(
        "/nonexistent-endpoint"
    )

    assert response.status_code == 404

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"
