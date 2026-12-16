
import pytest

from assistant_tools import (
    get_incident_statistics,
    search_incidents,
    get_strongest_earthquakes,
    get_regional_statistics,
    get_severe_weather
)


def test_global_statistics():

    result = get_incident_statistics()

    assert result["total"] >= 0

    assert result["total"] == (
        result["earthquakes"]
        + result["weather"]
        + result["wildfires"]
    )


@pytest.mark.parametrize(
    "incident_type",
    ["Earthquake", "Weather", "Wildfire"]
)
def test_incident_type_search(incident_type):

    result = search_incidents(
        incident_type=incident_type,
        limit=5
    )

    assert result["returned"] <= 5
    assert result["total_matches"] >= result["returned"]

    for incident in result["incidents"]:
        assert incident["type"] == incident_type


def test_invalid_incident_type():

    result = search_incidents(
        incident_type="Invalid"
    )

    assert "error" in result


def test_location_aliases():

    full_name = search_incidents(
        location="California",
        incident_type="Earthquake"
    )

    abbreviation = search_incidents(
        location="CA",
        incident_type="Earthquake"
    )

    assert full_name["total_matches"] == (
        abbreviation["total_matches"]
    )


def test_nonexistent_location():

    result = search_incidents(
        location="NonexistentLocationXYZ123"
    )

    assert result["total_matches"] == 0
    assert result["incidents"] == []


def test_search_limit():

    result = search_incidents(limit=3)

    assert result["returned"] <= 3
    assert result["returned"] == len(
        result["incidents"]
    )


def test_maximum_search_limit():

    result = search_incidents(limit=1000)

    assert result["returned"] <= 50


def test_strongest_earthquakes():

    result = get_strongest_earthquakes(limit=5)

    earthquakes = result["earthquakes"]

    assert len(earthquakes) <= 5
    assert result["returned"] == len(earthquakes)

    magnitudes = [
        earthquake["magnitude"]
        for earthquake in earthquakes
    ]

    assert magnitudes == sorted(
        magnitudes,
        reverse=True
    )


def test_earthquake_limit():

    result = get_strongest_earthquakes(
        limit=1000
    )

    assert result["returned"] <= 20


def test_regional_statistics():

    result = get_regional_statistics(
        "California"
    )

    assert result["location"] == "California"

    assert result["total"] == (
        result["earthquakes"]
        + result["weather"]
        + result["wildfires"]
    )


def test_empty_region():

    result = get_regional_statistics("")

    assert "error" in result


def test_severe_weather():

    result = get_severe_weather(limit=5)

    assert result["returned"] <= 5

    for alert in result["alerts"]:

        assert alert["severity"].lower() in [
            "extreme",
            "severe"
        ]


def test_severe_weather_limit():

    result = get_severe_weather(limit=1000)

    assert result["returned"] <= 30
