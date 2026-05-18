"""Agents route."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from api.db.session import get_db
from api.db.models import Agent, AgentStatus
from api.db.schemas import AgentCreate, AgentResponse, AgentPosition
from api.middleware.auth import require_operator, require_admin
from api.services.dispatch_service import get_dispatch_service

router = APIRouter()


@router.get("/", response_model=list[AgentResponse])
async def list_agents(
    status: str | None = None,
    zone_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    q = select(Agent)
    if status:
        q = q.where(Agent.status == AgentStatus(status))
    if zone_id:
        q = q.where(Agent.zone_id == zone_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    return agent


@router.post("/", response_model=AgentResponse, status_code=201)
async def create_agent(
    body: AgentCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    import pygeohash as pgh
    agent = Agent(
        name=body.name,
        phone=body.phone,
        lat=body.lat,
        lng=body.lng,
        geohash=pgh.encode(body.lat, body.lng, precision=6),
        status=AgentStatus.IDLE,
    )
    db.add(agent)
    await db.flush()
    dispatch = get_dispatch_service()
    dispatch.geo_index.insert(str(agent.id), body.lat, body.lng)
    return agent
