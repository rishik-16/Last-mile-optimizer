"""
WebSocket — live agent position stream.
No auth required: it's a read-only public stream of simulation data.
"""
from __future__ import annotations
import asyncio
import json
import random
import math
from typing import Set
from fastapi import WebSocket, WebSocketDisconnect
from api.logging_config import get_logger
from api.middleware.metrics import websocket_connections

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)
        websocket_connections.set(len(self.active))
        logger.info("ws_connected", total=len(self.active))

    def disconnect(self, ws: WebSocket) -> None:
        self.active.discard(ws)
        websocket_connections.set(len(self.active))

    async def broadcast(self, data: dict) -> None:
        dead = set()
        payload = json.dumps(data)
        for ws in list(self.active):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()

# ── In-memory agent simulation ────────────────────────────────────────────────
HYDERABAD_CENTER = (17.385, 78.486)
NUM_AGENTS = 100  # Reduced for demo performance

_agents: list[dict] = []
_sim_task = None


def _init_agents():
    """Spawn agents scattered around Hyderabad."""
    import pygeohash as pgh
    clusters = [
        (17.3850, 78.4867), (17.4400, 78.4484), (17.3616, 78.4747),
        (17.4126, 78.4657), (17.3273, 78.4482), (17.4449, 78.3498),
        (17.3753, 78.4744), (17.4232, 78.4101),
    ]
    statuses = ["idle", "idle", "idle", "en_route_to_pickup",
                "en_route_to_delivery", "assigned"]
    agents = []
    for i in range(NUM_AGENTS):
        cx, cy = random.choice(clusters)
        lat = cx + random.gauss(0, 0.025)
        lng = cy + random.gauss(0, 0.025)
        # random target nearby
        tlat = lat + random.uniform(-0.03, 0.03)
        tlng = lng + random.uniform(-0.03, 0.03)
        agents.append({
            "id": f"AGT-{i:04d}",
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "tlat": tlat,
            "tlng": tlng,
            "status": random.choice(statuses),
            "deliveries": random.randint(0, 12),
            "speed": random.uniform(0.00008, 0.00020),
        })
    return agents


async def _simulation_loop():
    """Move agents continuously and broadcast at 2Hz."""
    global _agents
    _agents = _init_agents()

    while True:
        updates = []
        for a in _agents:
            dlat = a["tlat"] - a["lat"]
            dlng = a["tlng"] - a["lng"]
            dist = math.sqrt(dlat**2 + dlng**2)

            if dist < 0.001:  # reached target, pick new one
                cx, cy = random.choice([
                    (17.3850, 78.4867), (17.4400, 78.4484),
                    (17.3616, 78.4747), (17.4126, 78.4657),
                    (17.3273, 78.4482),
                ])
                a["tlat"] = cx + random.uniform(-0.04, 0.04)
                a["tlng"] = cy + random.uniform(-0.04, 0.04)
                # cycle status
                if a["status"] == "en_route_to_delivery":
                    a["status"] = "idle"
                    a["deliveries"] += 1
                elif a["status"] == "idle" and random.random() < 0.3:
                    a["status"] = random.choice(["en_route_to_pickup", "assigned"])
                elif a["status"] in ("en_route_to_pickup", "assigned"):
                    a["status"] = "en_route_to_delivery"
            else:
                ratio = min(1.0, a["speed"] / dist)
                a["lat"] = round(a["lat"] + dlat * ratio, 6)
                a["lng"] = round(a["lng"] + dlng * ratio, 6)

            updates.append({
                "id": a["id"],
                "lat": a["lat"],
                "lng": a["lng"],
                "status": a["status"],
                "deliveries": a["deliveries"],
            })

        if manager.active:
            await manager.broadcast({
                "type": "agent_update",
                "agents": updates,
                "timestamp": asyncio.get_event_loop().time(),
            })

        await asyncio.sleep(0.5)  # 2Hz


async def start_simulation():
    global _sim_task
    _sim_task = asyncio.create_task(_simulation_loop())
    logger.info("simulation_started", agents=NUM_AGENTS)


async def stop_simulation():
    if _sim_task:
        _sim_task.cancel()


async def agent_stream_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    # Send current snapshot immediately
    if _agents:
        await websocket.send_text(json.dumps({
            "type": "agent_update",
            "agents": [{"id": a["id"], "lat": a["lat"], "lng": a["lng"],
                        "status": a["status"], "deliveries": a["deliveries"]}
                       for a in _agents],
        }))
    try:
        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if msg == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "heartbeat"}))
            except WebSocketDisconnect:
                break
    finally:
        manager.disconnect(websocket)


async def broadcast_agent_update(agents: list) -> None:
    await manager.broadcast({"type": "agent_update", "agents": agents})
