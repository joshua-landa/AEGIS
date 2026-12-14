import streamlit as st
import requests

from earthquake_dashboard import show_earthquakes
from weather_dashboard import show_weather, get_weather_data
from earthquakes import load_earthquakes
from wildfire_dashboard import show_wildfires, get_wildfire_data

st.set_page_config(
    page_title="AEGIS",
    layout="wide"
)

st.title("AEGIS")
st.caption("Emergency Response Intelligence System")


def show_overview():

    st.header("Global Intelligence Overview")

    col1, col2 = st.columns(2)

    try:
        earthquake_data = load_earthquakes()
        col1.metric(
            "Earthquakes (24h)",
            len(earthquake_data)
        )
    except requests.RequestException:
        col1.metric("Earthquakes (24h)", "Unavailable")

    try:
        weather_data = get_weather_data()
        col2.metric(
            "Active Weather Alerts",
            len(weather_data)
        )
    except requests.RequestException:
        col2.metric("Active Weather Alerts", "Unavailable")

    st.subheader("Connected Data Sources")

    st.write("USGS — Earthquake Monitoring")
    st.write("NWS — Severe Weather Monitoring")
    st.write("NASA — Wildfire Monitoring (Coming Soon)")


# Navigation
page = st.radio(
    "Navigation",
    ["Overview", "Earthquakes", "Weather Alerts", "Wildfires"],
    horizontal=True,
    label_visibility="collapsed",
    key="main_navigation"
)

# Page routing
if page == "Overview":
    show_overview()

elif page == "Earthquakes":
    show_earthquakes()

elif page == "Weather Alerts":
    show_weather()

elif page == "Wildfires":
    show_wildfires()