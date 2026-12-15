from priority_dashboard import show_priority_feed
from priority import add_priority_scores
from incident_storage import save_incidents
from database import create_tables
from sqlalchemy.exc import SQLAlchemyError
import pydeck as pdk
import streamlit as st
import pandas as pd

from weather_zones import get_weather_geometries
from incidents import load_incidents


@st.cache_data(ttl=300)
def get_incident_data():

    df, errors = load_incidents()

    try:
        create_tables()
        save_incidents(df)

    except SQLAlchemyError as error:
        errors["Database"] = str(error)

    return df, errors


def show_overview():

    st.header("Global Intelligence Overview")

    df, errors = get_incident_data()
    df = df.copy()
    df = add_priority_scores(df)

    if "Database" in errors:
        st.warning("Database synchronization failed.")
    elif df.empty:
        st.info("No incidents available to synchronize.")
    else:
        st.success("Incidents synchronized with PostgreSQL.")


    # Data source status
    st.subheader("Data Source Status")

    sources = {
        "USGS": "Earthquake Monitoring",
        "NWS": "Weather Monitoring",
        "NASA": "Wildfire Monitoring"
    }

    cols = st.columns(3)

    for col, (source, name) in zip(cols, sources.items()):

        if source in errors:
            col.error(f"{source} — Unavailable")
        else:
            col.success(f"{source} — Connected")

        col.caption(name)

    if df.empty:
        st.warning("No incident data available.")
        return

    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Records", len(df))

    col2.metric(
        "Earthquakes (24h)",
        len(df[df["type"] == "Earthquake"])
    )

    col3.metric(
        "Weather Alerts",
        len(df[df["type"] == "Weather"])
    )

    col4.metric(
        "Open Wildfires",
        len(df[df["type"] == "Wildfire"])
    )

    # Sidebar controls
    st.sidebar.header("Global Filters")

    selected_types = st.sidebar.multiselect(
        "Incident types",
        ["Earthquake", "Weather", "Wildfire"],
        default=["Earthquake", "Weather", "Wildfire"]
    )

    search = st.sidebar.text_input(
        "Search incidents"
    ).strip()

    selected_priorities = st.sidebar.multiselect(
        "Investigation priority",
        [
            "Critical",
            "High",
            "Moderate",
            "Low",
            "Unclassified"
        ],
        default=[
            "Critical",
            "High",
            "Moderate",
            "Low",
            "Unclassified"
        ]
    )


    if st.sidebar.button("Refresh All Sources"):
        get_incident_data.clear()
        st.rerun()

   
    
    # Apply filters
    filtered = df[
        df["type"].isin(selected_types)
    ].copy()

    filtered = filtered[
        filtered["priority_level"].isin(
            selected_priorities
        )
    ].copy()

    if search:
        filtered = filtered[
            filtered["location"].str.contains(
                search, case=False,
                na=False, regex=False
            )
        ]

    # Map colors


    # Map colors

    # Map colors
    colors = {
        "Earthquake": "#22c55e",
        "Weather": "#3b82f6",
        "Wildfire": "#f97316"
    }

    filtered["color"] = filtered["type"].map(colors)

    
    # Convert coordinates into numeric values
    filtered["latitude"] = pd.to_numeric(
        filtered["latitude"], errors="coerce"
    )

    filtered["longitude"] = pd.to_numeric(
        filtered["longitude"], errors="coerce"
    )

    # Remove missing and invalid coordinates
    mapped = filtered.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    mapped = mapped[
        mapped["latitude"].between(-90, 90)
        & mapped["longitude"].between(-180, 180)
    ]
    
    # Combined incident map
    
    # Combined incident map
    st.subheader("Global Incident Map")

    # Earthquake and wildfire points
    points = mapped[
        ["latitude", "longitude", "type", "title", "location"]
    ].copy()

    point_colors = {
        "Earthquake": [34, 197, 94, 220],
        "Wildfire": [249, 115, 22, 220]
    }

    points["map_color"] = points["type"].map(point_colors)

    # Weather alert boundaries
    weather_alerts = filtered[
        filtered["type"] == "Weather"
    ]

    features = []

    for _, alert in weather_alerts.iterrows():

        geometry = alert.get("geometry")

        if isinstance(geometry, dict):
            if geometry.get("type") in ["Polygon", "MultiPolygon"]:

                features.append({
                    "type": "Feature",
                    "geometry": geometry,
                    "properties": {
                        "title": str(alert["title"]),
                        "location": str(alert["location"])
                    }
                })

    weather_geojson = {
        "type": "FeatureCollection",
        "features": features
    }

    # Weather polygon layer
    weather_layer = pdk.Layer(
        "GeoJsonLayer",
        data=weather_geojson,
        filled=True,
        stroked=True,
        get_fill_color=[59, 130, 246, 65],
        get_line_color=[59, 130, 246, 220],
        line_width_min_pixels=1,
        pickable=False
    )

    # Earthquake and wildfire layer
    point_layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="[longitude, latitude]",
        get_fill_color="map_color",
        get_radius=10000,
        radius_min_pixels=3,
        radius_max_pixels=10,
        pickable=False
    )

    # Map camera
    view = pdk.ViewState(
        latitude=25,
        longitude=-60,
        zoom=2,
        pitch=0
    )

    # Render combined map
    st.pydeck_chart(
        pdk.Deck(
            layers=[weather_layer, point_layer],
            initial_view_state=view,
            map_style=None
        ),
        height=550
    )

    st.caption(
        "🟢 Earthquakes | 🔵 Weather Alerts | 🟠 Wildfires"
    )

    st.caption(
        f"Mapped point incidents: {len(points)} | "
        f"Mapped weather alerts: {len(features)} "
        f"of {len(weather_alerts)}"
    )

    show_priority_feed(filtered)

    # Incident distribution
    st.subheader("Incident Distribution")

    st.bar_chart(
        filtered["type"].value_counts()
    )

    # Unified incident table
    st.subheader("Incident Intelligence")

    st.dataframe(
        filtered.drop(columns=["color"])
        .sort_values("timestamp", ascending=False),
        hide_index=True
    )

    st.caption(
        "Sources: USGS, NWS, NASA EONET | "
        "Educational prototype"
    )
