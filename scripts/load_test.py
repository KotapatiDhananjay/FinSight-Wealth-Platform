"""Small HTTP load test for the local FinSight API.

Start the API first:
    uvicorn api.main:app --host 127.0.0.1 --port 8000
Then run:
    python scripts/load_test.py --requests 100 --concurrency 10
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import statistics
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def call_api(url: str, payload: bytes, timeout: float) -> tuple[float, int]:
    request = Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urlopen(request, timeout=timeout) as response:
            response.read()
            status = response.status
    except HTTPError as exc:
        status = exc.code
    except (URLError, TimeoutError):
        status = 0
    return time.perf_counter() - start, status


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(int(round((len(ordered) - 1) * fraction)), len(ordered) - 1)
    return ordered[index]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000/optimize")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--profile", default="moderate")
    parser.add_argument("--capital", type=float, default=100000)
    args = parser.parse_args()

    if args.requests < 1 or args.concurrency < 1 or args.capital <= 0:
        parser.error("requests, concurrency and capital must be positive.")

    payload = json.dumps({
        "risk_profile": args.profile,
        "capital": args.capital,
    }).encode("utf-8")
    durations, statuses = [], []
    started = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [
            pool.submit(call_api, args.url, payload, args.timeout)
            for _ in range(args.requests)
        ]
        for future in as_completed(futures):
            duration, status = future.result()
            durations.append(duration)
            statuses.append(status)

    elapsed = time.perf_counter() - started
    successful = sum(200 <= status < 300 for status in statuses)
    print("\nFINSIGHT API LOAD TEST")
    print(f"Requests: {args.requests}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Successful responses: {successful}")
    print(f"Failed/non-2xx responses: {args.requests - successful}")
    print(f"Total elapsed: {elapsed:.3f}s")
    print(f"Throughput: {args.requests / elapsed:.2f} requests/s")
    print(f"Latency mean: {statistics.mean(durations) * 1000:.2f} ms")
    print(f"Latency p50: {percentile(durations, 0.50) * 1000:.2f} ms")
    print(f"Latency p95: {percentile(durations, 0.95) * 1000:.2f} ms")
    print(f"Latency max: {max(durations) * 1000:.2f} ms")
    if successful != args.requests:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
