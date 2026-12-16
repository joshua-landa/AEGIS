
import pytest

from unittest.mock import MagicMock

import database
import database_indexes


# Mock database engine

@pytest.fixture
def mock_engine(monkeypatch):

    engine = MagicMock()

    monkeypatch.setattr(
        database,
        "engine",
        engine
    )

    monkeypatch.setattr(
        database_indexes,
        "engine",
        engine
    )

    return engine


# =====================================
# DATABASE CONNECTION
# =====================================

def test_database_connection(
    mock_engine,
    capsys
):

    connection = (
        mock_engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.scalar.return_value = (
        "PostgreSQL 17"
    )

    database.test_connection()

    connection.execute.assert_called_once()

    query = str(
        connection.execute.call_args.args[0]
    )

    assert "SELECT version()" in query

    output = capsys.readouterr().out

    assert "Successfully connected" in output
    assert "PostgreSQL 17" in output


def test_connection_failure(mock_engine):

    mock_engine.connect.side_effect = (
        ConnectionError("Database unavailable")
    )

    with pytest.raises(ConnectionError):

        database.test_connection()


# =====================================
# DATABASE TABLE INITIALIZATION
# =====================================

def test_create_tables(mock_engine, capsys):

    database.create_tables()

    connection = (
        mock_engine.begin.return_value
        .__enter__.return_value
    )

    connection.execute.assert_called_once()

    query = str(
        connection.execute.call_args.args[0]
    )

    assert "CREATE TABLE IF NOT EXISTS incidents" in query
    assert "incident_key TEXT UNIQUE NOT NULL" in query
    assert "geometry JSONB" in query
    assert "affected_zones JSONB" in query
    assert "first_seen TIMESTAMPTZ" in query
    assert "last_seen TIMESTAMPTZ" in query

    output = capsys.readouterr().out

    assert "Incident table created successfully" in output


def test_table_creation_failure(mock_engine):

    connection = (
        mock_engine.begin.return_value
        .__enter__.return_value
    )

    connection.execute.side_effect = RuntimeError(
        "Table creation failed"
    )

    with pytest.raises(RuntimeError):

        database.create_tables()


# =====================================
# DATABASE INDEX DEFINITIONS
# =====================================

@pytest.mark.parametrize(
    "index_name",
    [
        "idx_incidents_type",
        "idx_incidents_timestamp",
        "idx_incidents_type_timestamp",
        "idx_incidents_first_seen",
        "idx_incidents_last_seen",
        "idx_incidents_magnitude",
        "idx_incidents_affected_zones"
    ]
)
def test_index_definition(index_name):

    assert any(
        f"CREATE INDEX IF NOT EXISTS {index_name} "
        in " ".join(query.split())
        for query in database_indexes.INDEXES
    )


def test_partial_earthquake_index():

    query = next(
        query
        for query in database_indexes.INDEXES
        if "idx_incidents_magnitude" in query
    )

    assert "magnitude DESC" in query
    assert "WHERE type = 'Earthquake'" in query


def test_jsonb_gin_index():

    query = next(
        query
        for query in database_indexes.INDEXES
        if "idx_incidents_affected_zones" in query
    )

    assert "USING GIN (affected_zones)" in query


# =====================================
# INDEX CREATION AND OPTIMIZATION
# =====================================

def test_create_indexes(mock_engine, capsys):

    database_indexes.create_indexes()

    connection = (
        mock_engine.begin.return_value
        .__enter__.return_value
    )

    calls = connection.execute.call_args_list

    assert len(calls) == (
        len(database_indexes.INDEXES) + 1
    )

    for call in calls[:-1]:

        query = str(call.args[0])

        assert "CREATE INDEX IF NOT EXISTS" in query

    assert str(calls[-1].args[0]).strip() == (
        "ANALYZE incidents;"
    )

    output = capsys.readouterr().out

    assert "Database optimization complete" in output


def test_index_creation_failure(mock_engine):

    connection = (
        mock_engine.begin.return_value
        .__enter__.return_value
    )

    connection.execute.side_effect = RuntimeError(
        "Index creation failed"
    )

    with pytest.raises(RuntimeError):

        database_indexes.create_indexes()

    assert connection.execute.call_count == 1
