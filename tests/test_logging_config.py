
import json
import logging
import sys

import pandas as pd
import pytest

from datetime import datetime
from unittest.mock import Mock

from logging_config import (
    JSONFormatter,
    configure_logging
)

import ingestion_service


# =====================================
# STRUCTURED LOGGING FORMAT
# =====================================

def create_record(level, message):

    return logging.LogRecord(
        name="AEGIS.Test",
        level=level,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None
    )


def test_valid_json_output():

    formatter = JSONFormatter()

    record = create_record(
        logging.INFO,
        "Test message"
    )

    result = json.loads(
        formatter.format(record)
    )

    assert isinstance(result, dict)
    assert result["message"] == "Test message"


def test_required_log_fields():

    formatter = JSONFormatter()

    record = create_record(
        logging.INFO,
        "Test message"
    )

    result = json.loads(
        formatter.format(record)
    )

    assert set(result.keys()) == {
        "timestamp",
        "level",
        "logger",
        "message"
    }


@pytest.mark.parametrize(
    "level, expected",
    [
        (logging.DEBUG, "DEBUG"),
        (logging.INFO, "INFO"),
        (logging.WARNING, "WARNING"),
        (logging.ERROR, "ERROR"),
        (logging.CRITICAL, "CRITICAL")
    ]
)
def test_log_levels(level, expected):

    formatter = JSONFormatter()

    record = create_record(
        level,
        "Test message"
    )

    result = json.loads(
        formatter.format(record)
    )

    assert result["level"] == expected


def test_utc_timestamp():

    formatter = JSONFormatter()

    record = create_record(
        logging.INFO,
        "Timestamp test"
    )

    result = json.loads(
        formatter.format(record)
    )

    timestamp = datetime.fromisoformat(
        result["timestamp"]
    )

    assert timestamp.utcoffset().total_seconds() == 0


def test_logger_name():

    formatter = JSONFormatter()

    record = create_record(
        logging.INFO,
        "Logger test"
    )

    result = json.loads(
        formatter.format(record)
    )

    assert result["logger"] == "AEGIS.Test"


def test_exception_logging():

    formatter = JSONFormatter()

    try:

        raise RuntimeError(
            "Simulated system failure"
        )

    except RuntimeError:

        record = create_record(
            logging.ERROR,
            "Operation failed"
        )

        record.exc_info = sys.exc_info()

    result = json.loads(
        formatter.format(record)
    )

    assert "exception" in result

    assert "RuntimeError" in result["exception"]

    assert "Simulated system failure" in (
        result["exception"]
    )


def test_special_characters():

    formatter = JSONFormatter()

    message = 'Alert: "Flood warning"\nCalifornia'

    record = create_record(
        logging.INFO,
        message
    )

    result = json.loads(
        formatter.format(record)
    )

    assert result["message"] == message


# =====================================
# LOGGING CONFIGURATION
# =====================================

def test_configure_logging(monkeypatch):

    root = logging.RootLogger(logging.WARNING)

    monkeypatch.setattr(
        "logging_config.logging",
        Mock(
            getLogger=Mock(return_value=root),
            StreamHandler=logging.StreamHandler,
            INFO=logging.INFO
        )
    )

    configure_logging()

    assert root.level == logging.INFO

    assert len(root.handlers) == 1

    assert isinstance(
        root.handlers[0].formatter,
        JSONFormatter
    )

    root.handlers[0].close()



# =====================================
# DATA SOURCE FAILURE REPORTING
# =====================================

def test_source_failure_logged(monkeypatch):

    data = pd.DataFrame([
        {
            "type": "Earthquake",
            "magnitude": 5.2
        }
    ])

    loader = Mock(
        return_value=(
            data,
            {"NASA": "Connection timeout"}
        )
    )

    storage = Mock(return_value=1)
    logger = Mock()

    monkeypatch.setattr(
        ingestion_service,
        "load_incidents",
        loader
    )

    monkeypatch.setattr(
        ingestion_service,
        "save_incidents",
        storage
    )

    monkeypatch.setattr(
        ingestion_service,
        "logger",
        logger
    )

    result = ingestion_service.collect_incidents()

    assert result is True

    storage.assert_called_once()

    logger.warning.assert_any_call(
        "Data source %s failed: %s",
        "NASA",
        "Connection timeout"
    )


def test_multiple_source_failures(monkeypatch):

    loader = Mock(
        return_value=(
            pd.DataFrame(),
            {
                "USGS": "Timeout",
                "NWS": "Service unavailable",
                "NASA": "Connection failure"
            }
        )
    )

    logger = Mock()
    storage = Mock()

    monkeypatch.setattr(
        ingestion_service,
        "load_incidents",
        loader
    )

    monkeypatch.setattr(
        ingestion_service,
        "save_incidents",
        storage
    )

    monkeypatch.setattr(
        ingestion_service,
        "logger",
        logger
    )

    result = ingestion_service.collect_incidents()

    assert result is False

    storage.assert_not_called()

    logger.warning.assert_any_call(
        "Data source %s failed: %s",
        "USGS",
        "Timeout"
    )

    logger.warning.assert_any_call(
        "Data source %s failed: %s",
        "NWS",
        "Service unavailable"
    )

    logger.warning.assert_any_call(
        "Data source %s failed: %s",
        "NASA",
        "Connection failure"
    )
