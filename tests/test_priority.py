
import pandas as pd
import pytest

from priority import (
    calculate_priority,
    get_priority_level,
    add_priority_scores
)


# Earthquake scoring tests

@pytest.mark.parametrize(
    "magnitude, expected",
    [
        (8.0, 100),
        (7.0, 100),
        (6.99, 85),
        (6.0, 85),
        (5.99, 65),
        (5.0, 65),
        (4.99, 45),
        (4.0, 45),
        (3.99, 25),
        (3.0, 25),
        (2.99, 10),
        (1.0, 10)
    ]
)
def test_earthquake_priority(magnitude, expected):

    incident = {
        "type": "Earthquake",
        "magnitude": magnitude
    }

    assert calculate_priority(incident) == expected


# Weather scoring tests

@pytest.mark.parametrize(
    "severity, expected",
    [
        ("Extreme", 100),
        ("Severe", 75),
        ("Moderate", 50),
        ("Minor", 20),
        ("Unknown", None),
        (None, None)
    ]
)
def test_weather_priority(severity, expected):

    incident = {
        "type": "Weather",
        "severity": severity
    }

    assert calculate_priority(incident) == expected


# Missing earthquake magnitude

@pytest.mark.parametrize(
    "magnitude",
    [None, float("nan")]
)
def test_missing_magnitude(magnitude):

    incident = {
        "type": "Earthquake",
        "magnitude": magnitude
    }

    assert calculate_priority(incident) is None


# Wildfire scoring

def test_wildfire_priority():

    incident = {
        "type": "Wildfire",
        "magnitude": 500
    }

    assert calculate_priority(incident) is None


# Unsupported incident type

def test_unknown_incident():

    incident = {
        "type": "Unknown"
    }

    assert calculate_priority(incident) is None


# Priority classification boundaries

@pytest.mark.parametrize(
    "score, expected",
    [
        (100, "Critical"),
        (80, "Critical"),
        (79, "High"),
        (60, "High"),
        (59, "Moderate"),
        (40, "Moderate"),
        (39, "Low"),
        (0, "Low"),
        (None, "Unclassified"),
        (float("nan"), "Unclassified")
    ]
)
def test_priority_levels(score, expected):

    assert get_priority_level(score) == expected


# Combined incident scoring

def test_add_priority_scores():

    df = pd.DataFrame([
        {
            "type": "Earthquake",
            "magnitude": 7.2
        },
        {
            "type": "Weather",
            "severity": "Severe"
        },
        {
            "type": "Wildfire",
            "magnitude": 500
        }
    ])

    result = add_priority_scores(df)

    assert len(result) == 3

    assert result.iloc[0]["priority_score"] == 100
    assert result.iloc[0]["priority_level"] == "Critical"

    assert result.iloc[1]["priority_score"] == 75
    assert result.iloc[1]["priority_level"] == "High"

    assert pd.isna(
        result.iloc[2]["priority_score"]
    )

    assert result.iloc[2]["priority_level"] == "Unclassified"


# Empty DataFrame handling

def test_empty_dataframe():

    result = add_priority_scores(pd.DataFrame())

    assert result.empty
    assert "priority_score" in result.columns
    assert "priority_level" in result.columns


# Ensure original data remains unchanged

def test_original_dataframe_unchanged():

    df = pd.DataFrame([{
        "type": "Earthquake",
        "magnitude": 5.0
    }])

    original = df.copy(deep=True)

    add_priority_scores(df)

    pd.testing.assert_frame_equal(df, original)
