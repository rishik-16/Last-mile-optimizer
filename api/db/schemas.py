"""Pydantic v2 schemas — input validation prevents injection."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, field_validator
import re


# ── Auth ────────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ── Order ───────────────────────────────────────────────────────────────────
class OrderCreate(BaseModel):
    restaurant_id: UUID
    customer_lat: float = Field(..., ge=-90, le=90)
    customer_lng: float = Field(..., ge=-180, le=180)
    sla_minutes: float = Field(default=45.0, ge=10, le=120)


class OrderResponse(BaseModel):
    id: UUID
    restaurant_id: UUID
    customer_lat: float
    customer_lng: float
    agent_id: Optional[UUID]
    status: str
    priority_score: float
    predicted_eta_minutes: Optional[float]
    placed_at: datetime
    assigned_at: Optional[datetime]

    model_config = {"from_attributes": True}


class OrderCancel(BaseModel):
    reason: str = Field(..., max_length=200)


# ── Agent ───────────────────────────────────────────────────────────────────
class AgentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = None
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        if v and not re.match(r"^\+?[\d\s\-]{10,15}$", v):
            raise ValueError("Invalid phone number")
        return v


class AgentResponse(BaseModel):
    id: UUID
    name: str
    status: str
    lat: float
    lng: float
    geohash: Optional[str]
    zone_id: Optional[str]
    eta_minutes: Optional[float]
    deliveries_today: int
    current_route: Optional[list]

    model_config = {"from_attributes": True}


class AgentPosition(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


# ── Zone ────────────────────────────────────────────────────────────────────
class ZoneStats(BaseModel):
    zone_id: str
    active_agents: int
    pending_orders: int
    avg_eta_minutes: Optional[float]
    sla_breach_count: int
    demand_forecast: Optional[float]
    saturation: str  # "starved" | "balanced" | "saturated"


# ── Metrics ─────────────────────────────────────────────────────────────────
class LiveMetrics(BaseModel):
    total_active_agents: int
    total_pending_orders: int
    avg_delivery_time_minutes: float
    agent_idle_ratio: float
    sla_breach_rate: float
    avg_dispatch_latency_ms: float
    orders_per_minute: float
    timestamp: datetime


# ── Route ───────────────────────────────────────────────────────────────────
class RouteStop(BaseModel):
    lat: float
    lng: float
    stop_type: str  # "pickup" | "delivery"
    order_id: Optional[UUID]
    eta_minutes: float


class AgentRoute(BaseModel):
    agent_id: UUID
    stops: List[RouteStop]
    total_distance_km: float
    total_time_minutes: float
