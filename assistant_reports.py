
import re

from assistant_tools import (
    get_incident_statistics,
    get_regional_statistics,
    get_strongest_earthquakes,
    get_severe_weather
)


def markdown_cell(value):

    return str(
        value if value is not None else "N/A"
    ).replace("|", "\\|").replace("\n", " ").replace(
        "\r", " "
    )


def has_unsupported_time_filter(question):

    patterns = [
        r"\b(?:last|past|previous)\s+\d+\s+"
        r"(?:hours?|days?|weeks?|months?|years?)\b",

        r"\b(?:today|yesterday|this week|this month|"
        r"this year|last week|last month|last year)\b"
    ]

    return any(
        re.search(pattern, question, re.IGNORECASE)
        for pattern in patterns
    )


def build_regional_comparison(region_a, region_b):

    first = get_regional_statistics(region_a)
    second = get_regional_statistics(region_b)

    if "error" in first or "error" in second:

        return "Unable to retrieve regional statistics."

    lines = [
        "## Regional Intelligence Comparison",
        "",
        "| Region | Earthquakes | Weather | Fires | Total |",
        "|---|---:|---:|---:|---:|"
    ]

    for region in [first, second]:

        lines.append(
            f"| {markdown_cell(region['location'])} "
            f"| {region['earthquakes']:,} "
            f"| {region['weather']:,} "
            f"| {region['wildfires']:,} "
            f"| {region['total']:,} |"
        )

    lines.extend([
        "",
        "**Scope:** All matching stored incident records.",
        "",
        "No date filter has been applied. These counts "
        "do not represent exclusively active emergencies."
    ])

    return "\n".join(lines)


def build_global_briefing():

    stats = get_incident_statistics()
    earthquakes = get_strongest_earthquakes(limit=5)
    weather = get_severe_weather(limit=5)

    lines = [
        "## Global Intelligence Briefing",
        "",
        f"**Total stored incidents: {stats['total']:,}**",
        "",
        f"- Earthquakes: {stats['earthquakes']:,}",
        f"- Weather alerts: {stats['weather']:,}",
        f"- Fire records: {stats['wildfires']:,}",
        "",
        "### Strongest Stored Earthquakes",
        "",
        "| Location | Magnitude |",
        "|---|---:|"
    ]

    for row in earthquakes["earthquakes"]:

        lines.append(
            f"| {markdown_cell(row['location'])} "
            f"| {markdown_cell(row['magnitude'])} |"
        )

    lines.extend([
        "",
        "### Selected Severe Weather Records",
        "",
        "| Incident | Location | Severity |",
        "|---|---|---|"
    ])

    for row in weather["alerts"]:

        lines.append(
            f"| {markdown_cell(row['title'])} "
            f"| {markdown_cell(row['location'])} "
            f"| {markdown_cell(row['severity'])} |"
        )

    lines.extend([
        "",
        "### Key Observations",
        "",
        "The earthquake table contains the strongest "
        "available stored records.",
        "",
        "The weather table contains selected examples, "
        "not a complete severity distribution.",
        "",
        "**Sources:** USGS, NWS and NASA EONET.",
        "",
        "Stored records may be historical. This is "
        "not an official emergency assessment."
    ])

    return "\n".join(lines)

def extract_comparison_regions(question):

    patterns = [
        r"\bin\s+(.+?)\s+(?:and|versus|vs\.?)\s+"
        r"(.+?)(?=\s+(?:using|with|in a|by|for)\b|[?.!]|$)",

        r"\bcompare\s+(.+?)\s+(?:and|versus|vs\.?)\s+"
        r"(.+?)(?=\s+(?:using|with|in a|by|for)\b|[?.!]|$)"
    ]

    if not re.search(
        r"\bcompare\b", question, re.IGNORECASE
    ):
        return None

    for pattern in patterns:

        match = re.search(
            pattern,
            question,
            re.IGNORECASE
        )

        if match:

            first = match.group(1).strip()
            second = match.group(2).strip()

            if first and second:

                return first, second

    return None
