
import pytest
import requests

from unittest.mock import Mock, call

import http_client


@pytest.fixture
def mock_http(monkeypatch):

    get = Mock()
    sleep = Mock()

    monkeypatch.setattr(
        http_client.requests, "get", get
    )

    monkeypatch.setattr(
        http_client.time, "sleep", sleep
    )

    return get, sleep


def successful_response():

    response = Mock()
    response.status_code = 200

    return response


def failed_response(status_code):

    response = Mock()
    response.status_code = status_code

    response.raise_for_status.side_effect = (
        requests.HTTPError(
            f"HTTP {status_code}",
            response=response
        )
    )

    return response


def test_successful_request(mock_http):

    get, sleep = mock_http

    response = successful_response()

    get.return_value = response

    result = http_client.resilient_get(
        "https://example.com",
        timeout=15
    )

    assert result is response

    get.assert_called_once_with(
        "https://example.com",
        timeout=15
    )

    sleep.assert_not_called()


@pytest.mark.parametrize(
    "status_code",
    [429, 500, 502, 503, 504]
)
def test_retryable_status(mock_http, status_code):

    get, sleep = mock_http

    get.side_effect = [
        failed_response(status_code),
        successful_response()
    ]

    result = http_client.resilient_get(
        "https://example.com"
    )

    assert result.status_code == 200
    assert get.call_count == 2

    sleep.assert_called_once_with(1)


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 404]
)
def test_nonretryable_status(
    mock_http,
    status_code
):

    get, sleep = mock_http

    get.return_value = failed_response(
        status_code
    )

    with pytest.raises(requests.HTTPError):

        http_client.resilient_get(
            "https://example.com"
        )

    assert get.call_count == 1

    sleep.assert_not_called()


@pytest.mark.parametrize(
    "exception",
    [
        requests.ConnectionError,
        requests.Timeout
    ]
)
def test_connection_recovery(
    mock_http,
    exception
):

    get, sleep = mock_http

    get.side_effect = [
        exception("Temporary failure"),
        successful_response()
    ]

    result = http_client.resilient_get(
        "https://example.com"
    )

    assert result.status_code == 200
    assert get.call_count == 2

    sleep.assert_called_once_with(1)


def test_maximum_attempts(mock_http):

    get, sleep = mock_http

    get.side_effect = requests.Timeout(
        "Persistent failure"
    )

    with pytest.raises(requests.Timeout):

        http_client.resilient_get(
            "https://example.com"
        )

    assert get.call_count == 3

    assert sleep.call_count == 2


def test_exponential_backoff(mock_http):

    get, sleep = mock_http

    get.side_effect = [
        failed_response(503),
        failed_response(503),
        successful_response()
    ]

    result = http_client.resilient_get(
        "https://example.com"
    )

    assert result.status_code == 200

    assert sleep.call_args_list == [
        call(1),
        call(2)
    ]


def test_request_options_preserved(mock_http):

    get, sleep = mock_http

    get.return_value = successful_response()

    http_client.resilient_get(
        "https://example.com",
        timeout=10,
        allow_redirects=False,
        headers={"Accept": "application/json"}
    )

    get.assert_called_once_with(
        "https://example.com",
        timeout=10,
        allow_redirects=False,
        headers={"Accept": "application/json"}
    )


def test_unexpected_request_error(mock_http):

    get, sleep = mock_http

    get.side_effect = requests.RequestException(
        "Unexpected failure"
    )

    with pytest.raises(requests.RequestException):

        http_client.resilient_get(
            "https://example.com"
        )

    assert get.call_count == 1

    sleep.assert_not_called()
