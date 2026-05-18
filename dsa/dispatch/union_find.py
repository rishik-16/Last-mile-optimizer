"""
Union-Find (Disjoint Set Union) for zone cluster management.

Used to track which delivery zones are saturated (too many agents)
vs starved (too few agents). When zones are adjacent and share agents,
we union them into one cluster for balanced rebalancing decisions.
"""
from __future__ import annotations
from typing import Dict, List, Set, Tuple


class UnionFind:
    """Path-compressed, rank-unioned DSU. O(α(n)) per operation."""

    def __init__(self, zones: List[str]):
        self.parent: Dict[str, str] = {z: z for z in zones}
        self.rank: Dict[str, int] = {z: 0 for z in zones}
        self.size: Dict[str, int] = {z: 1 for z in zones}

    def find(self, zone: str) -> str:
        """Path compression."""
        if self.parent[zone] != zone:
            self.parent[zone] = self.find(self.parent[zone])
        return self.parent[zone]

    def union(self, a: str, b: str) -> bool:
        """Union by rank. Returns True if actually merged."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True

    def connected(self, a: str, b: str) -> bool:
        return self.find(a) == self.find(b)

    def clusters(self) -> Dict[str, Set[str]]:
        """Return mapping from cluster root → set of member zones."""
        groups: Dict[str, Set[str]] = {}
        for zone in self.parent:
            root = self.find(zone)
            groups.setdefault(root, set()).add(zone)
        return groups


class ZoneBalancer:
    """
    Tracks agent supply and order demand per zone.
    Uses UnionFind to cluster adjacent zones for rebalancing.

    Saturation states:
        saturated  → agents > 2× demand → push agents to adjacent zones
        balanced   → agents ≈ demand
        starved    → demand > 2× agents → pull agents from adjacent zones
    """

    SATURATED_RATIO = 2.0
    STARVED_RATIO = 0.5

    def __init__(self, zones: List[str], adjacency: Dict[str, List[str]]):
        self.zones = zones
        self.adjacency = adjacency  # zone_id → list of adjacent zone_ids
        self.agent_count: Dict[str, int] = {z: 0 for z in zones}
        self.demand: Dict[str, float] = {z: 0.0 for z in zones}
        self._dsu = UnionFind(zones)

    def update_agents(self, zone_id: str, count: int) -> None:
        self.agent_count[zone_id] = count

    def update_demand(self, zone_id: str, demand: float) -> None:
        """demand = predicted orders in next 30 minutes."""
        self.demand[zone_id] = demand

    def saturation_state(self, zone_id: str) -> str:
        demand = max(self.demand.get(zone_id, 1), 1)
        agents = self.agent_count.get(zone_id, 0)
        ratio = agents / demand
        if ratio >= self.SATURATED_RATIO:
            return "saturated"
        elif ratio <= self.STARVED_RATIO:
            return "starved"
        return "balanced"

    def rebalancing_actions(self) -> List[Tuple[str, str, int]]:
        """
        Returns list of (from_zone, to_zone, num_agents) rebalancing moves.
        Moves agents from saturated zones to adjacent starved zones.
        """
        actions = []
        for zone in self.zones:
            if self.saturation_state(zone) == "starved":
                for adj in self.adjacency.get(zone, []):
                    if self.saturation_state(adj) == "saturated":
                        surplus = self.agent_count[adj] - int(self.demand[adj])
                        deficit = int(self.demand[zone]) - self.agent_count[zone]
                        to_move = min(surplus, deficit, 3)  # max 3 at a time
                        if to_move > 0:
                            actions.append((adj, zone, to_move))
        return actions

    def all_zone_stats(self) -> List[Dict]:
        return [
            {
                "zone_id": z,
                "agents": self.agent_count[z],
                "demand": self.demand[z],
                "state": self.saturation_state(z),
            }
            for z in self.zones
        ]
