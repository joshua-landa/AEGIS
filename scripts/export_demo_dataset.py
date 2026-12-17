"""
Export a sanitized, representative snapshot of stored AEGIS incidents
for the static public demo
(frontend/src/data/demo/snapshot/aegis-demo-dataset.json).

Safety:
- Runs inside a READ ONLY transaction; nothing in the database changes.
- Selects an explicit allowlist of public fields that came from the
  USGS, NWS and NASA EONET public feeds. No credentials, environment
  values, logs or internal tables are read or written.

Sampling (deterministic for a given database state and seed):
- Earthquakes: every stored record.
- Weather alerts: stratified by severity, proportional allocation.
  NWS "Test Message" transmissions are excluded.
- Fire events: stratified by event year, proportional allocation.

Usage (from the repository root, with the usual DB_* settings in .env):
    python scripts/export_demo_dataset.py
    python scripts/export_demo_dataset.py --weather 900 --wildfires 1200  # larger sample
"""

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shapely.geometry import mapping, shape  # noqa: E402
from sqlalchemy import text  # noqa: E402

from database import engine  # noqa: E402
from priority import calculate_priority, get_priority_level  # noqa: E402


SCHEMA_VERSION = 1
DEFAULT_SEED = 20261217
OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "frontend" / "src" / "data" / "demo" / "snapshot"
    / "aegis-demo-dataset.json"
)

# Geometry reduction for browser performance (degrees).
ZONE_TOLERANCE = 0.03
COORDINATE_DECIMALS = 2

# The only incident columns that may leave the database.
PUBLIC_FIELDS = [
    "incident_key",
    "type",
    "title",
    "location",
    "latitude",
    "longitude",
    "severity",
    "magnitude",
    "magnitude_unit",
    "timestamp",
    "source",
    "first_seen",
]

SOURCES = [
    {
        "name": "USGS",
        "dataset": "USGS Earthquake Hazards Program, real-time GeoJSON feeds",
        "url": "https://earthquake.usgs.gov/earthquakes/feed/",
        "terms": "U.S. Government public domain",
    },
    {
        "name": "NWS",
        "dataset": "National Weather Service (NOAA) active alerts API",
        "url": "https://www.weather.gov/documentation/services-web-api",
        "terms": "U.S. Government public domain",
    },
    {
        "name": "NASA EONET",
        "dataset": "NASA Earth Observatory Natural Event Tracker (EONET) v3, wildfires category",
        "url": "https://eonet.gsfc.nasa.gov/",
        "terms": "NASA open data; event sources are credited by EONET",
    },
]


def round_coordinates(value):
    if isinstance(value, (list, tuple)):
        if value and isinstance(value[0], (int, float)):
            return [round(float(v), COORDINATE_DECIMALS) for v in value]
        return [round_coordinates(item) for item in value]
    return value


def reduce_geometry(geometry):
    """Simplify a polygon geometry and round its coordinates."""

    if not isinstance(geometry, dict):
        return None

    if geometry.get("type") not in ("Polygon", "MultiPolygon"):
        return None

    try:
        original = shape(geometry)
        if original.is_empty:
            return None
        simplified = original.simplify(
            ZONE_TOLERANCE, preserve_topology=True
        )
        if simplified.is_empty or simplified.geom_type not in (
            "Polygon", "MultiPolygon"
        ):
            simplified = original
        result = mapping(simplified)
    except Exception:
        return None

    return {
        "type": result["type"],
        "coordinates": round_coordinates(result["coordinates"]),
    }


def allocate(strata, target, floor):
    """Proportional allocation with a small floor per stratum."""

    total = sum(len(rows) for rows in strata.values())
    if total <= target:
        return {key: len(rows) for key, rows in strata.items()}

    # Every stratum first gets its floor, so rare classes (for example
    # "Extreme" weather) stay visible; the rest is split proportionally.
    quotas = {key: min(len(rows), floor) for key, rows in strata.items()}
    remaining = target - sum(quotas.values())
    capacity = {key: len(strata[key]) - quotas[key] for key in strata}
    spare = sum(capacity.values())

    remainders = []
    for key in strata:
        exact = capacity[key] * remaining / spare if spare else 0
        quotas[key] += math.floor(exact)
        remainders.append((exact - math.floor(exact), str(key), key))

    leftover = target - sum(quotas.values())
    for _, _, key in sorted(remainders, reverse=True):
        if leftover <= 0:
            break
        if quotas[key] < len(strata[key]):
            quotas[key] += 1
            leftover -= 1

    return quotas


def stratified_sample(rows, key, target, floor, rng):
    strata = defaultdict(list)
    for row in rows:
        strata[key(row)].append(row)

    for stratum in strata.values():
        stratum.sort(key=lambda row: row["incident_key"])

    quotas = allocate(strata, target, floor)
    selected = []
    for name in sorted(strata, key=str):
        selected.extend(rng.sample(strata[name], quotas[name]))
    return selected


def iso(value):
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


def finite(value):
    if value is None:
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def export(weather_target, wildfire_target, seed):
    rng = random.Random(seed)
    columns = ", ".join(PUBLIC_FIELDS)

    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))

        rows = [
            dict(row)
            for row in connection.execute(text(f"""
                SELECT {columns},
                       geometry,
                       affected_zones
                FROM incidents
                ORDER BY incident_key
            """)).mappings().all()
        ]

        zone_rows = connection.execute(text("""
            SELECT zone_url, geometry
            FROM weather_zone_cache
            WHERE geometry IS NOT NULL
        """)).mappings().all()

        database_counts = {
            row["type"]: row["count"]
            for row in connection.execute(text("""
                SELECT type, COUNT(*) AS count
                FROM incidents GROUP BY type
            """)).mappings().all()
        }

        connection.rollback()

    zone_cache = {row["zone_url"]: row["geometry"] for row in zone_rows}

    earthquakes = [r for r in rows if r["type"] == "Earthquake"]
    # NWS test transmissions are not hazards; leave them out of the demo.
    weather = stratified_sample(
        [
            r for r in rows
            if r["type"] == "Weather" and r["title"] != "Test Message"
        ],
        key=lambda r: r["severity"] or "Unknown",
        target=weather_target,
        floor=10,
        rng=rng,
    )
    wildfires = stratified_sample(
        [r for r in rows if r["type"] == "Wildfire"],
        key=lambda r: r["timestamp"].year if r["timestamp"] else 0,
        target=wildfire_target,
        floor=5,
        rng=rng,
    )

    zones = {}
    zone_ids = {}
    incidents = []

    for row in sorted(
        earthquakes + weather + wildfires,
        key=lambda r: r["incident_key"],
    ):
        record = {
            "incident_key": row["incident_key"],
            "type": row["type"],
            "title": row["title"],
            "location": row["location"],
            "latitude": finite(row["latitude"]),
            "longitude": finite(row["longitude"]),
            "severity": row["severity"],
            "magnitude": finite(row["magnitude"]),
            "magnitude_unit": row["magnitude_unit"],
            "timestamp": iso(row["timestamp"]),
            "first_seen": iso(row["first_seen"]),
            "source": row["source"],
        }

        score = calculate_priority({
            "type": row["type"],
            "magnitude": record["magnitude"]
            if record["magnitude"] is not None else math.nan,
            "severity": row["severity"],
        })
        record["priority_score"] = score
        record["priority_level"] = (
            get_priority_level(score) if score is not None else None
        )

        if row["type"] == "Weather":
            polygon = reduce_geometry(row["geometry"])
            if polygon:
                record["geometry"] = polygon
            else:
                refs = []
                for url in dict.fromkeys(row["affected_zones"] or []):
                    if url not in zone_ids:
                        reduced = reduce_geometry(zone_cache.get(url))
                        if reduced is None:
                            continue
                        zone_ids[url] = f"z{len(zone_ids)}"
                        zones[zone_ids[url]] = reduced
                    refs.append(zone_ids[url])
                if refs:
                    record["zones"] = refs

        incidents.append(record)

    first_seen = [r["first_seen"] for r in incidents if r["first_seen"]]
    generated = datetime.now(timezone.utc).replace(microsecond=0)

    counts = defaultdict(int)
    for record in incidents:
        counts[record["type"]] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "snapshot": {
            "generated_at": iso(generated),
            "recorded_from": min(first_seen) if first_seen else None,
            "recorded_through": max(first_seen) if first_seen else None,
            "seed": seed,
            "database_counts": {
                "Earthquake": database_counts.get("Earthquake", 0),
                "Weather": database_counts.get("Weather", 0),
                "Wildfire": database_counts.get("Wildfire", 0),
            },
            "sample_counts": {
                "Earthquake": counts["Earthquake"],
                "Weather": counts["Weather"],
                "Wildfire": counts["Wildfire"],
            },
            "sampling": (
                "All stored earthquakes; weather alerts (excluding NWS "
                "test messages) stratified by severity and fire "
                "events stratified by event year, "
                "with proportional allocation and a fixed seed. Zone "
                f"polygons simplified at {ZONE_TOLERANCE} degrees and "
                f"rounded to {COORDINATE_DECIMALS} decimals."
            ),
        },
        "sources": SOURCES,
        "zones": zones,
        "incidents": incidents,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weather", type=int, default=800)
    parser.add_argument("--wildfires", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    dataset = export(args.weather, args.wildfires, args.seed)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        dataset, separators=(",", ":"), allow_nan=False,
        ensure_ascii=False,
    )
    args.output.write_text(payload, encoding="utf-8")

    snapshot = dataset["snapshot"]
    print(f"Wrote {args.output} ({len(payload.encode()):,} bytes)")
    print(f"Sample counts: {snapshot['sample_counts']}")
    print(f"Database counts: {snapshot['database_counts']}")
    print(f"Zone geometries: {len(dataset['zones']):,}")


if __name__ == "__main__":
    main()
