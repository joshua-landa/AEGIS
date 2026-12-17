import importlib.util
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

from database import engine


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "export_demo_dataset.py"
spec = importlib.util.spec_from_file_location("export_demo_dataset", SCRIPT)
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


ALLOWED_RECORD_FIELDS = {
    "incident_key", "type", "title", "location", "latitude", "longitude",
    "severity", "magnitude", "magnitude_unit", "timestamp", "first_seen",
    "source", "priority_score", "priority_level", "geometry", "zones",
}


def square(size=1.0):
    return {
        "type": "Polygon",
        "coordinates": [[
            [0, 0], [size, 0.0001], [size, size],
            [0.00001, size], [0, 0],
        ]],
    }


def test_round_coordinates_nested():
    assert exporter.round_coordinates([[1.23456, 2.34567]]) == [[1.23, 2.35]]
    assert exporter.round_coordinates("text") == "text"


def test_reduce_geometry_simplifies_polygons():
    reduced = exporter.reduce_geometry(square())
    assert reduced["type"] == "Polygon"
    for x, y in reduced["coordinates"][0]:
        assert round(x, 2) == x and round(y, 2) == y


def test_reduce_geometry_rejects_other_shapes():
    assert exporter.reduce_geometry(None) is None
    assert exporter.reduce_geometry({"type": "Point", "coordinates": [1, 2]}) is None
    assert exporter.reduce_geometry({"type": "Polygon", "coordinates": []}) is None
    assert exporter.reduce_geometry({"type": "Polygon", "coordinates": "bad"}) is None


def test_reduce_geometry_keeps_tiny_polygons():
    tiny = {
        "type": "Polygon",
        "coordinates": [[[0, 0], [0.001, 0], [0.001, 0.001], [0, 0]]],
    }
    assert exporter.reduce_geometry(tiny)["type"] == "Polygon"


def test_allocate_is_proportional_with_floor_and_exact_total():
    strata = {"Minor": list(range(1000)), "Severe": list(range(300)), "Extreme": list(range(4))}
    quotas = exporter.allocate(strata, target=100, floor=10)

    assert sum(quotas.values()) == 100
    assert quotas["Extreme"] == 4
    assert quotas["Minor"] > quotas["Severe"] > quotas["Extreme"]


def test_allocate_keeps_everything_when_small():
    strata = {"a": [1, 2], "b": [3]}
    assert exporter.allocate(strata, target=10, floor=1) == {"a": 2, "b": 1}


def test_stratified_sample_is_deterministic():
    rows = [
        {"incident_key": f"K{i:03}", "severity": "Severe" if i % 3 else "Minor"}
        for i in range(90)
    ]

    first = exporter.stratified_sample(
        rows, key=lambda r: r["severity"], target=30, floor=2, rng=random.Random(7)
    )
    second = exporter.stratified_sample(
        list(reversed(rows)), key=lambda r: r["severity"], target=30, floor=2,
        rng=random.Random(7)
    )

    assert len(first) == 30
    assert [r["incident_key"] for r in first] == [r["incident_key"] for r in second]


def test_iso_and_finite():
    moment = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
    assert exporter.iso(moment) == "2026-12-17T12:00:00Z"
    assert exporter.iso(None) is None
    assert exporter.finite(float("nan")) is None
    assert exporter.finite(None) is None
    assert exporter.finite(4) == 4.0


def incident_count():
    with engine.connect() as connection:
        return connection.execute(text("SELECT COUNT(*) FROM incidents")).scalar()


def test_export_reads_only_approved_public_fields():
    before = incident_count()

    dataset = exporter.export(weather_target=50, wildfire_target=50, seed=1)

    assert incident_count() == before
    assert set(dataset) == {"schema_version", "snapshot", "sources", "zones", "incidents"}
    assert dataset["incidents"]

    for record in dataset["incidents"]:
        assert set(record) <= ALLOWED_RECORD_FIELDS
        for zone in record.get("zones", []):
            assert zone in dataset["zones"]

    sample = dataset["snapshot"]["sample_counts"]
    stored = dataset["snapshot"]["database_counts"]
    assert sum(sample.values()) == len(dataset["incidents"])
    for incident_type, count in sample.items():
        assert count <= stored[incident_type]

    payload = json.dumps(dataset)
    for forbidden in ("password", "DB_", "postgresql://", "localhost"):
        assert forbidden not in payload


def test_export_scores_priorities_with_backend_rules():
    dataset = exporter.export(weather_target=50, wildfire_target=50, seed=1)

    for record in dataset["incidents"]:
        if record["type"] == "Wildfire":
            assert record["priority_score"] is None
        if record["priority_score"] is not None:
            assert record["priority_level"] in {"Critical", "High", "Moderate", "Low"}


def test_main_writes_compact_json(tmp_path, monkeypatch, capsys):
    output = tmp_path / "snapshot.json"
    monkeypatch.setattr(sys, "argv", [
        "export_demo_dataset.py", "--weather", "10", "--wildfires", "10",
        "--output", str(output),
    ])

    exporter.main()

    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["schema_version"] == exporter.SCHEMA_VERSION
    assert "Wrote" in capsys.readouterr().out


def test_export_excludes_nws_test_messages():
    dataset = exporter.export(weather_target=500, wildfire_target=10, seed=1)
    assert all(
        record["title"] != "Test Message" for record in dataset["incidents"]
    )
