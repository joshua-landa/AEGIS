
import json
import pytest
import requests

from types import SimpleNamespace
from unittest.mock import Mock, MagicMock

import zone_cache


ZONE_URL = (
    "https://api.weather.gov/zones/forecast/CAZ001"
)


@pytest.fixture
def polygon():

    return {
        "type": "Polygon",
        "coordinates": [[
            [-118, 34],
            [-117, 34],
            [-117, 35],
            [-118, 34]
        ]]
    }


# =====================================
# WEATHER ZONE TABLE
# =====================================

def test_create_zone_table(monkeypatch):

    engine = MagicMock()

    monkeypatch.setattr(
        zone_cache, "engine", engine
    )

    zone_cache.create_zone_table()

    connection = (
        engine.begin.return_value
        .__enter__.return_value
    )

    connection.execute.assert_called_once()

    query = str(
        connection.execute.call_args.args[0]
    )

    assert "CREATE TABLE IF NOT EXISTS" in query
    assert "weather_zone_cache" in query
    assert "JSONB" in query


# =====================================
# URL VALIDATION
# =====================================

def test_unapproved_zone_url(monkeypatch):

    get = Mock()

    monkeypatch.setattr(
        zone_cache.requests, "get", get
    )

    result = zone_cache.fetch_zone_geometry(
        "https://example.com/invalid"
    )

    assert result is None

    get.assert_not_called()


# =====================================
# GEOMETRY RETRIEVAL
# =====================================

@pytest.mark.parametrize(
    "geometry_type",
    ["Polygon", "MultiPolygon"]
)
def test_valid_geometry(
    monkeypatch,
    polygon,
    geometry_type
):

    if geometry_type == "MultiPolygon":

        polygon["coordinates"] = [
            polygon["coordinates"]
        ]

    polygon["type"] = geometry_type

    response = Mock()

    response.json.return_value = {
        "geometry": polygon
    }

    get = Mock(return_value=response)

    monkeypatch.setattr(
        zone_cache.requests, "get", get
    )

    result = zone_cache.fetch_zone_geometry(
        ZONE_URL
    )

    assert result == polygon

    response.raise_for_status.assert_called_once()

    assert get.call_args.kwargs[
        "allow_redirects"
    ] is False

    assert get.call_args.kwargs["timeout"] == 10


@pytest.mark.parametrize(
    "geometry",
    [
        None,
        "invalid",
        {},
        {
            "type": "Point",
            "coordinates": [-118, 34]
        }
    ]
)
def test_invalid_geometry(
    monkeypatch,
    geometry
):

    response = Mock()

    response.json.return_value = {
        "geometry": geometry
    }

    monkeypatch.setattr(
        zone_cache.requests,
        "get",
        Mock(return_value=response)
    )

    assert zone_cache.fetch_zone_geometry(
        ZONE_URL
    ) is None


def test_zone_http_failure(monkeypatch):

    response = Mock()

    response.raise_for_status.side_effect = (
        requests.HTTPError("Zone unavailable")
    )

    monkeypatch.setattr(
        zone_cache.requests,
        "get",
        Mock(return_value=response)
    )

    with pytest.raises(requests.HTTPError):

        zone_cache.fetch_zone_geometry(
            ZONE_URL
        )


# =====================================
# MOCKED CACHE DATABASE
# =====================================

@pytest.fixture
def mock_database(monkeypatch):

    engine = MagicMock()

    monkeypatch.setattr(
        zone_cache, "engine", engine
    )

    create_table = Mock()

    monkeypatch.setattr(
        zone_cache,
        "create_zone_table",
        create_table
    )

    sleep = Mock()

    monkeypatch.setattr(
        zone_cache,
        "time",
        SimpleNamespace(sleep=sleep)
    )

    reader = (
        engine.connect.return_value
        .__enter__.return_value
    )

    writer = (
        engine.begin.return_value
        .__enter__.return_value
    )

    return reader, writer, create_table, sleep


# =====================================
# CACHE POPULATION
# =====================================

def test_populate_zone_cache(
    monkeypatch,
    mock_database,
    polygon,
    capsys
):

    reader, writer, create_table, sleep = (
        mock_database
    )

    urls = [
        ZONE_URL,
        "https://api.weather.gov/zones/forecast/CAZ002",
        "https://api.weather.gov/zones/forecast/CAZ003"
    ]

    reader.execute.return_value \
        .scalars.return_value \
        .all.return_value = urls

    fetch = Mock(side_effect=[
        polygon,
        None,
        requests.ConnectionError(
            "Simulated request failure"
        )
    ])

    monkeypatch.setattr(
        zone_cache,
        "fetch_zone_geometry",
        fetch
    )

    zone_cache.populate_zone_cache(limit=3)

    create_table.assert_called_once()

    assert reader.execute.call_args.args[1] == {
        "limit": 3
    }

    assert fetch.call_count == 3
    assert writer.execute.call_count == 3
    assert sleep.call_count == 3

    writes = writer.execute.call_args_list

    first_record = writes[0].args[1]

    assert first_record["url"] == urls[0]

    assert json.loads(
        first_record["geometry"]
    ) == polygon

    assert writes[1].args[1]["geometry"] is None
    assert writes[2].args[1]["geometry"] is None

    output = capsys.readouterr().out

    assert "Boundaries saved: 1" in output

    assert "Unavailable boundaries: 2" in output

    assert "Request failed:" in output


def test_empty_zone_cache_batch(
    monkeypatch,
    mock_database,
    capsys
):

    reader, writer, create_table, sleep = (
        mock_database
    )

    reader.execute.return_value \
        .scalars.return_value \
        .all.return_value = []

    fetch = Mock()

    monkeypatch.setattr(
        zone_cache,
        "fetch_zone_geometry",
        fetch
    )

    zone_cache.populate_zone_cache()

    create_table.assert_called_once()

    fetch.assert_not_called()
    writer.execute.assert_not_called()
    sleep.assert_not_called()

    output = capsys.readouterr().out

    assert "Boundaries saved: 0" in output

    assert "Unavailable boundaries: 0" in output
