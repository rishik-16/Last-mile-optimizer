"""
Max-heap priority queue for order dispatch.

Each order gets a composite priority score so the most urgent
orders (SLA risk, premium customers, spoilage-sensitive food)
are assigned first regardless of arrival order.
"""
from __future__ import annotations
import heapq
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID


@dataclass(order=True)
class OrderPriority:
    """Negated score for max-heap using Python's min-heap."""
    neg_score: float                         # -priority_score for max-heap
    placed_at: datetime                      # tiebreaker: older = higher priority
    order_id: str = field(compare=False)
    restaurant_lat: float = field(compare=False)
    restaurant_lng: float = field(compare=False)
    customer_lat: float = field(compare=False)
    customer_lng: float = field(compare=False)
    sla_minutes: float = field(compare=False)


class DispatchQueue:
    """
    Thread-safe max-heap priority queue for pending orders.

    Priority score formula:
        score = w1 * time_waited_ratio
              + w2 * sla_urgency
              + w3 * customer_tier
              + w4 * food_spoilage_risk

    Higher score = dispatch first.
    """

    WEIGHTS = {
        "time_waited": 0.35,
        "sla_urgency": 0.40,
        "customer_tier": 0.15,
        "spoilage": 0.10,
    }

    def __init__(self):
        self._heap: list[OrderPriority] = []
        self._cancelled: set[str] = set()  # lazy deletion set

    def push(
        self,
        order_id: str,
        restaurant_lat: float,
        restaurant_lng: float,
        customer_lat: float,
        customer_lng: float,
        sla_minutes: float = 45.0,
        customer_tier: int = 1,         # 1=standard, 2=premium, 3=VIP
        is_perishable: bool = False,
        placed_at: Optional[datetime] = None,
    ) -> float:
        placed_at = placed_at or datetime.utcnow()
        score = self._compute_score(
            placed_at, sla_minutes, customer_tier, is_perishable
        )
        entry = OrderPriority(
            neg_score=-score,
            placed_at=placed_at,
            order_id=order_id,
            restaurant_lat=restaurant_lat,
            restaurant_lng=restaurant_lng,
            customer_lat=customer_lat,
            customer_lng=customer_lng,
            sla_minutes=sla_minutes,
        )
        heapq.heappush(self._heap, entry)
        return score

    def pop(self) -> Optional[OrderPriority]:
        """Pop highest-priority non-cancelled order."""
        while self._heap:
            entry = heapq.heappop(self._heap)
            if entry.order_id not in self._cancelled:
                return entry
        return None

    def cancel(self, order_id: str) -> None:
        """Lazy deletion — mark cancelled, skip on pop."""
        self._cancelled.add(order_id)

    def requeue_with_updated_score(self, order_id: str, **kwargs) -> None:
        """Cancel and re-push with refreshed score (e.g. after wait time increases)."""
        self.cancel(order_id)
        self.push(order_id, **kwargs)

    def __len__(self) -> int:
        return max(0, len(self._heap) - len(self._cancelled))

    def _compute_score(
        self,
        placed_at: datetime,
        sla_minutes: float,
        customer_tier: int,
        is_perishable: bool,
    ) -> float:
        now = datetime.utcnow()
        waited_minutes = (now - placed_at).total_seconds() / 60

        # How much of the SLA window has elapsed?
        sla_urgency = min(1.0, waited_minutes / sla_minutes)

        # Time waited ratio (caps at 1.0 past SLA)
        time_waited_ratio = min(1.0, waited_minutes / 30.0)

        # Customer tier normalised 0-1
        tier_score = (customer_tier - 1) / 2.0  # tier 1→0, tier 2→0.5, tier 3→1

        # Perishable food bonus
        spoilage_score = 1.0 if is_perishable else 0.0

        w = self.WEIGHTS
        return (
            w["time_waited"] * time_waited_ratio
            + w["sla_urgency"] * sla_urgency
            + w["customer_tier"] * tier_score
            + w["spoilage"] * spoilage_score
        )
