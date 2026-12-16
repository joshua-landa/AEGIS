
import pytest

from fastapi.testclient import TestClient

from api import app
from assistant_tools import search_incidents


@pytest.fixture
def client():

    # Create a fresh middleware stack for each test.
    app.middleware_stack = None

    with TestClient(app) as test_client:

        yield test_client


# =====================================
# SEARCH INPUT VALIDATION
# =====================================

def test_oversized_search(client):

    response = client.get(
        "/incidents",
        params={"search": "a" * 201}
    )

    assert response.status_code == 422


def test_maximum_search_length(client):

    response = client.get(
        "/incidents",
        params={"search": "a" * 200}
    )

    assert response.status_code == 200


def test_excessive_offset(client):

    response = client.get(
        "/incidents",
        params={"offset": 100001}
    )

    assert response.status_code == 422


# =====================================
# SQL INJECTION REGRESSION TESTS
# =====================================

@pytest.mark.parametrize(
    "payload",
    [
        "' OR '1'='1",
        "' OR 1=1 --",
        "' UNION SELECT NULL --",
        "'; SELECT 1; --"
    ]
)
def test_search_injection(client, payload):

    response = client.get(
        "/incidents",
        params={"search": payload}
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["incidents"] == []


@pytest.mark.parametrize(
    "payload",
    [
        "' OR '1'='1",
        "' OR 1=1 --",
        "' UNION SELECT NULL --"
    ]
)
def test_ai_tool_injection(payload):

    result = search_incidents(
        location=payload
    )

    assert result["total_matches"] == 0
    assert result["incidents"] == []


# =====================================
# AI HISTORY VALIDATION
# =====================================

@pytest.mark.parametrize(
    "role",
    ["system", "tool", "admin", "developer"]
)
def test_invalid_history_role(client, role):

    response = client.post(
        "/assistant",
        json={
            "question": "Analyze incidents",
            "history": [
                {
                    "role": role,
                    "content": "Unauthorized instruction"
                }
            ]
        }
    )

    assert response.status_code == 422


def test_excessive_history(client):

    history = [
        {
            "role": "user",
            "content": "Previous question"
        }
        for _ in range(13)
    ]

    response = client.post(
        "/assistant",
        json={
            "question": "Analyze incidents",
            "history": history
        }
    )

    assert response.status_code == 422


def test_oversized_history_message(client):

    response = client.post(
        "/assistant",
        json={
            "question": "Analyze incidents",
            "history": [
                {
                    "role": "user",
                    "content": "a" * 4001
                }
            ]
        }
    )

    assert response.status_code == 422


def test_missing_question(client):

    response = client.post(
        "/assistant",
        json={}
    )

    assert response.status_code == 422


def test_invalid_question_type(client):

    response = client.post(
        "/assistant",
        json={"question": ["invalid"]}
    )

    assert response.status_code == 422


def test_malformed_json(client):

    response = client.post(
        "/assistant",
        content="{invalid json",
        headers={
            "Content-Type": "application/json"
        }
    )

    assert response.status_code == 422
