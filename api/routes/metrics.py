"""Live metrics endpoint."""
from fastapi import APIRouter, Depends
from datetime import datetime
from api.db.schemas import LiveMetrics
from api.middleware.auth import require_operator

router = APIRouter()


@router.get("/live", response_model=LiveMetrics)
async def live_metrics(user: dict = Depends(require_operator)):
    # In production these come from aggregated DB queries + Prometheus
    return LiveMetrics(
        total_active_agents=0,
        total_pending_orders=0,
        avg_delivery_time_minutes=0.0,
        agent_idle_ratio=0.0,
        sla_breach_rate=0.0,
        avg_dispatch_latency_ms=0.0,
        orders_per_minute=0.0,
        timestamp=datetime.utcnow(),
    )
