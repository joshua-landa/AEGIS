import streamlit as st
import pandas as pd


def explain_priority(incident):

    if incident["type"] == "Earthquake":
        return (
            f'Earthquake magnitude: '
            f'{incident["magnitude"]}'
        )

    if incident["type"] == "Weather":
        return (
            f'NWS reported severity: '
            f'{incident["severity"]}'
        )

    return "Insufficient information for classification."


def show_priority_feed(df):

    st.subheader("Incident Prioritization")

    levels = [
        "Critical",
        "High",
        "Moderate",
        "Low",
        "Unclassified"
    ]

    columns = st.columns(5)

    for column, level in zip(columns, levels):

        count = len(
            df[df["priority_level"] == level]
        )

        column.metric(level, count)

    st.subheader("Priority Incident Feed")

    st.caption(
        "Custom investigation priorities, "
        "not official emergency risk assessments."
    )

    ranked = df[
        df["priority_score"].notna()
    ].sort_values(
        ["priority_score", "timestamp"],
        ascending=[False, False]
    )

    if ranked.empty:
        st.info("No classified incidents match your filters.")
        return

    display_limit = st.selectbox(
        "Priority reports to display",
        [5, 10, 20, 50],
        index=1,
        key="priority_display_limit"
    )

    colors = {
        "Critical": "🔴",
        "High": "🟠",
        "Moderate": "🟡",
        "Low": "🟢"
    }

    for _, incident in ranked.head(display_limit).iterrows():

        level = incident["priority_level"]
        color = colors.get(level, "⚪")
        score = int(incident["priority_score"])

        with st.expander(
            f'{color} {score}/100 | '
            f'{incident["title"]} | '
            f'{incident["location"]}'
        ):

            st.write(f"**Priority:** {level}")
            st.write(f'**Type:** {incident["type"]}')
            st.write(f'**Location:** {incident["location"]}')
            st.write(f'**Source:** {incident["source"]}')
            st.write(f'**Timestamp (UTC):** {incident["timestamp"]}')

            st.progress(score / 100)

            st.write(
                f"**Scoring explanation:** "
                f"{explain_priority(incident)}"
            )

    st.caption(
        f"Displaying {min(display_limit, len(ranked))} "
        f"of {len(ranked)} classified incidents."
    )
