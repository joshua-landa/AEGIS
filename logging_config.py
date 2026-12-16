
import json
import logging

from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):

    def format(self, record):

        entry = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage()
        }

        if record.exc_info:

            entry["exception"] = (
                self.formatException(record.exc_info)
            )

        return json.dumps(entry)


def configure_logging():

    handler = logging.StreamHandler()

    handler.setFormatter(
        JSONFormatter()
    )

    root = logging.getLogger()

    root.setLevel(logging.INFO)
    root.handlers.clear()
    root.addHandler(handler)
