from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime

from api.db.session import get_db, get_redis
from api.db.models import Order, OrderStatus, Restaurant
from api.db.schemas import OrderCreate, OrderResponse, OrderCancel
from api.middleware.auth import require_operator
from api.services.event_bus import EventBus, STREAM_ORDERS
from api.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def place_order(
    body: OrderCreate,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
    user: dict = Depends(require_operator),
):
    # Verify restaurant exists
    rest = await db.get(Restaurant, body.restaurant_id)
    if not rest:
        raise HTTPException(404, "Restaurant not found")

    order = Order(
        restaurant_id=body.restaurant_id,
        customer_lat=body.customer_lat,
        customer_lng=body.customer_lng,
        sla_minutes=body.sla_minutes,
        status=OrderStatus.PENDING,
    )
    db.add(order)
    await db.flush()  # get order.id

    # Publish to Redis Stream (persistent, ACK-based)
    bus = EventBus(redis)
    await bus.publish(STREAM_ORDERS, "order_placed", {
        "order_id": str(order.id),
        "restaurant_lat": rest.lat,
        "restaurant_lng": rest.lng,
        "customer_lat": body.customer_lat,
        "customer_lng": body.customer_lng,
        "sla_minutes": body.sla_minutes,
    })

    logger.info("order_placed", order_id=str(order.id), user=user["sub"])
    return order


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_order(
    order_id: UUID,
    body: OrderCancel,
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
    user: dict = Depends(require_operator),
):
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status in (OrderStatus.DELIVERED, OrderStatus.CANCELLED):
        raise HTTPException(400, f"Cannot cancel order in status: {order.status}")

    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.utcnow()
    order.cancellation_reason = body.reason

    bus = EventBus(redis)
    await bus.publish(STREAM_ORDERS, "order_cancelled", {
        "order_id": str(order_id),
        "agent_id": str(order.agent_id) if order.agent_id else None,
        "reason": body.reason,
    })

    logger.info("order_cancelled", order_id=str(order_id), reason=body.reason)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    order = await db.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    return order


@router.get("/", response_model=list[OrderResponse])
async def list_orders(
    status: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    q = select(Order).limit(min(limit, 200)).order_by(Order.placed_at.desc())
    if status:
        try:
            q = q.where(Order.status == OrderStatus(status))
        except ValueError:
            raise HTTPException(400, f"Invalid status: {status}")
    result = await db.execute(q)
    return result.scalars().all()
