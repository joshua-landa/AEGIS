
import streamlit as st
import pandas as pd
import requests
from weather import load_weather


@st.cache_data(ttl=300)
def get_weather_data():
    return load_weather()


def show_weather():

    st.header("Severe Weather Intelligence")

    try:
        df = get_weather_data().copy()
    except requests.RequestException:
        st.error("Unable to connect to NWS.")
        return

    if df.empty:
        st.info("No active weather alerts.")
        return

    # Convert timestamps
    df["start_time"] = pd.to_datetime(
        df["start_time"], utc=True, errors="coerce"
    )

    df["end_time"] = pd.to_datetime(
        df["end_time"], utc=True, errors="coerce"
    )

    # Sidebar controls
    st.sidebar.subheader("Weather Filters")

    severity = st.sidebar.multiselect(
        "Severity",
        ["Extreme", "Severe", "Moderate", "Minor", "Unknown"]
    )

    event = st.sidebar.selectbox(
        "Event type",
        ["All"] + sorted(df["event"].dropna().unique().tolist())
    )

    search = st.sidebar.text_input(
        "Search affected area"
    ).strip()

    if st.sidebar.button("Refresh Weather"):
        get_weather_data.clear()
        st.rerun()

    # Apply filters
    filtered = df.copy()

    if severity:
        filtered = filtered[
            filtered["severity"].isin(severity)
        ]

    if event != "All":
        filtered = filtered[
            filtered["event"] == event
        ]

    if search:
        filtered = filtered[
            filtered["location"].str.contains(
                search, case=False, na=False, regex=False
            )
        ]

    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Active Alerts", len(df))

    col2.metric(
        "Extreme",
        len(df[df["severity"] == "Extreme"])
    )

    col3.metric(
        "Severe",
        len(df[df["severity"] == "Severe"])
    )

    col4.metric("Matching Alerts", len(filtered))

    # Sort alerts by severity
    priority = {
        "Extreme": 0,
        "Severe": 1,
        "Moderate": 2,
        "Minor": 3,
        "Unknown": 4
    }

    filtered["priority"] = (
        filtered["severity"].map(priority).fillna(5)
    )

    filtered = filtered.sort_values("priority")

    # Alert distribution
    st.subheader("Alerts by Severity")

    st.bar_chart(
        filtered["severity"].value_counts()
    )

    # Incident reports
    st.subheader("Active Weather Incidents")

    colors = {
        "Extreme": "🔴",
        "Severe": "🟠",
        "Moderate": "🟡",
        "Minor": "🟢",
        "Unknown": "⚪"
    }

    
    if filtered.empty:
        st.info("No alerts match your filters.")

    display_limit = st.selectbox(
        "Number of reports to display",
        [10, 20, 50, 100],
        index=1
    )

    st.caption(
        f"Showing {min(display_limit, len(filtered))} "
        f"of {len(filtered)} matching alerts"
    )

    for _, alert in filtered.head(display_limit).iterrows():


        color = colors.get(alert["severity"], "⚪")

        with st.expander(
            f'{color} {alert["event"]} | {alert["location"]}'
        ):

            st.write(f'**Severity:** {alert["severity"]}')
            st.write(f'**Urgency:** {alert["urgency"]}')
            st.write(f'**Certainty:** {alert["certainty"]}')
            st.write(f'**Starts:** {alert["start_time"]}')
            st.write(f'**Expires:** {alert["end_time"]}')

            st.divider()

            st.write(alert["headline"])
            st.write(alert["description"])

    st.caption("Source: National Weather Service")

