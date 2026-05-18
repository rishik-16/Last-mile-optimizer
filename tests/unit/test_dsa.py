"""Unit tests for DSA core — run with pytest tests/unit/"""
import pytest
from dsa.spatial.geohash_index import GeohashIndex, haversine_km
from dsa.tsp.cheapest_insertion import cheapest_insertion, two_opt, _route_distance
from dsa.dispatch.priority_queue import DispatchQueue
from dsa.dispatch.union_find import UnionFind, ZoneBalancer


# ── Geohash Index ─────────────────────────────────────────────────────────────
class TestGeohashIndex:
    def test_insert_and_lookup(self):
        idx = GeohashIndex()
        cell = idx.insert("agent-1", 17.385, 78.486)
        assert "agent-1" in idx.agents_in_cell(cell)

    def test_position_update_removes_from_old_cell(self):
        idx = GeohashIndex()
        idx.insert("agent-1", 17.385, 78.486)
        old_cell = idx.get_cell("agent-1")
        idx.insert("agent-1", 17.440, 78.448)
        new_cell = idx.get_cell("agent-1")
        assert old_cell != new_cell
        assert "agent-1" not in idx.agents_in_cell(old_cell)

    def test_nearby_agents(self):
        idx = GeohashIndex()
        idx.insert("a1", 17.385, 78.486)
        idx.insert("a2", 17.386, 78.487)   # same cell
        idx.insert("a3", 17.500, 78.550)   # far away
        nearby = idx.nearby_agents(17.385, 78.486, radius_cells=1)
        assert "a1" in nearby
        assert "a2" in nearby
        assert "a3" not in nearby

    def test_remove_agent(self):
        idx = GeohashIndex()
        idx.insert("agent-1", 17.385, 78.486)
        idx.remove("agent-1")
        assert len(idx) == 0

    def test_haversine(self):
        # Hyderabad to approx 1km north
        d = haversine_km(17.385, 78.486, 17.394, 78.486)
        assert 0.9 < d < 1.1


# ── TSP ───────────────────────────────────────────────────────────────────────
class TestTSP:
    def test_cheapest_insertion_adds_stop(self):
        route = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
        new_stop = (0.5, 0.0)
        result = cheapest_insertion(route, new_stop)
        assert new_stop in result
        assert len(result) == 4

    def test_cheapest_insertion_empty_route(self):
        result = cheapest_insertion([], (1.0, 1.0))
        assert result == [(1.0, 1.0)]

    def test_two_opt_improves_or_maintains(self):
        # Crossing route: should be improved by 2-opt
        route = [(0, 0), (1, 1), (0, 1), (1, 0)]
        optimized = two_opt(route)
        assert _route_distance(optimized) <= _route_distance(route) + 1e-9

    def test_two_opt_single_stop(self):
        route = [(0, 0)]
        assert two_opt(route) == [(0, 0)]


# ── Priority Queue ───────────────────────────────────────────────────────────
class TestPriorityQueue:
    def test_push_and_pop(self):
        q = DispatchQueue()
        q.push("order-1", 0, 0, 1, 1, sla_minutes=45)
        entry = q.pop()
        assert entry.order_id == "order-1"

    def test_cancelled_order_skipped(self):
        q = DispatchQueue()
        q.push("order-1", 0, 0, 1, 1)
        q.push("order-2", 0, 0, 1, 1)
        q.cancel("order-1")
        entry = q.pop()
        assert entry.order_id == "order-2"

    def test_pop_empty_returns_none(self):
        q = DispatchQueue()
        assert q.pop() is None

    def test_premium_customer_higher_priority(self):
        q = DispatchQueue()
        q.push("standard", 0, 0, 1, 1, customer_tier=1)
        q.push("vip", 0, 0, 1, 1, customer_tier=3)
        first = q.pop()
        assert first.order_id == "vip"


# ── Union-Find ───────────────────────────────────────────────────────────────
class TestUnionFind:
    def test_find_initially_self(self):
        uf = UnionFind(["A", "B", "C"])
        assert uf.find("A") == "A"

    def test_union_connects(self):
        uf = UnionFind(["A", "B", "C"])
        uf.union("A", "B")
        assert uf.connected("A", "B")
        assert not uf.connected("A", "C")

    def test_clusters(self):
        uf = UnionFind(["A", "B", "C", "D"])
        uf.union("A", "B")
        uf.union("C", "D")
        clusters = uf.clusters()
        assert len(clusters) == 2


class TestZoneBalancer:
    def test_saturation_states(self):
        adj = {"Z1": ["Z2"], "Z2": ["Z1"]}
        zb = ZoneBalancer(["Z1", "Z2"], adj)
        zb.update_agents("Z1", 10)
        zb.update_demand("Z1", 3)
        zb.update_agents("Z2", 0)
        zb.update_demand("Z2", 5)
        assert zb.saturation_state("Z1") == "saturated"
        assert zb.saturation_state("Z2") == "starved"

    def test_rebalancing_action_generated(self):
        adj = {"Z1": ["Z2"], "Z2": ["Z1"]}
        zb = ZoneBalancer(["Z1", "Z2"], adj)
        zb.update_agents("Z1", 10)
        zb.update_demand("Z1", 2)
        zb.update_agents("Z2", 0)
        zb.update_demand("Z2", 5)
        actions = zb.rebalancing_actions()
        assert len(actions) > 0
        assert actions[0][0] == "Z1"  # from saturated
        assert actions[0][1] == "Z2"  # to starved
