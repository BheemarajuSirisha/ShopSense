import sys
import time
import random
import concurrent.futures
from typing import List, Dict, Tuple
import numpy as np
from starlette.testclient import TestClient

from api.main import app
from api.cache import data_cache
from api.forecast_routes import load_forecast_model

# Simulated request endpoints and weights
ENDPOINTS = [
    ("/analytics/revenue", 5),
    ("/analytics/vendor-performance", 4),
    ("/analytics/benchmark", 4),
    ("/analytics/customers", 3),
    ("/forecast/{month}", 4),
    ("/recommend/{customer_id}", 4),
    ("/health", 2),
]


def resolve_endpoint(template: str) -> str:
    if "{month}" in template:
        return template.replace("{month}", str(random.randint(1, 12)))
    if "{customer_id}" in template:
        return template.replace("{customer_id}", str(random.randint(1, 150)))
    return template


def execute_request(client: TestClient, path_template: str) -> Tuple[str, int, float, bool]:
    actual_path = resolve_endpoint(path_template)
    start_time = time.perf_counter()
    try:
        response = client.get(actual_path)
        latency_ms = (time.perf_counter() - start_time) * 1000.0
        success = (response.status_code == 200)
        return path_template, response.status_code, latency_ms, success
    except Exception:
        latency_ms = (time.perf_counter() - start_time) * 1000.0
        return path_template, 500, latency_ms, False


def run_benchmark(
    total_requests: int = 600,
    concurrency: int = 20,
    p95_threshold_ms: float = 300.0
) -> Dict[str, any]:
    print("=" * 70)
    print("🚀 ShopSense Marketplace Analytics – Performance & Load Benchmark")
    print(f"   Target Requests: {total_requests} | Simulated Concurrent Users: {concurrency}")
    print(f"   Mentor Acceptance SLA: p95 latency < {p95_threshold_ms}ms")
    print("=" * 70)

    # 1. Warm-up and cache initialization
    print("🔄 Ensuring in-memory cache and forecasting model are pre-warmed...")
    data_cache.ensure_loaded()
    load_forecast_model()

    client = TestClient(app)

    # Pre-build request list based on task weights
    weighted_pool = []
    for endpoint, weight in ENDPOINTS:
        weighted_pool.extend([endpoint] * weight)

    request_targets = [random.choice(weighted_pool) for _ in range(total_requests)]
    results: List[Tuple[str, int, float, bool]] = []

    wall_start = time.perf_counter()

    def worker_task(batch_targets: List[str]) -> List[Tuple[str, int, float, bool]]:
        batch_results = []
        for t in batch_targets:
            res = execute_request(client, t)
            batch_results.append(res)
        return batch_results

    # Distribute requests across concurrent workers
    chunks = np.array_split(request_targets, concurrency)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(worker_task, list(chunk)) for chunk in chunks if len(chunk) > 0]
        for f in concurrent.futures.as_completed(futures):
            results.extend(f.result())

    wall_duration = time.perf_counter() - wall_start
    throughput = len(results) / wall_duration if wall_duration > 0 else 0.0

    # Metrics calculation
    latencies = [r[2] for r in results]
    successes = sum(1 for r in results if r[3])
    failures = len(results) - successes
    error_rate = (failures / len(results)) * 100.0 if results else 0.0

    p50 = float(np.percentile(latencies, 50))
    p90 = float(np.percentile(latencies, 90))
    p95 = float(np.percentile(latencies, 95))
    p99 = float(np.percentile(latencies, 99))
    mean_lat = float(np.mean(latencies))
    min_lat = float(np.min(latencies))
    max_lat = float(np.max(latencies))

    # Per-endpoint breakdown
    endpoint_stats = {}
    for ep, _ in ENDPOINTS:
        ep_lats = [r[2] for r in results if r[0] == ep]
        if ep_lats:
            endpoint_stats[ep] = {
                "count": len(ep_lats),
                "p50": round(float(np.percentile(ep_lats, 50)), 2),
                "p95": round(float(np.percentile(ep_lats, 95)), 2),
                "mean": round(float(np.mean(ep_lats)), 2),
            }

    print("\n📊 PER-ENDPOINT LATENCY BREAKDOWN:")
    print("-" * 70)
    print(f"{'Endpoint':<32} {'Requests':<10} {'p50 (ms)':<12} {'p95 (ms)':<12}")
    print("-" * 70)
    for ep, stats in endpoint_stats.items():
        print(f"{ep:<32} {stats['count']:<10} {stats['p50']:<12.2f} {stats['p95']:<12.2f}")
    print("-" * 70)

    print("\n🎯 AGGREGATE PERFORMANCE METRICS:")
    print(f"   Total Requests:      {len(results)}")
    print(f"   Successful:          {successes} ({100.0 - error_rate:.2f}%)")
    print(f"   Errors / Failures:   {failures} ({error_rate:.2f}%)")
    print(f"   Total Wall Time:     {wall_duration:.2f} seconds")
    print(f"   Throughput:          {throughput:.1f} req/sec")
    print(f"   Min Latency:         {min_lat:.2f} ms")
    print(f"   Mean Latency:        {mean_lat:.2f} ms")
    print(f"   p50 (Median):        {p50:.2f} ms")
    print(f"   p90 Latency:         {p90:.2f} ms")
    print(f"   p95 Latency:         {p95:.2f} ms")
    print(f"   p99 Latency:         {p99:.2f} ms")
    print(f"   Max Latency:         {max_lat:.2f} ms")

    meets_sla = (p95 < p95_threshold_ms) and (error_rate == 0.0)
    print("\n" + "=" * 70)
    if meets_sla:
        print(f"✅ ACCEPTANCE CRITERIA MET: p95 latency is {p95:.2f}ms (< {p95_threshold_ms}ms target) with 0 errors!")
    else:
        print(f"❌ ACCEPTANCE CRITERIA FAILED: p95 latency is {p95:.2f}ms (threshold: {p95_threshold_ms}ms)")
    print("=" * 70 + "\n")

    return {
        "total_requests": len(results),
        "throughput": round(throughput, 1),
        "p50_ms": round(p50, 2),
        "p90_ms": round(p90, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
        "meets_sla": meets_sla,
        "endpoint_stats": endpoint_stats
    }


if __name__ == "__main__":
    report = run_benchmark(total_requests=600, concurrency=20, p95_threshold_ms=300.0)
    if not report["meets_sla"]:
        sys.exit(1)
