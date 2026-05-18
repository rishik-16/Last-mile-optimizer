"""Zones route."""
from fastapi import APIRouter, Depends
from api.db.session import get_db
from api.db.schemas import ZoneStats
from api.middleware.auth import require_operator
from api.services.dispatch_service import get_dispatch_service

router = APIRouter()


@router.get("/stats", response_model=list[ZoneStats])
async def zone_stats(user: dict = Depends(require_operator)):
    dispatch = get_dispatch_service()
    counts = dispatch.geo_index.zone_agent_counts()
    return [
        ZoneStats(
            zone_id=zone,
            active_agents=count,
            pending_orders=0,
            avg_eta_minutes=None,
            sla_breach_count=0,
            demand_forecast=None,
            saturation="balanced",
        )
        for zone, count in counts.items()
    ]


@router.get("/heatmap")
async def zone_heatmap(user: dict = Depends(require_operator)):
    dispatch = get_dispatch_service()
    return {"cells": dispatch.geo_index.zone_agent_counts()}
