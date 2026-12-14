
import streamlit as st
import pandas as pd
import requests
from wildfires import load_wildfires


@st.cache_data(ttl=300)
def get_wildfire_data():
    return load_wildfires()


def show_wildfires():

    st.header("Wildfire Intelligence")

    try:
        df = get_wildfire_data().copy()
    except requests.RequestException:
        st.error("Unable to connect to NASA EONET.")
        return

    if df.empty:
        st.info("No open wildfire events.")
        return

    df["date"] = pd.to_datetime(
        df["date"], utc=True, errors="coerce"
    )

    # Sidebar controls
    st.sidebar.subheader("Wildfire Filters")

    search = st.sidebar.text_input(
        "Search wildfire location"
    ).strip()

    if st.sidebar.button("Refresh Wildfires"):
        get_wildfire_data.clear()
        st.rerun()

    # Apply filters
    filtered = df.copy()

    if search:
        filtered = filtered[
            filtered["title"].str.contains(
                search, case=False, na=False, regex=False
            )
        ]

    mapped = filtered.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    mapped["color"] = "#f97316"

    # Statistics
    col1, col2, col3 = st.columns(3)

    col1.metric("Open Wildfire Events", len(df))
    col2.metric("Matching Events", len(filtered))
    col3.metric("Mapped Events", len(mapped))

    # Wildfire map
    st.subheader("Global Wildfire Map")

    if not mapped.empty:
        st.map(
            mapped,
            latitude="latitude",
            longitude="longitude",
            color="color",
            height=500
        )
    else:
        st.info("No matching wildfire coordinates.")

    # Incident table
    st.subheader("Wildfire Intelligence")

    st.dataframe(
        filtered.drop(columns=["source"])
        .sort_values("date", ascending=False),
        hide_index=True
    )

    st.caption(
        "Source: NASA EONET | Educational prototype"
    )
