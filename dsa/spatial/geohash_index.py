"""
Geohash-based spatial index for O(1) agent lookup by zone.

DSA Core: Converts lat/lng to geohash string. Adjacent cell lookup
gives all agents within ~1-2km without brute-force O(N) scan.
"""
import pygeohash as pgh
from collections import defaultdict
from typing import List, Tuple, Optional
import math


# Geohash precision → approximate cell size
# precision=5 → ~4.9km x 4.9km
# precision=6 → ~1.2km x 0.6km  ← used for agent dispatch
# precision=7 → ~152m x 152m
PRECISION = 6

# Neighbor offsets in geohash space (approximated by lat/lng offsets)
# Each geohash cell has 8 neighbors
NEIGHBOR_DELTAS = [
    (-1, -1), (-1, 0), (-1, 1),
    (0,  -1),          (0,  1),
    (1,  -1), (1,  0), (1,  1),
]

# Approximate degrees per geohash cell at precision=6
LAT_PER_CELL = 0.0055    # ~600m
LNG_PER_CELL = 0.011     # ~600m


class GeohashIndex:
    """
    Inverted index: geohash_cell → set of agent IDs.
    Supports O(1) insert/delete, O(k) neighbor lookup
    where k = number of agents in nearby cells (typically small).
    """

    def __init__(self, precision: int = PRECISION):
        self.precision = precision
        # cell_hash → set of agent_ids
        self._index: dict[str, set] = defaultdict(set)
        # agent_id → current cell_hash (for fast removal)
        self._agent_cells: dict[str, str] = {}

    def encode(self, lat: float, lng: float) -> str:
        return pgh.encode(lat, lng, precision=self.precision)

    def insert(self, agent_id: str, lat: float, lng: float) -> str:
        cell = self.encode(lat, lng)
        # Remove from old cell if moved
        old_cell = self._agent_cells.get(agent_id)
        if old_cell and old_cell != cell:
            self._index[old_cell].discard(agent_id)
        self._index[cell].add(agent_id)
        self._agent_cells[agent_id] = cell
        return cell

    def remove(self, agent_id: str) -> None:
        cell = self._agent_cells.pop(agent_id, None)
        if cell:
            self._index[cell].discard(agent_id)

    def get_cell(self, agent_id: str) -> Optional[str]:
        return self._agent_cells.get(agent_id)

    def agents_in_cell(self, cell: str) -> set:
        return self._index.get(cell, set())

    def neighbors(self, lat: float, lng: float, radius_cells: int = 1) -> List[str]:
        """
        Return geohash cells within radius_cells of (lat, lng).
        radius_cells=1 → 3x3 grid = ~2km search radius at precision=6
        """
        base_cell = self.encode(lat, lng)
        cells = {base_cell}

        for dr in range(-radius_cells, radius_cells + 1):
            for dc in range(-radius_cells, radius_cells + 1):
                adj_lat = lat + dr * LAT_PER_CELL
                adj_lng = lng + dc * LNG_PER_CELL
                cells.add(self.encode(adj_lat, adj_lng))

        return list(cells)

    def nearby_agents(
        self, lat: float, lng: float, radius_cells: int = 1
    ) -> List[str]:
        """Return all agent IDs within radius_cells of position."""
        cells = self.neighbors(lat, lng, radius_cells)
        result = []
        for cell in cells:
            result.extend(self._index.get(cell, set()))
        return result

    def zone_agent_counts(self) -> dict[str, int]:
        """Returns agent count per geohash cell — for heatmap/zone balancing."""
        return {cell: len(agents) for cell, agents in self._index.items() if agents}

    def __len__(self) -> int:
        return len(self._agent_cells)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(dlng / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))
