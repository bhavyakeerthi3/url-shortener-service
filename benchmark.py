"""
Benchmark Script — measures requests/sec and latency
Run this AFTER starting app.py to get your resume metrics!

Usage:
    python benchmark.py

Output example:
    Shorten  — 1000 requests | Avg: 1.2ms | Throughput: 823 req/s
    Redirect — 1000 requests | Avg: 0.8ms | Throughput: 1243 req/s
"""

import requests
import time
import statistics

BASE_URL = "http://localhost:5000"
NUM_REQUESTS = 1000

TEST_URLS = [
    f"https://example.com/page/{i}/very/long/path?query=param&id={i}"
    for i in range(NUM_REQUESTS)
]


def benchmark_shorten():
    print(f"\n[Benchmark] POST /shorten — {NUM_REQUESTS} requests")
    latencies = []
    short_codes = []

    for url in TEST_URLS:
        start = time.perf_counter()
        response = requests.post(
            f"{BASE_URL}/shorten",
            json={"long_url": url}
        )
        end = time.perf_counter()

        if response.status_code == 201:
            latencies.append((end - start) * 1000)  # ms
            short_codes.append(response.json()["short_code"])

    avg_ms = statistics.mean(latencies)
    p99_ms = sorted(latencies)[int(len(latencies) * 0.99)]
    throughput = 1000 / avg_ms * 1000  # req/s approx

    print(f"  Successful : {len(latencies)}/{NUM_REQUESTS}")
    print(f"  Avg Latency: {avg_ms:.2f}ms")
    print(f"  P99 Latency: {p99_ms:.2f}ms")
    print(f"  Throughput : ~{throughput:.0f} req/s")

    return short_codes


def benchmark_redirect(short_codes):
    print(f"\n[Benchmark] GET /<code> — {len(short_codes)} requests")
    latencies = []

    for code in short_codes:
        start = time.perf_counter()
        # Don't follow redirect, just measure lookup speed
        response = requests.get(
            f"{BASE_URL}/{code}",
            allow_redirects=False
        )
        end = time.perf_counter()

        if response.status_code == 302:
            latencies.append((end - start) * 1000)

    avg_ms = statistics.mean(latencies)
    p99_ms = sorted(latencies)[int(len(latencies) * 0.99)]
    throughput = 1000 / avg_ms * 1000

    print(f"  Successful : {len(latencies)}/{len(short_codes)}")
    print(f"  Avg Latency: {avg_ms:.2f}ms")
    print(f"  P99 Latency: {p99_ms:.2f}ms")
    print(f"  Throughput : ~{throughput:.0f} req/s")


if __name__ == "__main__":
    print("=" * 50)
    print("  URL Shortener Benchmark")
    print("=" * 50)

    try:
        requests.get(f"{BASE_URL}/health")
    except Exception:
        print("\n[ERROR] App not running. Start with: python app.py")
        exit(1)

    short_codes = benchmark_shorten()
    benchmark_redirect(short_codes)

    print("\n[Done] Use these numbers in your resume bullets!")
