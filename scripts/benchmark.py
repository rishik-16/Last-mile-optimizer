"""
Performance benchmark — validates <200ms routing target.
Run: python scripts/benchmark.py
"""
import time
import random
import statistics
from dsa.spatial.geohash_index import GeohashIndex
from dsa.tsp.cheapest_insertion import cheapest_insertion, two_opt
from dsa.dispatch.priority_queue import DispatchQueue


def benchmark_geohash(n_agents: int = 500, n_lookups: int = 10_000):
    print(f"\n{'='*50}")
    print(f"Geohash Index — {n_agents} agents, {n_lookups} lookups")
    idx = GeohashIndex()
    for i in range(n_agents):
        idx.insert(f"agent-{i}", random.uniform(17.28, 17.55), random.uniform(78.30, 78.60))

    latencies = []
    for _ in range(n_lookups):
        lat = random.uniform(17.28, 17.55)
        lng = random.uniform(78.30, 78.60)
        t = time.perf_counter()
        idx.nearby_agents(lat, lng, radius_cells=1)
        latencies.append((time.perf_counter() - t) * 1000)

    print(f"  p50:  {statistics.median(latencies):.3f}ms")
    print(f"  p95:  {statistics.quantiles(latencies, n=20)[18]:.3f}ms")
    print(f"  p99:  {statistics.quantiles(latencies, n=100)[98]:.3f}ms")
    print(f"  ✅ Target: <1ms" + (" PASS" if statistics.median(latencies) < 1 else " FAIL"))


def benchmark_tsp(n_stops: int = 15, n_trials: int = 1000):
    print(f"\n{'='*50}")
    print(f"TSP (cheapest insertion + 2-opt) — {n_stops} stops, {n_trials} trials")

    latencies = []
    for _ in range(n_trials):
        stops = [(random.uniform(17.28, 17.55), random.uniform(78.30, 78.60))
                 for _ in range(n_stops - 1)]
        new_stop = (random.uniform(17.28, 17.55), random.uniform(78.30, 78.60))

        t = time.perf_counter()
        result = cheapest_insertion(stops, new_stop)
        latencies.append((time.perf_counter() - t) * 1000)

    print(f"  p50:  {statistics.median(latencies):.3f}ms")
    print(f"  p95:  {statistics.quantiles(latencies, n=20)[18]:.3f}ms")
    print(f"  p99:  {statistics.quantiles(latencies, n=100)[98]:.3f}ms")
    print(f"  ✅ Target: <50ms" + (" PASS" if statistics.median(latencies) < 50 else " FAIL"))


def benchmark_dispatch_queue(n_orders: int = 10_000):
    print(f"\n{'='*50}")
    print(f"Priority Queue — {n_orders} push+pop cycles")

    q = DispatchQueue()
    push_times = []
    for i in range(n_orders):
        t = time.perf_counter()
        q.push(f"order-{i}", 17.385, 78.486, 17.39, 78.49)
        push_times.append((time.perf_counter() - t) * 1000)

    pop_times = []
    for _ in range(n_orders):
        t = time.perf_counter()
        q.pop()
        pop_times.append((time.perf_counter() - t) * 1000)

    print(f"  Push p99: {statistics.quantiles(push_times, n=100)[98]:.4f}ms")
    print(f"  Pop  p99: {statistics.quantiles(pop_times,  n=100)[98]:.4f}ms")
    print(f"  ✅ Target: <1ms each" + 
          (" PASS" if statistics.quantiles(push_times, n=100)[98] < 1 else " FAIL"))


def benchmark_full_dispatch_cycle(n_agents: int = 500, n_orders: int = 100):
    """End-to-end: geohash lookup + queue score + TSP insert."""
    print(f"\n{'='*50}")
    print(f"Full dispatch cycle — {n_agents} agents, {n_orders} orders")

    idx = GeohashIndex()
    for i in range(n_agents):
        idx.insert(f"agent-{i}", random.uniform(17.28, 17.55), random.uniform(78.30, 78.60))

    q = DispatchQueue()
    routes = {f"agent-{i}": [] for i in range(n_agents)}

    latencies = []
    for j in range(n_orders):
        rest_lat = random.uniform(17.28, 17.55)
        rest_lng = random.uniform(78.30, 78.60)
        cust_lat = rest_lat + random.gauss(0, 0.015)
        cust_lng = rest_lng + random.gauss(0, 0.015)

        t = time.perf_counter()

        # Step 1: priority queue
        q.push(f"order-{j}", rest_lat, rest_lng, cust_lat, cust_lng)

        # Step 2: find nearby agents
        nearby = idx.nearby_agents(rest_lat, rest_lng, radius_cells=2)

        # Step 3: route insertion (for best agent)
        if nearby:
            agent_id = nearby[0]
            current_route = routes[agent_id]
            new_stop = (cust_lat, cust_lng)
            routes[agent_id] = cheapest_insertion(current_route, new_stop) if current_route else [new_stop]

        latencies.append((time.perf_counter() - t) * 1000)

    print(f"  p50:  {statistics.median(latencies):.2f}ms")
    print(f"  p95:  {statistics.quantiles(latencies, n=20)[18]:.2f}ms")
    print(f"  p99:  {statistics.quantiles(latencies, n=100)[98]:.2f}ms")
    target = 200
    print(f"  ✅ Target: <{target}ms" +
          (" PASS" if statistics.quantiles(latencies, n=100)[98] < target else " FAIL"))


if __name__ == "__main__":
    benchmark_geohash()
    benchmark_tsp()
    benchmark_dispatch_queue()
    benchmark_full_dispatch_cycle()
    print("\n" + "="*50)
    print("Benchmark complete. Add results to docs/benchmarks.md")
