import pandas as pd


def calculate_priority(incident):

    incident_type = incident["type"]

    # Earthquake prioritization
    if incident_type == "Earthquake":

        magnitude = incident["magnitude"]

        if pd.isna(magnitude):
            return None

        if magnitude >= 7:
            return 100
        elif magnitude >= 6:
            return 85
        elif magnitude >= 5:
            return 65
        elif magnitude >= 4:
            return 45
        elif magnitude >= 3:
            return 25
        else:
            return 10

    # Weather prioritization
    elif incident_type == "Weather":

        severity_scores = {
            "Extreme": 100,
            "Severe": 75,
            "Moderate": 50,
            "Minor": 20
        }

        return severity_scores.get(
            incident["severity"]
        )

    # Wildfire prioritization
    elif incident_type == "Wildfire":
        return None

    return None


def get_priority_level(score):

    if pd.isna(score):
        return "Unclassified"

    if score >= 80:
        return "Critical"
    elif score >= 60:
        return "High"
    elif score >= 40:
        return "Moderate"
    else:
        return "Low"


def add_priority_scores(df):

    df = df.copy()

    if df.empty:
        df["priority_score"] = pd.Series(dtype="float64")
        df["priority_level"] = pd.Series(dtype="object")
        return df

    df["priority_score"] = df.apply(
        calculate_priority,
        axis=1
    )

    df["priority_level"] = df[
        "priority_score"
    ].apply(get_priority_level)

    return df


if __name__ == "__main__":

    from incidents import load_incidents

    df, errors = load_incidents()

    df = add_priority_scores(df)

    print(
        df[[
            "type",
            "title",
            "location",
            "priority_score",
            "priority_level"
        ]]
        .sort_values(
            "priority_score",
            ascending=False
        )
        .head(20)
        .to_string(index=False)
    )

    print("\nPriority distribution:")
    print(df["priority_level"].value_counts())

    if errors:
        print("\nSource errors:", errors)
