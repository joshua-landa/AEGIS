
import time
import logging

from threading import Lock


logger = logging.getLogger("AEGIS.MapCache")

CACHE_TTL = 120

_cache = {}
_lock = Lock()


def get_cached_map(key):

    with _lock:

        entry = _cache.get(key)

        if entry is None:

            return None

        if time.monotonic() >= entry["expires"]:

            del _cache[key]

            return None

        logger.info(
            "Geographic cache hit: %s",
            key
        )

        return entry["data"]


def set_cached_map(key, data):

    with _lock:

        _cache[key] = {
            "data": data,
            "expires": (
                time.monotonic() + CACHE_TTL
            )
        }

    logger.info(
        "Geographic cache updated: %s",
        key
    )


def clear_map_cache():

    with _lock:

        _cache.clear()
