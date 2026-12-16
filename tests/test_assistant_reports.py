
import pytest

from unittest.mock import Mock

import assistant_reports as reports


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Compare California and Texas.", 
         ("California", "Texas")),

        ("Compare Florida versus California.",
         ("Florida", "California")),

        ("Compare incidents in California and Florida using a concise table.",
         ("California", "Florida")),

        ("Compare New York and Texas.",
         ("New York", "Texas")),

        ("Compare Japan vs Russia.",
         ("Japan", "Russia"))
    ]
)
def test_comparison_region_extraction(
    question, expected
):

    assert reports.extract_comparison_regions(
        question
    ) == expected


@pytest.mark.parametrize(
    "question",
    [
        "Summarize earthquakes",
        "Show weather records",
        "Compare California",
        ""
    ]
)
def test_noncomparison_questions(question):

    assert reports.extract_comparison_regions(
        question
    ) is None


@pytest.mark.parametrize(
    "question",
    [
        "Earthquakes in the last 30 days",
        "Weather in the past 24 hours",
        "Incidents today",
        "Earthquakes yesterday",
        "Wildfires this month",
        "Weather last year"
    ]
)
def test_unsupported_date_ranges(question):

    assert reports.has_unsupported_time_filter(
        question
    ) is True


@pytest.mark.parametrize(
    "question",
    [
        "Compare California and Texas",
        "Show all stored earthquakes",
        "Generate a global intelligence briefing"
    ]
)
def test_supported_queries(question):

    assert reports.has_unsupported_time_filter(
        question
    ) is False


def test_regional_comparison(monkeypatch):

    regional_stats = Mock(side_effect=[
        {
            "location": "California",
            "earthquakes": 249,
            "weather": 34,
            "wildfires": 212,
            "total": 495
        },
        {
            "location": "Texas",
            "earthquakes": 12,
            "weather": 13,
            "wildfires": 260,
            "total": 285
        }
    ])

    monkeypatch.setattr(
        reports,
        "get_regional_statistics",
        regional_stats
    )

    result = reports.build_regional_comparison(
        "California", "Texas"
    )

    assert "| California | 249 | 34 | 212 | 495 |" in result
    assert "| Texas | 12 | 13 | 260 | 285 |" in result

    assert "No date filter" in result

    assert regional_stats.call_count == 2

    regional_stats.assert_any_call("California")
    regional_stats.assert_any_call("Texas")


def test_regional_comparison_failure(monkeypatch):

    monkeypatch.setattr(
        reports,
        "get_regional_statistics",
        Mock(return_value={
            "error": "Unavailable"
        })
    )

    result = reports.build_regional_comparison(
        "California", "Texas"
    )

    assert "Unable" in result


def test_global_briefing(monkeypatch):

    monkeypatch.setattr(
        reports,
        "get_incident_statistics",
        Mock(return_value={
            "total": 10000,
            "earthquakes": 700,
            "weather": 2300,
            "wildfires": 7000
        })
    )

    monkeypatch.setattr(
        reports,
        "get_strongest_earthquakes",
        Mock(return_value={
            "earthquakes": [
                {
                    "location": "Japan",
                    "magnitude": 5.7
                }
            ]
        })
    )

    monkeypatch.setattr(
        reports,
        "get_severe_weather",
        Mock(return_value={
            "alerts": [
                {
                    "title": "Flood Warning",
                    "location": "Florida",
                    "severity": "Severe"
                }
            ]
        })
    )

    result = reports.build_global_briefing()

    assert "10,000" in result
    assert "Japan" in result
    assert "5.7" in result
    assert "Flood Warning" in result
    assert "Florida" in result
    assert "Severe" in result
    assert "historical" in result


def test_markdown_missing_value():

    assert reports.markdown_cell(None) == "N/A"


def test_markdown_table_separator():

    assert reports.markdown_cell("A|B") == "A\\|B"


def test_markdown_newline():

    assert reports.markdown_cell("A\nB") == "A B"
