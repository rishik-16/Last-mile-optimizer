"""
Dynamic TSP with Cheapest Insertion + 2-opt local search.

When a new order arrives mid-route, we find the cheapest position
to insert it rather than recomputing from scratch (O(n) per insert
vs O(n²) full recompute). Then 2-opt cleans up any crossings.
"""
from __future__ import annotations
from typing import List, Tuple
from dsa.spatial.geohash_index import haversine_km


Stop = Tuple[float, float]  # (lat, lng)


def _dist(a: Stop, b: Stop) -> float:
    return haversine_km(a[0], a[1], b[0], b[1])


def cheapest_insertion(route: List[Stop], new_stop: Stop) -> List[Stop]:
    """
    Insert new_stop at the position that adds minimum extra distance.

    Cost of inserting between stop[i] and stop[i+1]:
        delta = dist(i, new) + dist(new, i+1) - dist(i, i+1)

    Time: O(n)
    """
    if not route:
        return [new_stop]
    if len(route) == 1:
        return [route[0], new_stop]

    best_cost = float("inf")
    best_pos = 1

    for i in range(len(route) - 1):
        cost = (
            _dist(route[i], new_stop)
            + _dist(new_stop, route[i + 1])
            - _dist(route[i], route[i + 1])
        )
        if cost < best_cost:
            best_cost = cost
            best_pos = i + 1

    new_route = route[:best_pos] + [new_stop] + route[best_pos:]
    return two_opt(new_route)


def two_opt(route: List[Stop], max_iterations: int = 100) -> List[Stop]:
    """
    2-opt local search: repeatedly swap two edges if it reduces total distance.
    Eliminates crossing paths. Runs until no improvement found.

    Time: O(n²) per pass, but converges fast in practice.
    """
    if len(route) < 4:
        return route

    best = route[:]
    best_dist = _route_distance(best)
    improved = True
    iterations = 0

    while improved and iterations < max_iterations:
        improved = False
        iterations += 1
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best)):
                if j - i == 1:
                    continue
                # Reverse the segment between i and j
                candidate = best[:i] + best[i:j][::-1] + best[j:]
                d = _route_distance(candidate)
                if d < best_dist - 1e-10:
                    best = candidate
                    best_dist = d
                    improved = True

    return best


def or_opt(route: List[Stop], segment_size: int = 2) -> List[Stop]:
    """
    Or-opt: move segments of 1, 2, or 3 consecutive stops to better positions.
    Often finds improvements 2-opt misses.
    """
    if len(route) <= segment_size + 2:
        return route

    best = route[:]
    best_dist = _route_distance(best)
    improved = True

    while improved:
        improved = False
        for i in range(len(best) - segment_size):
            segment = best[i : i + segment_size]
            remaining = best[:i] + best[i + segment_size :]

            for j in range(1, len(remaining)):
                candidate = remaining[:j] + segment + remaining[j:]
                d = _route_distance(candidate)
                if d < best_dist - 1e-10:
                    best = candidate
                    best_dist = d
                    improved = True
                    break
            if improved:
                break

    return best


def _route_distance(route: List[Stop]) -> float:
    """Total route distance in km."""
    return sum(_dist(route[i], route[i + 1]) for i in range(len(route) - 1))


def nearest_neighbor_route(stops: List[Stop], start: Stop) -> List[Stop]:
    """
    Greedy nearest-neighbor heuristic for initial route construction.
    O(n²) — used to build baseline before cheapest-insertion or 2-opt.
    """
    unvisited = list(stops)
    route = [start]
    current = start

    while unvisited:
        nearest = min(unvisited, key=lambda s: _dist(current, s))
        route.append(nearest)
        unvisited.remove(nearest)
        current = nearest

    return route
