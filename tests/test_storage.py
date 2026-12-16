
import json
import pandas as pd
import pytest

from contextlib import contextmanager
from sqlalchemy import text

import incident_storage

from incident_storage import (
    clean_value,
    save_incidents
)


# Value cleaning tests

@pytest.mark.parametrize(
    "value",
    [None, float("nan"), pd.NA, pd.NaT]
)
def test_clean_missing_value(value):

    assert clean_value(value) is None


@pytest.mark.parametrize(
    "value",
    [10, 4.5, "California", True]
)
def test_clean_regular_value(value):

    assert clean_value(value) == value


def test_clean_dictionary():

    value = {
        "type": "Point",
        "coordinates": [-118.24, 34.05]
    }

    assert json.loads(
        clean_value(value)
    ) == value


def test_clean_list():

    value = ["zone1", "zone2"]

    assert json.loads(
        clean_value(value)
    ) == value


def test_empty_dataframe():

    assert save_incidents(pd.DataFrame()) == 0


# Sample incident data

@pytest.fixture
def sample_incident():

    return pd.DataFrame([{
        "incident_key": "TEST:001",
        "type": "Earthquake",
        "title": "Test Earthquake",
        "location": "California",
        "latitude": 34.05,
        "longitude": -118.24,
        "severity": "Unclassified",
        "magnitude": 4.5,
        "magnitude_unit": "Earthquake magnitude",
        "timestamp": pd.Timestamp(
            "2024-01-01T00:00:00Z"
        ),
        "source": "USGS",
        "geometry": {
            "type": "Point",
            "coordinates": [-118.24, 34.05]
        },
        "affected_zones": []
    }])


# Isolated PostgreSQL test environment

@pytest.fixture
def test_connection(monkeypatch):

    engine = incident_storage.engine

    with engine.connect() as connection:

        transaction = connection.begin()

        try:

            connection.execute(text("""
                CREATE TEMP TABLE incidents (
                    id BIGSERIAL PRIMARY KEY,
                    incident_key TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    location TEXT,
                    latitude DOUBLE PRECISION,
                    longitude DOUBLE PRECISION,
                    severity TEXT,
                    magnitude DOUBLE PRECISION,
                    magnitude_unit TEXT,
                    timestamp TIMESTAMPTZ,
                    source TEXT NOT NULL,
                    geometry JSONB,
                    affected_zones JSONB,
                    first_seen TIMESTAMPTZ DEFAULT NOW(),
                    last_seen TIMESTAMPTZ DEFAULT NOW()
                ) ON COMMIT DROP;
            """))

            connection.execute(text("""
                SET LOCAL search_path TO pg_temp;
            """))

            class TemporaryEngine:

                @contextmanager
                def begin(self):

                    with connection.begin_nested():
                        yield connection

            monkeypatch.setattr(
                incident_storage,
                "engine",
                TemporaryEngine()
            )

            yield connection

        finally:

            transaction.rollback()


# Database insertion test

def test_insert_incident(
    test_connection,
    sample_incident
):

    assert save_incidents(sample_incident) == 1

    row = test_connection.execute(
        text("SELECT * FROM pg_temp.incidents")
    ).mappings().one()

    assert row["incident_key"] == "TEST:001"
    assert row["magnitude"] == 4.5
    assert row["location"] == "California"
    assert row["source"] == "USGS"


# Duplicate prevention test

def test_duplicate_prevention(
    test_connection,
    sample_incident
):

    save_incidents(sample_incident)
    save_incidents(sample_incident)
    save_incidents(sample_incident)

    count = test_connection.execute(
        text("SELECT COUNT(*) FROM pg_temp.incidents")
    ).scalar()

    assert count == 1


# Existing incident update test

def test_update_existing_incident(
    test_connection,
    sample_incident
):

    save_incidents(sample_incident)

    sample_incident["magnitude"] = 6.5

    save_incidents(sample_incident)

    row = test_connection.execute(
        text("SELECT * FROM pg_temp.incidents")
    ).mappings().one()

    assert row["magnitude"] == 6.5


# First-seen timestamp preservation

def test_first_seen_preserved(
    test_connection,
    sample_incident
):

    save_incidents(sample_incident)

    original = test_connection.execute(
        text("""
            SELECT first_seen
            FROM pg_temp.incidents
        """)
    ).scalar()

    sample_incident["magnitude"] = 5.5

    save_incidents(sample_incident)

    updated = test_connection.execute(
        text("""
            SELECT first_seen
            FROM pg_temp.incidents
        """)
    ).scalar()

    assert original == updated


# Last-seen timestamp synchronization

def test_last_seen_updated(
    test_connection,
    sample_incident
):

    save_incidents(sample_incident)

    original = test_connection.execute(
        text("""
            UPDATE pg_temp.incidents
            SET last_seen = NOW() - INTERVAL '1 day'
            RETURNING last_seen
        """)
    ).scalar()

    save_incidents(sample_incident)

    updated = test_connection.execute(
        text("""
            SELECT last_seen
            FROM pg_temp.incidents
        """)
    ).scalar()

    assert updated > original


# JSONB storage test

def test_geometry_storage(
    test_connection,
    sample_incident
):

    save_incidents(sample_incident)

    geometry = test_connection.execute(
        text("""
            SELECT geometry
            FROM pg_temp.incidents
        """)
    ).scalar()

    assert geometry["type"] == "Point"

    assert geometry["coordinates"] == [
        -118.24, 34.05
    ]


# Missing optional data test

def test_missing_optional_values(
    test_connection,
    sample_incident
):

    sample_incident["magnitude"] = None
    sample_incident["geometry"] = None

    save_incidents(sample_incident)

    row = test_connection.execute(
        text("SELECT * FROM pg_temp.incidents")
    ).mappings().one()

    assert row["magnitude"] is None
    assert row["geometry"] is None


# Transaction rollback test

def test_transaction_rollback(
    test_connection,
    sample_incident
):

    from sqlalchemy.exc import IntegrityError

    invalid = sample_incident.copy()

    invalid["incident_key"] = "TEST:002"
    invalid["title"] = None

    combined = pd.concat(
        [sample_incident, invalid],
        ignore_index=True
    )

    with pytest.raises(IntegrityError):

        save_incidents(combined)

    count = test_connection.execute(
        text("SELECT COUNT(*) FROM pg_temp.incidents")
    ).scalar()

    assert count == 0
