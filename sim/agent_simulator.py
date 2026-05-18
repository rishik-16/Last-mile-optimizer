"""
Agent simulator — moves N agents on the city road network.

Each agent follows its assigned route, updating position every
200ms. Position updates are published to Redis Streams for the
dispatch service and WebSocket dashboard.
"""
import asyncio
import random
import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class SimAgent:
    id: str
    lat: float
    lng: float
    status: str = "idle"           # idle | assigned | en_route_pickup | en_route_delivery
    route: List[Tuple[float, float]] = field(default_factory=list)
    route_idx: int = 0
    speed_kmh: float = 20.0        # avg speed with traffic
    deliveries: int = 0
    hours_active: float = 0.0


class AgentSimulator:
    """
    Simulates N delivery agents moving on city grid.
    Speed varies by time of day and random traffic factor.
    """

    HYDERABAD_BOUNDS = {
        "lat_min": 17.28, "lat_max": 17.55,
        "lng_min": 78.30, "lng_max": 78.60,
    }

    def __init__(self, n_agents: int, event_bus, update_hz: float = 5.0):
        self.n_agents = n_agents
        self.event_bus = event_bus
        self.update_interval = 1.0 / update_hz  # 200ms at 5Hz
        self.agents: Dict[str, SimAgent] = {}
        self._running = False
        self._init_agents()

    def _init_agents(self):
        """Scatter agents across Hyderabad with cluster bias."""
        from sim.order_generator import RESTAURANT_CLUSTERS
        b = self.HYDERABAD_BOUNDS

        for i in range(self.n_agents):
            # Bias toward restaurant clusters
            if random.random() < 0.7:
                cluster = random.choice(RESTAURANT_CLUSTERS)
                lat = cluster[0] + random.gauss(0, 0.03)
                lng = cluster[1] + random.gauss(0, 0.03)
            else:
                lat = random.uniform(b["lat_min"], b["lat_max"])
                lng = random.uniform(b["lng_min"], b["lng_max"])

            agent_id = f"agent-{i:04d}"
            self.agents[agent_id] = SimAgent(
                id=agent_id,
                lat=round(lat, 6),
                lng=round(lng, 6),
                speed_kmh=random.uniform(15, 30),
            )

    async def run(self):
        from api.services.event_bus import STREAM_AGENTS
        self._running = True

        while self._running:
            t_start = asyncio.get_event_loop().time()

            updates = []
            for agent in self.agents.values():
                self._step_agent(agent)
                updates.append({
                    "agent_id": agent.id,
                    "lat": agent.lat,
                    "lng": agent.lng,
                    "status": agent.status,
                })

            # Batch publish position update
            await self.event_bus.publish(
                STREAM_AGENTS, "agent_positions_batch", {"agents": updates}
            )

            # Also broadcast to WebSocket
            from api.ws.agent_stream import broadcast_agent_update
            await broadcast_agent_update(updates)

            # Maintain update rate
            elapsed = asyncio.get_event_loop().time() - t_start
            sleep_time = max(0, self.update_interval - elapsed)
            await asyncio.sleep(sleep_time)

    def _step_agent(self, agent: SimAgent):
        """Move agent one tick along its route."""
        if not agent.route or agent.route_idx >= len(agent.route):
            # Idle: small random drift
            if agent.status == "idle":
                agent.lat += random.gauss(0, 0.0001)
                agent.lng += random.gauss(0, 0.0001)
            return

        target_lat, target_lng = agent.route[agent.route_idx]
        dlat = target_lat - agent.lat
        dlng = target_lng - agent.lng
        dist = math.sqrt(dlat**2 + dlng**2)

        # How far can we move in one tick?
        # speed_kmh → degrees/sec ≈ speed/111 km per degree
        step = (agent.speed_kmh / 111_000) * self.update_interval * 1000

        if dist <= step:
            agent.lat = target_lat
            agent.lng = target_lng
            agent.route_idx += 1
            if agent.route_idx >= len(agent.route):
                agent.status = "idle"
                agent.deliveries += 1
                agent.route = []
                agent.route_idx = 0
        else:
            ratio = step / dist
            agent.lat += dlat * ratio
            agent.lng += dlng * ratio

    def assign_route(self, agent_id: str, route: List[Tuple[float, float]]):
        """Assign a route to an agent (called by dispatch service)."""
        if agent_id in self.agents:
            self.agents[agent_id].route = route
            self.agents[agent_id].route_idx = 0
            self.agents[agent_id].status = "en_route_pickup"

    def agent_snapshot(self) -> List[dict]:
        return [
            {
                "id": a.id, "lat": a.lat, "lng": a.lng,
                "status": a.status, "deliveries": a.deliveries,
            }
            for a in self.agents.values()
        ]

    def stop(self):
        self._running = False
