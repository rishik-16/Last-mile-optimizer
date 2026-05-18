"""SQLAlchemy ORM models with PostGIS spatial support."""
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, DateTime, Boolean,
    ForeignKey, Enum as SAEnum, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, relationship
import uuid
import enum


class Base(DeclarativeBase):
    pass


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class AgentStatus(str, enum.Enum):
    IDLE = "idle"
    ASSIGNED = "assigned"
    EN_ROUTE_TO_PICKUP = "en_route_to_pickup"
    EN_ROUTE_TO_DELIVERY = "en_route_to_delivery"
    OFFLINE = "offline"


class Agent(Base):
    __tablename__ = "agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    status = Column(SAEnum(AgentStatus), default=AgentStatus.IDLE, index=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    geohash = Column(String(12), index=True)
    zone_id = Column(String(20), index=True)
    current_route = Column(JSONB)           # ordered list of stop coords
    eta_minutes = Column(Float)
    hours_active = Column(Float, default=0)
    deliveries_today = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    orders = relationship("Order", back_populates="agent")

    __table_args__ = (
        Index("ix_agents_geohash_status", "geohash", "status"),
    )


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    geohash = Column(String(12), index=True)
    zone_id = Column(String(20))
    avg_prep_time_minutes = Column(Float, default=15)
    is_active = Column(Boolean, default=True)


class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id"))
    customer_lat = Column(Float, nullable=False)
    customer_lng = Column(Float, nullable=False)
    customer_geohash = Column(String(12), index=True)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    status = Column(SAEnum(OrderStatus), default=OrderStatus.PENDING, index=True)
    priority_score = Column(Float, default=0.0)
    sla_minutes = Column(Float, default=45.0)
    predicted_eta_minutes = Column(Float)
    actual_delivery_minutes = Column(Float)
    placed_at = Column(DateTime, default=datetime.utcnow)
    assigned_at = Column(DateTime)
    delivered_at = Column(DateTime)
    cancelled_at = Column(DateTime)
    cancellation_reason = Column(String(200))
    weather_condition = Column(String(50), default="clear")
    metadata_ = Column("metadata", JSONB, default={})

    agent = relationship("Agent", back_populates="orders")
    restaurant = relationship("Restaurant")

    __table_args__ = (
        Index("ix_orders_status_priority", "status", "priority_score"),
        Index("ix_orders_placed_at", "placed_at"),
    )


class ZoneMetric(Base):
    __tablename__ = "zone_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_id = Column(String(20), nullable=False, index=True)
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)
    active_agents = Column(Integer, default=0)
    pending_orders = Column(Integer, default=0)
    avg_eta_minutes = Column(Float)
    sla_breach_count = Column(Integer, default=0)
    demand_forecast = Column(Float)
