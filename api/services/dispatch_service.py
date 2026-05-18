"""
Dispatch Service — orchestrates DSA Core + AI Layer.

Listens to Redis Streams for new orders, computes optimal
agent assignment using geohash + priority queue, then calls
route solver for per-agent TSP path.
"""
from __future__ import annotations
import asyncio
import time
from typing import Dict, Any, Optional
from uuid import UUID

from api.db.session import AsyncSessionLocal, get_redis
from api.logging_config import get_logger
from api.middleware.metrics import (
    dispatch_latency, orders_total, sla_breaches, redis_stream_lag
)
from api.services.event_bus import EventBus, STREAM_ORDERS, STREAM_AGENTS
from dsa.spatial.geohash_index import GeohashIndex, haversine_km
from dsa.dispatch.priority_queue import DispatchQueue
from dsa.dispatch.union_find import ZoneBalancer

logger = get_logger(__name__)


class DispatchService:
    """
    Main dispatch orchestrator. Runs as a background task.

    Flow:
        Redis Stream (order_placed) 
            → geohash lookup (find nearby agents)
            → priority queue (score + rank)
            → route service (compute TSP path)
            → DB update + WebSocket broadcast
    """

    def __init__(self):
        self.geo_index = GeohashIndex(precision=6)
        self.queue = DispatchQueue()
        self._running = False
        self._event_bus: Optional[EventBus] = None
        self._agent_registry: Dict[str, Dict] = {}  # agent_id → {lat, lng, status}

    async def start(self) -> None:
        self._running = True
        redis = await get_redis()
        self._event_bus = EventBus(redis)
        await self._event_bus.setup_streams()

        logger.info("dispatch_service_started")

        # Run consumers concurrently
        await asyncio.gather(
            self._event_bus.consume(
                STREAM_ORDERS, "dispatch-1", self._handle_event
            ),
            self._event_bus.consume(
                STREAM_AGENTS, "dispatch-2", self._handle_agent_event
            ),
            self._monitor_metrics(),
        )

    async def stop(self) -> None:
        self._running = False
        logger.info("dispatch_service_stopped")

    async def _handle_event(self, event_type: str, data: Dict) -> None:
        if event_type == "order_placed":
            await self._on_order_placed(data)
        elif event_type == "order_cancelled":
            await self._on_order_cancelled(data)
        else:
            logger.warning("unknown_event_type", type=event_type)

    async def _handle_agent_event(self, event_type: str, data: Dict) -> None:
        if event_type == "agent_position":
            await self._on_agent_position_update(data)
        elif event_type == "agent_delivered":
            await self._on_delivery_complete(data)

    async def _on_order_placed(self, data: Dict) -> None:
        order_id = data["order_id"]
        rest_lat = data["restaurant_lat"]
        rest_lng = data["restaurant_lng"]
        cust_lat = data["customer_lat"]
        cust_lng = data["customer_lng"]

        t_start = time.perf_counter()

        # 1. Add to priority queue
        score = self.queue.push(
            order_id=order_id,
            restaurant_lat=rest_lat,
            restaurant_lng=rest_lng,
            customer_lat=cust_lat,
            customer_lng=cust_lng,
            sla_minutes=data.get("sla_minutes", 45),
            customer_tier=data.get("customer_tier", 1),
            is_perishable=data.get("is_perishable", False),
        )

        # 2. Find best available agent via geohash
        nearby = self.geo_index.nearby_agents(rest_lat, rest_lng, radius_cells=2)
        available = [
            aid for aid in nearby
            if self._agent_registry.get(aid, {}).get("status") == "idle"
        ]

        if not available:
            logger.info("no_available_agents", order_id=order_id, score=score)
            orders_total.labels(status="queued").inc()
            return

        # 3. Pick closest idle agent
        best_agent = min(
            available,
            key=lambda aid: haversine_km(
                self._agent_registry[aid]["lat"],
                self._agent_registry[aid]["lng"],
                rest_lat, rest_lng,
            ),
        )

        # 4. Assign (persist to DB)
        async with AsyncSessionLocal() as db:
            await self._assign_order(db, order_id, best_agent, data)

        latency = time.perf_counter() - t_start
        dispatch_latency.observe(latency)
        orders_total.labels(status="assigned").inc()

        logger.info(
            "order_dispatched",
            order_id=order_id,
            agent_id=best_agent,
            latency_ms=round(latency * 1000, 1),
        )

    async def _on_order_cancelled(self, data: Dict) -> None:
        order_id = data["order_id"]
        self.queue.cancel(order_id)
        orders_total.labels(status="cancelled").inc()
        logger.info("order_cancelled", order_id=order_id)

        # Trigger re-optimization for affected agent
        agent_id = data.get("agent_id")
        if agent_id:
            await self._reroute_agent(agent_id)

    async def _on_agent_position_update(self, data: Dict) -> None:
        agent_id = data["agent_id"]
        lat, lng = data["lat"], data["lng"]

        # Update in-memory registry
        self._agent_registry.setdefault(agent_id, {}).update(
            {"lat": lat, "lng": lng, "status": data.get("status", "idle")}
        )

        # Update geohash spatial index
        cell = self.geo_index.insert(agent_id, lat, lng)

    async def _on_delivery_complete(self, data: Dict) -> None:
        agent_id = data["agent_id"]
        if agent_id in self._agent_registry:
            self._agent_registry[agent_id]["status"] = "idle"
        orders_total.labels(status="delivered").inc()

    async def _assign_order(self, db, order_id: str, agent_id: str, data: Dict):
        """Update DB with assignment — atomic transaction."""
        from sqlalchemy import update
        from api.db.models import Order, Agent, OrderStatus, AgentStatus
        from datetime import datetime

        async with db.begin():
            await db.execute(
                update(Order)
                .where(Order.id == UUID(order_id))
                .values(
                    agent_id=UUID(agent_id),
                    status=OrderStatus.ASSIGNED,
                    assigned_at=datetime.utcnow(),
                )
            )
            await db.execute(
                update(Agent)
                .where(Agent.id == UUID(agent_id))
                .values(status=AgentStatus.EN_ROUTE_TO_PICKUP)
            )

        # Update in-memory registry
        if agent_id in self._agent_registry:
            self._agent_registry[agent_id]["status"] = "assigned"

    async def _reroute_agent(self, agent_id: str) -> None:
        """Re-run TSP on agent's remaining stops after cancellation."""
        logger.info("rerouting_agent", agent_id=agent_id)
        # TODO: call route_service.recompute_route(agent_id)

    async def _monitor_metrics(self) -> None:
        """Update Prometheus gauges every 10s."""
        while self._running:
            try:
                if self._event_bus:
                    lag = await self._event_bus.stream_lag(STREAM_ORDERS)
                    redis_stream_lag.set(lag)
            except Exception as e:
                logger.warning("metrics_monitor_error", error=str(e))
            await asyncio.sleep(10)


# Singleton
_dispatch_service: Optional[DispatchService] = None


def get_dispatch_service() -> DispatchService:
    global _dispatch_service
    if _dispatch_service is None:
        _dispatch_service = DispatchService()
    return _dispatch_service
