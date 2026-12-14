
import streamlit as st
import pandas as pd

from sqlalchemy.exc import SQLAlchemyError
from history import load_history


@st.cache_data(ttl=60)
def get_history():
    return load_history()


def show_history():

    st.header("Historical Intelligence")
    st.caption("Analyze previously recorded incidents")


    try:
        df = get_history().copy()

    except SQLAlchemyError:
        st.error("Unable to connect to PostgreSQL.")
        return

    if df.empty:
        st.info("No historical incidents stored.")
        return

    # Convert timestamps
    for column in ["timestamp", "first_seen", "last_seen"]:
        df[column] = pd.to_datetime(
            df[column], utc=True, errors="coerce"
        )

    # Sidebar filters
    st.sidebar.header("Historical Filters")

    selected_types = st.sidebar.multiselect(
        "Incident types",
        ["Earthquake", "Weather", "Wildfire"],
        default=["Earthquake", "Weather", "Wildfire"]
    )

    search = st.sidebar.text_input(
        "Search historical incidents"
    ).strip()

    date_range = st.sidebar.date_input(
        "Date first recorded (UTC)",
        value=(
            df["first_seen"].min().date(),
            df["first_seen"].max().date()
        )
    )

    if st.sidebar.button("Refresh History"):
        get_history.clear()
        st.rerun()

    # Apply filters
    filtered = df[
        df["type"].isin(selected_types)
    ].copy()

    if len(date_range) == 2:

        start, end = date_range

        filtered = filtered[
            filtered["first_seen"].dt.date.between(
                start, end
            )
        ]

    if search:

        filtered = filtered[
            filtered["location"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
        ]

    # Summary statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Stored Incidents", len(df))

    col2.metric(
        "Earthquakes",
        len(df[df["type"] == "Earthquake"])
    )

    col3.metric(
        "Weather Alerts",
        len(df[df["type"] == "Weather"])
    )

    col4.metric(
        "Wildfires",
        len(df[df["type"] == "Wildfire"])
    )

    st.metric("Matching Records", len(filtered))

    # Incident distribution
    st.subheader("Historical Incident Distribution")

    st.bar_chart(
        filtered["type"].value_counts()
    )

    # Historical trends
    st.subheader("New Records by Day")

    if not filtered.empty:

        daily = (
            filtered.groupby([
                filtered["first_seen"].dt.date,
                "type"
            ])
            .size()
            .unstack(fill_value=0)
        )

        st.line_chart(daily)

    # Historical records
    st.subheader("Historical Incident Records")

    st.dataframe(
        filtered,
        hide_index=True
    )

    # Export data
    st.download_button(
        label="Export Historical Data",
        data=filtered.to_csv(index=False),
        file_name="aegis_historical_incidents.csv",
        mime="text/csv"
    )

    st.caption(
        "Source: AEGIS PostgreSQL Database"
    )
