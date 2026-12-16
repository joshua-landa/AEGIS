
import gzip
import json

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.middleware.gzip import GZipMiddleware
from shapely.geometry import shape

import map_cache

from geometry_utils import simplify_geometry


# =====================================
# GEOMETRY SIMPLIFICATION
# =====================================

@pytest.fixture
def polygon():

    return {
        "type": "Polygon",
        "coordinates": [[
            [0, 0],
            [0.25, 0],
            [0.5, 0],
            [0.75, 0],
            [1, 0],
            [1, 1],
            [0, 1],
            [0, 0]
        ]]
    }


def test_point_preserved():

    point = {
        "type": "Point",
        "coordinates": [-118.24, 34.05]
    }

    assert simplify_geometry(point) == point


def test_polygon_simplification(polygon):

    result = simplify_geometry(polygon)

    assert len(result["coordinates"][0]) < (
        len(polygon["coordinates"][0])
    )


def test_polygon_remains_valid(polygon):

    result = simplify_geometry(polygon)

    assert shape(result).is_valid
    assert result["type"] == "Polygon"


def test_polygon_area_preserved(polygon):

    original = shape(polygon)
    simplified = shape(
        simplify_geometry(polygon)
    )

    assert simplified.area == pytest.approx(
        original.area
    )


def test_original_geometry_unchanged(polygon):

    original = json.dumps(polygon)

    simplify_geometry(polygon)

    assert json.dumps(polygon) == original


def test_multipolygon_preserved(polygon):

    geometry = {
        "type": "MultiPolygon",
        "coordinates": [
            polygon["coordinates"]
        ]
    }

    result = simplify_geometry(geometry)

    assert result["type"] == "MultiPolygon"
    assert shape(result).is_valid


def test_missing_geometry():

    assert simplify_geometry(None) is None


def test_invalid_geometry():

    geometry = {
        "type": "Polygon",
        "coordinates": []
    }

    assert simplify_geometry(geometry) == geometry


# =====================================
# GEOGRAPHIC CACHE
# =====================================

@pytest.fixture
def clean_cache():

    map_cache.clear_map_cache()

    yield

    map_cache.clear_map_cache()


def test_cache_miss(clean_cache):

    assert map_cache.get_cached_map(
        "all"
    ) is None


def test_cache_hit(clean_cache):

    payload = b'{"features":[]}'

    map_cache.set_cached_map(
        "all", payload
    )

    assert map_cache.get_cached_map(
        "all"
    ) == payload


def test_independent_cache_categories(clean_cache):

    map_cache.set_cached_map(
        "Earthquake", b"earthquakes"
    )

    map_cache.set_cached_map(
        "Weather", b"weather"
    )

    assert map_cache.get_cached_map(
        "Earthquake"
    ) == b"earthquakes"

    assert map_cache.get_cached_map(
        "Weather"
    ) == b"weather"

    assert map_cache.get_cached_map(
        "Wildfire"
    ) is None


def test_cache_expiration(clean_cache, monkeypatch):

    monkeypatch.setattr(
        map_cache, "CACHE_TTL", -1
    )

    map_cache.set_cached_map(
        "all", b"expired"
    )

    assert map_cache.get_cached_map(
        "all"
    ) is None


def test_cache_clear(clean_cache):

    map_cache.set_cached_map(
        "all", b"data"
    )

    map_cache.clear_map_cache()

    assert map_cache.get_cached_map(
        "all"
    ) is None


def test_cache_replacement(clean_cache):

    map_cache.set_cached_map(
        "all", b"old"
    )

    map_cache.set_cached_map(
        "all", b"new"
    )

    assert map_cache.get_cached_map(
        "all"
    ) == b"new"


# =====================================
# HTTP COMPRESSION
# =====================================

@pytest.fixture
def compression_client():

    app = FastAPI()

    app.add_middleware(
        GZipMiddleware,
        minimum_size=1000,
        compresslevel=5
    )

    @app.get("/large")
    def large_response():

        return {"data": "AEGIS" * 2000}

    @app.get("/small")
    def small_response():

        return {"status": "online"}

    with TestClient(app) as client:

        yield client


def test_large_response_compressed(
    compression_client
):

    response = compression_client.get(
        "/large",
        headers={"Accept-Encoding": "gzip"}
    )

    assert response.status_code == 200

    assert response.headers[
        "Content-Encoding"
    ] == "gzip"

    assert response.json()["data"] == (
        "AEGIS" * 2000
    )


def test_small_response_not_compressed(
    compression_client
):

    response = compression_client.get(
        "/small",
        headers={"Accept-Encoding": "gzip"}
    )

    assert "Content-Encoding" not in (
        response.headers
    )


def test_uncompressed_response_supported(
    compression_client
):

    response = compression_client.get(
        "/large",
        headers={"Accept-Encoding": "identity"}
    )

    assert response.status_code == 200

    assert "Content-Encoding" not in (
        response.headers
    )


def test_compression_reduces_payload():

    payload = json.dumps({
        "data": "AEGIS" * 2000
    }).encode("utf-8")

    compressed = gzip.compress(
        payload,
        compresslevel=5
    )

    assert len(compressed) < len(payload)

    assert gzip.decompress(
        compressed
    ) == payload
