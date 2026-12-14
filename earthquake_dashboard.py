import streamlit as st
import pandas as pd
import requests
from earthquakes import load_earthquakes

def show_earthquakes():

    # Load earthquake dataw
    @st.cache_data(ttl=60)
    def get_data():
        return load_earthquakes()


    try:
        df = get_data().copy()
    except requests.RequestException:
        st.error("Unable to connect to USGS.")
        st.stop()

    if df.empty:
        st.info("No earthquake records available.")
        st.stop()

    df = df.dropna(subset=["magnitude", "latitude", "longitude"])

    # Convert timestamps into readable dates
    df["time"] = pd.to_datetime(
        df["time"], unit="ms", utc=True
    )

    # Assign colors based on magnitude
    def get_color(magnitude):
        if magnitude >= 6:
            return "#ef4444"
        elif magnitude >= 4:
            return "#f97316"
        elif magnitude >= 2:
            return "#eab308"
        else:
            return "#22c55e"


    df["color"] = df["magnitude"].apply(get_color)

    # Sidebar filters
    st.sidebar.title("Control Panel")

    minimum = st.sidebar.slider(
        "Minimum magnitude",
        -2.0, 10.0, 0.0, 0.1
    )

    search = st.sidebar.text_input(
        "Search location"
    )

    if st.sidebar.button("Refresh Data"):
        get_data.clear()
        st.rerun()

    # Apply filters
    filtered = df[df["magnitude"] >= minimum]


    # Normalize user input
    search = search.strip().lower()

    # State name and abbreviation aliases
    state_aliases = {
        "california": ["ca", "california"],
        "alaska": ["ak", "alaska"],
        "nevada": ["nv", "nevada"],
        "texas": ["tx", "texas"],
        "hawaii": ["hi", "hawaii"],
        "washington": ["wa", "washington"],
        "oregon": ["or", "oregon"],
        "arizona": ["az", "arizona"],
        "utah": ["ut", "utah"],
        "oklahoma": ["ok", "oklahoma"]
    }

    # Extract region from location
    regions = (
        filtered["location"]
        .str.split(",").str[-1]
        .str.strip().str.lower()
    )

    if search:
        matched_state = None

        for state, aliases in state_aliases.items():
            if search in aliases:
                matched_state = aliases
                break

        if matched_state:
            filtered = filtered[regions.isin(matched_state)]
        else:
            filtered = filtered[
                filtered["location"].str.contains(
                    search, case=False, na=False, regex=False
                )
            ]


    # Dashboard statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Earthquakes", len(df))
    col2.metric("Matching Earthquakes", len(filtered))

    if not filtered.empty:
        col3.metric(
            "Highest Magnitude",
            round(filtered["magnitude"].max(), 2)
        )

        col4.metric(
            "Average Depth",
            f'{filtered["depth_km"].mean():.1f} km'
        )
    else:
        col3.metric("Highest Magnitude", "N/A")
        col4.metric("Average Depth", "N/A")

    # Interactive map
    st.subheader("Global Incident Map")

    if not filtered.empty:
        st.map(
            filtered,
            latitude="latitude",
            longitude="longitude",
            color="color",
            height=500
        )
    else:
        st.info("No earthquakes match your filters.")

    # Earthquake table
    st.subheader("Earthquake Intelligence")

    st.dataframe(
        filtered.drop(columns=["color"])
        .sort_values("magnitude", ascending=False),
        hide_index=True
    )

    st.caption("Data Source: USGS | Educational prototype")
