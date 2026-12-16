
import pandas as pd
import pytest

from unittest.mock import Mock

import ingestion_service as service


# Simulated incident records

@pytest.fixture
def sample_data():

    return pd.DataFrame([
        {
            "incident_key": "TEST:001",
            "type": "Earthquake",
            "magnitude": 5.2
        },
        {
            "incident_key": "TEST:002",
            "type": "Weather",
            "severity": "Severe"
        }
    ])


# Mock external services

@pytest.fixture
def mock_services(monkeypatch, sample_data):

    loader = Mock(
        return_value=(sample_data, {})
    )

    storage = Mock(return_value=2)
    zones = Mock()
    create_table = Mock()

    monkeypatch.setattr(
        service, "load_incidents", loader
    )

    monkeypatch.setattr(
        service, "save_incidents", storage
    )

    monkeypatch.setattr(
        service, "populate_zone_cache", zones
    )

    monkeypatch.setattr(
        service, "create_zone_table", create_table
    )

    return loader, storage, zones, create_table


# Successful collection

def test_successful_collection(mock_services):

    loader, storage, _, _ = mock_services

    assert service.collect_incidents() is True

    loader.assert_called_once()
    storage.assert_called_once()


# Verify data passed to storage

def test_database_synchronization(
    mock_services,
    sample_data
):

    _, storage, _, _ = mock_services

    service.collect_incidents()

    saved_data = storage.call_args.args[0]

    pd.testing.assert_frame_equal(
        saved_data,
        sample_data
    )


# Direct DataFrame loader support

def test_direct_dataframe(
    mock_services,
    sample_data
):

    loader, storage, _, _ = mock_services

    loader.return_value = sample_data

    assert service.collect_incidents() is True

    storage.assert_called_once()


# Partial data source failure

def test_partial_source_failure(
    mock_services,
    sample_data
):

    loader, storage, _, _ = mock_services

    loader.return_value = (
        sample_data,
        {"NASA": "Source unavailable"}
    )

    assert service.collect_incidents() is True

    storage.assert_called_once()


# Empty dataset

def test_empty_collection(mock_services):

    loader, storage, _, _ = mock_services

    loader.return_value = (
        pd.DataFrame(), {}
    )

    assert service.collect_incidents() is False

    storage.assert_not_called()


# Invalid loader response

@pytest.mark.parametrize(
    "invalid_data",
    [None, "invalid", 123, []]
)
def test_invalid_collection(
    mock_services,
    invalid_data
):

    loader, storage, _, _ = mock_services

    loader.return_value = invalid_data

    assert service.collect_incidents() is False

    storage.assert_not_called()


# External source failure

def test_external_api_failure(mock_services):

    loader, storage, _, _ = mock_services

    loader.side_effect = ConnectionError(
        "Simulated API failure"
    )

    assert service.collect_incidents() is False

    storage.assert_not_called()


# Database connection failure

def test_database_failure(mock_services):

    _, storage, _, _ = mock_services

    storage.side_effect = ConnectionError(
        "Database unavailable"
    )

    assert service.collect_incidents() is False


# Cache invalidation

def test_cache_invalidation(mock_services):

    loader, _, _, _ = mock_services

    service.collect_incidents()

    loader.clear.assert_called_once()


# Successful weather zone synchronization

def test_weather_zone_sync(mock_services):

    _, _, zones, _ = mock_services

    assert (
        service.synchronize_weather_zones()
        is True
    )

    zones.assert_called_once_with(
        limit=service.ZONE_BATCH_SIZE
    )


# Weather zone synchronization failure

def test_weather_zone_failure(mock_services):

    _, _, zones, _ = mock_services

    zones.side_effect = RuntimeError(
        "Weather service unavailable"
    )

    assert (
        service.synchronize_weather_zones()
        is False
    )


# Single collection cycle exit codes

@pytest.mark.parametrize(
    "incidents_ok, zones_ok, expected",
    [
        (True, True, 0),
        (True, False, 1),
        (False, True, 1),
        (False, False, 1)
    ]
)
def test_single_cycle(
    monkeypatch,
    mock_services,
    incidents_ok,
    zones_ok,
    expected
):

    _, _, _, create_table = mock_services

    collect = Mock(return_value=incidents_ok)
    sync = Mock(return_value=zones_ok)

    monkeypatch.setattr(
        service, "collect_incidents", collect
    )

    monkeypatch.setattr(
        service, "synchronize_weather_zones", sync
    )

    assert service.run_service(
        once=True
    ) == expected

    create_table.assert_called_once()
    collect.assert_called_once()
    sync.assert_called_once()


# Verify configured intervals

def test_collection_intervals():

    assert service.INGESTION_INTERVAL == 300
    assert service.ZONE_CACHE_INTERVAL == 900
    assert service.ZONE_BATCH_SIZE == 50


# Verify actual scheduling behavior

def test_service_scheduling(
    monkeypatch,
    mock_services
):

    _, _, _, create_table = mock_services

    clock = {"now": 0}

    collect = Mock(return_value=True)
    sync = Mock(return_value=True)

    def fake_monotonic():

        return clock["now"]

    def fake_sleep(seconds):

        clock["now"] += seconds

        if clock["now"] > 901:

            raise KeyboardInterrupt

    monkeypatch.setattr(
        service, "collect_incidents", collect
    )

    monkeypatch.setattr(
        service, "synchronize_weather_zones", sync
    )

    monkeypatch.setattr(
        service.time, "monotonic", fake_monotonic
    )

    monkeypatch.setattr(
        service.time, "sleep", fake_sleep
    )

    assert service.run_service() == 0

    create_table.assert_called_once()

    assert collect.call_count == 4
    assert sync.call_count == 2


# Graceful shutdown

def test_graceful_shutdown(
    monkeypatch,
    mock_services
):

    monkeypatch.setattr(
        service.time,
        "sleep",
        Mock(side_effect=KeyboardInterrupt)
    )

    assert service.run_service() == 0
