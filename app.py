
import streamlit as st

from history_dashboard import show_history
from overview_dashboard import show_overview
from earthquake_dashboard import show_earthquakes
from weather_dashboard import show_weather
from wildfire_dashboard import show_wildfires


st.set_page_config(
    page_title="AEGIS",
    layout="wide"
)

st.title("AEGIS")
st.caption("Emergency Response Intelligence System")


page = st.radio(
    "Navigation",
    [
        "Overview",
        "Earthquakes",
        "Weather Alerts",
        "Wildfires",
        "Historical Intelligence"
    ],
    horizontal=True,
    label_visibility="collapsed",
    key="main_navigation"
)


if page == "Overview":
    show_overview()

elif page == "Earthquakes":
    show_earthquakes()

elif page == "Weather Alerts":
    show_weather()

elif page == "Wildfires":
    show_wildfires()

elif page == "Historical Intelligence":
    show_history()


st.caption("AEGIS | Educational prototype")
