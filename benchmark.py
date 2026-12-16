
import time
import statistics
import requests

API_URL = "http://127.0.0.1:8001"
ITERATIONS = 10

ENDPOINTS = {
    "Health Check": "/health",
    "Global Statistics": "/statistics",
    "Incident Records": "/incidents?limit=50",
    "California Search": "/incidents?search=California",
    "Earthquake Filter": "/incidents?incident_type=Earthquake",
    "Historical Analytics": "/analytics/history",
    "Geographic Data": "/incidents/map",
    "Priority Feed": "/incidents/priority"
}


def benchmark_endpoint(name, endpoint):

    durations = []
    sizes = []
    failures = 0

    for _ in range(ITERATIONS):

        start = time.perf_counter()

        try:

            response = requests.get(
                API_URL + endpoint,
                timeout=60
            )

            response.raise_for_status()

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            durations.append(elapsed)
            sizes.append(len(response.content))

        except requests.RequestException as error:

            failures += 1
            print(f"Request failed: {error}")

    print(f"\n{name}")
    print("-" * 45)

    if durations:

        print(
            f"Average: {statistics.mean(durations):.2f} ms"
        )

        print(
            f"Median: {statistics.median(durations):.2f} ms"
        )

        print(f"Fastest: {min(durations):.2f} ms")
        print(f"Slowest: {max(durations):.2f} ms")

        print(
            f"Response size: "
            f"{statistics.mean(sizes) / 1024:.2f} KB"
        )

    print(
        f"Successful requests: "
        f"{len(durations)}/{ITERATIONS}"
    )

    print(f"Failed requests: {failures}")


if __name__ == "__main__":

    print("=" * 45)
    print("AEGIS API PERFORMANCE BENCHMARK")
    print("=" * 45)

    for name, endpoint in ENDPOINTS.items():

        benchmark_endpoint(name, endpoint)

    print("\nBenchmark complete.")
