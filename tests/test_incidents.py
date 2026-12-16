
import pandas as pd
import pytest
import requests

import incidents

from incidents import (
    normalize_earthquakes,
    normalize_weather,
    normalize_wildfires,
    load_incidents
)


@pytest.fixture
def earthquake_data():

    return pd.DataFrame([{
        "id": "test-earthquake-001",
        "location": "California",
        "latitude": 34.05,
        "longitude": -118.24,
        "magnitude": 4.5,
        "time": 1704067200000
    }])


@pytest.fixture
def weather_data():

    return pd.DataFrame([{
        "id": "test-weather-001",
        "event": "Flood Warning",
        "location": "Florida",
        "severity": "Severe",
        "start_time": "2024-01-01T00:00:00Z",
        "geometry": None,
        "affected_zones": []
    }])


@pytest.fixture
def wildfire_data():

    return pd.DataFrame([{
        "id": "test-fire-001",
        "title": "California Wildfire",
        "latitude": 34.2,
        "longitude": -118.5,
        "magnitude": 500,
        "magnitude_unit": "acres",
        "date": "2024-01-01T00:00:00Z"
    }])


def test_earthquake_normalization(earthquake_data):

    result = normalize_earthquakes(
        earthquake_data
    )

    row = result.iloc[0]

    assert len(result) == 1
    assert row["type"] == "Earthquake"
    assert row["source"] == "USGS"
    assert row["magnitude"] == 4.5
    assert row["latitude"] == 34.05
    assert row["longitude"] == -118.24
    assert row["location"] == "California"

    assert row["incident_key"] == (
        "USGS:test-earthquake-001"
    )


def test_weather_normalization(weather_data):

    result = normalize_weather(weather_data)

    row = result.iloc[0]

    assert len(result) == 1
    assert row["type"] == "Weather"
    assert row["source"] == "NWS"
    assert row["title"] == "Flood Warning"
    assert row["severity"] == "Severe"
    assert row["location"] == "Florida"
    assert pd.isna(row["magnitude"])

    assert row["incident_key"] == (
        "NWS:test-weather-001"
    )


def test_wildfire_normalization(wildfire_data):

    result = normalize_wildfires(
        wildfire_data
    )

    row = result.iloc[0]

    assert len(result) == 1
    assert row["type"] == "Wildfire"
    assert row["source"] == "NASA EONET"
    assert row["magnitude"] == 500
    assert row["magnitude_unit"] == "acres"
    assert row["location"] == "California Wildfire"


def test_timestamp_conversion(earthquake_data):

    result = normalize_earthquakes(
        earthquake_data
    )

    assert result.iloc[0]["timestamp"] == (
        pd.Timestamp("2024-01-01T00:00:00Z")
    )


def test_invalid_timestamp(earthquake_data):

    earthquake_data["time"] = "invalid"

    result = normalize_earthquakes(
        earthquake_data
    )

    assert pd.isna(
        result.iloc[0]["timestamp"]
    )


def test_missing_magnitude(earthquake_data):

    earthquake_data["magnitude"] = None

    result = normalize_earthquakes(
        earthquake_data
    )

    assert pd.isna(
        result.iloc[0]["magnitude"]
    )


def test_empty_sources(monkeypatch):

    monkeypatch.setattr(
        incidents,
        "load_earthquakes",
        lambda: pd.DataFrame()
    )

    monkeypatch.setattr(
        incidents,
        "load_weather",
        lambda: pd.DataFrame()
    )

    monkeypatch.setattr(
        incidents,
        "load_wildfires",
        lambda: pd.DataFrame()
    )

    result, errors = load_incidents()

    assert result.empty
    assert errors == {}


def test_combined_sources(
    monkeypatch,
    earthquake_data,
    weather_data,
    wildfire_data
):

    monkeypatch.setattr(
        incidents,
        "load_earthquakes",
        lambda: earthquake_data
    )

    monkeypatch.setattr(
        incidents,
        "load_weather",
        lambda: weather_data
    )

    monkeypatch.setattr(
        incidents,
        "load_wildfires",
        lambda: wildfire_data
    )

    result, errors = load_incidents()

    assert len(result) == 3

    assert set(result["type"]) == {
        "Earthquake",
        "Weather",
        "Wildfire"
    }

    assert result["incident_key"].is_unique
    assert errors == {}


def test_source_failure_recovery(
    monkeypatch,
    earthquake_data
):

    def failed_source():

        raise requests.ConnectionError(
            "Simulated API failure"
        )

    monkeypatch.setattr(
        incidents,
        "load_earthquakes",
        lambda: earthquake_data
    )

    monkeypatch.setattr(
        incidents,
        "load_weather",
        failed_source
    )

    monkeypatch.setattr(
        incidents,
        "load_wildfires",
        lambda: pd.DataFrame()
    )

    result, errors = load_incidents()

    assert len(result) == 1
    assert "NWS" in errors
    assert result.iloc[0]["source"] == "USGS"


def test_chronological_sorting(
    monkeypatch,
    earthquake_data,
    weather_data
):

    weather_data["start_time"] = (
        "2024-02-01T00:00:00Z"
    )

    monkeypatch.setattr(
        incidents,
        "load_earthquakes",
        lambda: earthquake_data
    )

    monkeypatch.setattr(
        incidents,
        "load_weather",
        lambda: weather_data
    )

    monkeypatch.setattr(
        incidents,
        "load_wildfires",
        lambda: pd.DataFrame()
    )

    result, errors = load_incidents()

    assert result[
        "timestamp"
    ].is_monotonic_decreasing

    assert result.iloc[0]["type"] == "Weather"
    assert errors == {}
