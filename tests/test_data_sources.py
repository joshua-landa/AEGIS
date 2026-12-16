
import pandas as pd
import pytest
import requests

from unittest.mock import Mock

import earthquakes
import weather
import wildfires


def mock_response(data):

    response = Mock()
    response.json.return_value = data

    return response


# =====================================
# USGS EARTHQUAKE DATA
# =====================================

def test_earthquake_loading(monkeypatch):

    response = mock_response({
        "features": [
            {
                "id": "us-test-001",
                "properties": {
                    "place": "California",
                    "mag": 5.2,
                    "time": 1704067200000
                },
                "geometry": {
                    "coordinates": [
                        -118.24, 34.05, 10.5
                    ]
                }
            }
        ]
    })

    get = Mock(return_value=response)

    monkeypatch.setattr(
        earthquakes.requests, "get", get
    )

    result = earthquakes.load_earthquakes()

    assert len(result) == 1

    row = result.iloc[0]

    assert row["id"] == "us-test-001"
    assert row["location"] == "California"
    assert row["magnitude"] == 5.2
    assert row["latitude"] == 34.05
    assert row["longitude"] == -118.24
    assert row["depth_km"] == 10.5
    assert row["time"] == 1704067200000

    response.raise_for_status.assert_called_once()

    get.assert_called_once_with(
        "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
        timeout=15
    )


def test_empty_earthquake_feed(monkeypatch):

    monkeypatch.setattr(
        earthquakes.requests,
        "get",
        Mock(return_value=mock_response({
            "features": []
        }))
    )

    result = earthquakes.load_earthquakes()

    assert result.empty


# =====================================
# NWS WEATHER DATA
# =====================================

@pytest.fixture
def weather_alert():

    return {
        "id": "nws-test-001",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [-118, 34],
                [-117, 34],
                [-117, 35],
                [-118, 34]
            ]]
        },
        "properties": {
            "event": "Flood Warning",
            "areaDesc": "California",
            "severity": "Severe",
            "urgency": "Immediate",
            "certainty": "Likely",
            "headline": "Flood Warning Issued",
            "description": "Simulated weather alert",
            "onset": "2024-01-01T00:00:00Z",
            "expires": "2024-01-02T00:00:00Z",
            "affectedZones": [
                "https://api.weather.gov/zones/forecast/CAZ001"
            ]
        }
    }


def test_weather_loading(
    monkeypatch,
    weather_alert
):

    response = mock_response({
        "features": [weather_alert]
    })

    get = Mock(return_value=response)

    monkeypatch.setattr(
        weather.requests, "get", get
    )

    result = weather.load_weather()

    assert len(result) == 1

    row = result.iloc[0]

    assert row["id"] == "nws-test-001"
    assert row["event"] == "Flood Warning"
    assert row["location"] == "California"
    assert row["severity"] == "Severe"
    assert row["urgency"] == "Immediate"
    assert row["certainty"] == "Likely"
    assert row["source"] == "NWS"

    assert row["geometry"] == (
        weather_alert["geometry"]
    )

    assert row["affected_zones"] == (
        weather_alert["properties"]["affectedZones"]
    )

    response.raise_for_status.assert_called_once()

    assert get.call_args.kwargs["timeout"] == 30

    assert get.call_args.kwargs[
        "headers"
    ]["Accept"] == "application/geo+json"


def test_missing_weather_geometry(
    monkeypatch,
    weather_alert
):

    weather_alert.pop("geometry")

    weather_alert["properties"].pop(
        "affectedZones"
    )

    monkeypatch.setattr(
        weather.requests,
        "get",
        Mock(return_value=mock_response({
            "features": [weather_alert]
        }))
    )

    result = weather.load_weather()

    assert result.iloc[0]["geometry"] is None

    assert result.iloc[0]["affected_zones"] == []


def test_empty_weather_feed(monkeypatch):

    monkeypatch.setattr(
        weather.requests,
        "get",
        Mock(return_value=mock_response({
            "features": []
        }))
    )

    assert weather.load_weather().empty


# =====================================
# NASA EONET WILDFIRE DATA
# =====================================

@pytest.fixture
def wildfire_event():

    return {
        "id": "fire-test-001",
        "title": "California Wildfire",
        "geometry": [
            {
                "type": "Point",
                "date": "2024-01-01T00:00:00Z",
                "coordinates": [-118, 34],
                "magnitudeValue": 100,
                "magnitudeUnit": "acres"
            },
            {
                "type": "Point",
                "date": "2024-01-02T00:00:00Z",
                "coordinates": [-119, 35],
                "magnitudeValue": 500,
                "magnitudeUnit": "acres"
            }
        ]
    }


def test_latest_wildfire_observation(
    monkeypatch,
    wildfire_event
):

    response = mock_response({
        "events": [wildfire_event]
    })

    get = Mock(return_value=response)

    monkeypatch.setattr(
        wildfires.requests, "get", get
    )

    result = wildfires.load_wildfires()

    assert len(result) == 1

    row = result.iloc[0]

    assert row["id"] == "fire-test-001"
    assert row["latitude"] == 35
    assert row["longitude"] == -119
    assert row["magnitude"] == 500
    assert row["magnitude_unit"] == "acres"
    assert row["source"] == "NASA EONET"

    assert row["date"] == (
        "2024-01-02T00:00:00Z"
    )

    get.assert_called_once_with(
        "https://eonet.gsfc.nasa.gov/api/v3/events",
        params={
            "category": "wildfires",
            "status": "open"
        },
        timeout=30
    )

    response.raise_for_status.assert_called_once()


def test_wildfire_without_observations(
    monkeypatch
):

    monkeypatch.setattr(
        wildfires.requests,
        "get",
        Mock(return_value=mock_response({
            "events": [
                {
                    "id": "fire-empty",
                    "title": "Missing observations",
                    "geometry": []
                }
            ]
        }))
    )

    assert wildfires.load_wildfires().empty


def test_nonpoint_wildfire(monkeypatch):

    event = {
        "id": "fire-polygon",
        "title": "Polygon Fire",
        "geometry": [
            {
                "type": "Polygon",
                "date": "2024-01-01T00:00:00Z",
                "coordinates": [[
                    [-118, 34],
                    [-117, 34],
                    [-117, 35],
                    [-118, 34]
                ]]
            }
        ]
    }

    monkeypatch.setattr(
        wildfires.requests,
        "get",
        Mock(return_value=mock_response({
            "events": [event]
        }))
    )

    result = wildfires.load_wildfires()

    assert len(result) == 1

    row = result.iloc[0]

    assert row["geometry_type"] == "Polygon"
    assert pd.isna(row["latitude"])
    assert pd.isna(row["longitude"])
    assert pd.isna(row["magnitude"])


def test_empty_wildfire_feed(monkeypatch):

    monkeypatch.setattr(
        wildfires.requests,
        "get",
        Mock(return_value=mock_response({
            "events": []
        }))
    )

    result = wildfires.load_wildfires()

    assert result.empty
    assert "id" in result.columns
    assert "magnitude" in result.columns


# =====================================
# HTTP FAILURE HANDLING
# =====================================

@pytest.mark.parametrize(
    "module, loader",
    [
        (earthquakes, earthquakes.load_earthquakes),
        (weather, weather.load_weather),
        (wildfires, wildfires.load_wildfires)
    ]
)
def test_http_failure(
    monkeypatch,
    module,
    loader
):

    response = Mock()

    response.raise_for_status.side_effect = (
        requests.HTTPError("503 Service Unavailable")
    )

    monkeypatch.setattr(
        module.requests,
        "get",
        Mock(return_value=response)
    )

    with pytest.raises(requests.HTTPError):

        loader()

    response.json.assert_not_called()
