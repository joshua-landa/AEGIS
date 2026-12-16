
import time
import requests

URL = "http://127.0.0.1:8001/incidents/map"

print("\nAEGIS MAP PERFORMANCE BENCHMARK")

with requests.Session() as session:

    for encoding in ["identity", "gzip"]:

        print(f"\nEncoding: {encoding}")
        print("-" * 40)

        for i in range(5):

            start = time.perf_counter()

            with session.get(
                URL,
                headers={
                    "Accept-Encoding": encoding
                },
                stream=True,
                timeout=120
            ) as response:

                response.raise_for_status()

                payload = response.raw.read(
                    decode_content=False
                )

                elapsed = (
                    time.perf_counter() - start
                ) * 1000

                size = len(payload) / (1024 ** 2)

                print(f"\nRequest {i + 1}")
                print(f"Time: {elapsed:.2f} ms")
                print(f"Transfer size: {size:.3f} MiB")
                print(
                    "Cache:",
                    response.headers.get("X-Cache")
                )
                print(
                    "Compression:",
                    response.headers.get(
                        "Content-Encoding",
                        "None"
                    )
                )
