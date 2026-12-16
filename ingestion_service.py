
import argparse
import logging
import time
import pandas as pd

from logging_config import configure_logging    
from incidents import load_incidents
from incident_storage import save_incidents
from zone_cache import (
    create_zone_table,
    populate_zone_cache
)


INGESTION_INTERVAL = 300
ZONE_CACHE_INTERVAL = 900
ZONE_BATCH_SIZE = 50


configure_logging()

logger = logging.getLogger("AEGIS")


def collect_incidents():

    start = time.monotonic()

    logger.info("Starting incident collection")

    try:

        # Clear the loader cache if one exists
        if hasattr(load_incidents, "clear"):
            load_incidents.clear()

        result = load_incidents()

        # Support loaders returning data and source status
        if isinstance(result, tuple):

            df, errors = result

            for source, error in errors.items():

                logger.warning(
                    "Data source %s failed: %s",
                    source,
                    error
                )

        else:

            df = result

        if not isinstance(df, pd.DataFrame):
            raise TypeError(
                "Expected an incident DataFrame"
            )

        if df.empty:

            logger.warning(
                "No incident records retrieved"
            )

            return False

        logger.info(
            "Retrieved %s incident records",
            len(df)
        )

        if "type" in df.columns:

            for incident_type, count in (
                df["type"].value_counts().items()
            ):

                logger.info(
                    "%s: %s",
                    incident_type,
                    count
                )

        save_incidents(df)

        logger.info(
            "Database synchronization call completed"
        )

        logger.info(
            "Collection duration: %.2f seconds",
            time.monotonic() - start
        )

        return True

    except Exception:

        logger.exception(
            "Incident collection failed"
        )

        return False


def synchronize_weather_zones():

    logger.info(
        "Starting weather zone synchronization"
    )

    try:

        populate_zone_cache(
            limit=ZONE_BATCH_SIZE
        )

        logger.info(
            "Weather zone synchronization completed"
        )

        return True

    except Exception:

        logger.exception(
            "Weather zone synchronization failed"
        )

        return False


def run_service(once=False):

    logger.info(
        "AEGIS ingestion service starting"
    )

    create_zone_table()

    if once:

        incidents_ok = collect_incidents()
        zones_ok = synchronize_weather_zones()

        return 0 if incidents_ok and zones_ok else 1

    next_ingestion = time.monotonic()
    next_zone_sync = time.monotonic()

    try:

        while True:

            now = time.monotonic()

            if now >= next_ingestion:

                collect_incidents()

                next_ingestion = (
                    time.monotonic()
                    + INGESTION_INTERVAL
                )

            if time.monotonic() >= next_zone_sync:

                synchronize_weather_zones()

                next_zone_sync = (
                    time.monotonic()
                    + ZONE_CACHE_INTERVAL
                )

            time.sleep(1)

    except KeyboardInterrupt:

        logger.info(
            "AEGIS ingestion service stopped"
        )

    return 0


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="AEGIS automated ingestion service"
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single collection cycle"
    )

    args = parser.parse_args()

    raise SystemExit(
        run_service(once=args.once)
    )
