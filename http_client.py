
import time
import logging
import requests


logger = logging.getLogger("AEGIS.HTTP")

RETRYABLE_STATUS_CODES = {
    429, 500, 502, 503, 504
}

MAX_ATTEMPTS = 3
BACKOFF_FACTOR = 1


def resilient_get(url, **kwargs):

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:

            response = requests.get(
                url,
                **kwargs
            )

            response.raise_for_status()

            return response

        except requests.RequestException as error:

            retryable = isinstance(
                error,
                (
                    requests.ConnectionError,
                    requests.Timeout
                )
            )

            if isinstance(error, requests.HTTPError):

                response = error.response

                retryable = (
                    response is not None
                    and response.status_code
                    in RETRYABLE_STATUS_CODES
                )

            if not retryable or attempt == MAX_ATTEMPTS:

                raise

            delay = BACKOFF_FACTOR * (
                2 ** (attempt - 1)
            )

            logger.warning(
                "External request failed. "
                "Attempt %s/%s. Retrying in %ss.",
                attempt,
                MAX_ATTEMPTS,
                delay
            )

            time.sleep(delay)
