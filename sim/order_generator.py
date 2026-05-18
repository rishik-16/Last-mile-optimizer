"""
Synthetic order generator using Poisson process.

Order arrival follows a Poisson process with rate λ(t) that varies
by time of day — lunch peak (12-2pm), dinner peak (7-9pm).
"""
import asyncio
import random
import math
from datetime import datetime
from typing import List, Tuple


# Hyderabad restaurant cluster centroids (lat, lng)
RESTAURANT_CLUSTERS = [
    (17.3850, 78.4867, "Banjara Hills"),
    (17.4400, 78.4484, "Jubilee Hills"),
    (17.3616, 78.4747, "Madhapur"),
    (17.4126, 78.4657, "Hitech City"),
    (17.3273, 78.4482, "Gachibowli"),
    (17.4449, 78.3498, "Kukatpally"),
    (17.3753, 78.4744, "Kondapur"),
    (17.3946, 78.4759, "Raidurg"),
]


def demand_rate(hour: int) -> float:
    """
    Orders per minute at given hour.
    Peaks at lunch (12-2pm) and dinner (7-9pm).
    """
    if 12 <= hour < 14:    # lunch
        return 8.0
    elif 19 <= hour < 21:  # dinner
        return 12.0
    elif 8 <= hour < 10:   # breakfast
        return 3.0
    elif 22 <= hour or hour < 6:  # night
        return 0.5
    return 2.0


def sample_restaurant() -> Tuple[float, float, str]:
    """Sample restaurant near a cluster with Gaussian noise."""
    cluster = random.choice(RESTAURANT_CLUSTERS)
    lat = cluster[0] + random.gauss(0, 0.01)
    lng = cluster[1] + random.gauss(0, 0.01)
    return lat, lng, cluster[2]


def sample_customer(rest_lat: float, rest_lng: float) -> Tuple[float, float]:
    """Customer within ~3km of restaurant."""
    lat = rest_lat + random.gauss(0, 0.015)
    lng = rest_lng + random.gauss(0, 0.015)
    return lat, lng


class OrderGenerator:
    """Generates synthetic orders and publishes to Redis Streams."""

    def __init__(self, event_bus, restaurant_pool: List[dict] = None):
        self.event_bus = event_bus
        self.restaurant_pool = restaurant_pool or []
        self._order_count = 0

    async def run(self, duration_minutes: float = None):
        """
        Generate orders continuously (or for duration_minutes).
        Uses Poisson inter-arrival times: sleep = Exp(1/λ).
        """
        from api.services.event_bus import STREAM_ORDERS
        start = datetime.utcnow()

        while True:
            now = datetime.utcnow()
            if duration_minutes:
                elapsed = (now - start).total_seconds() / 60
                if elapsed >= duration_minutes:
                    break

            hour = now.hour
            rate = demand_rate(hour)  # orders/minute
            # Poisson inter-arrival: Exp(rate/60) seconds
            sleep_sec = random.expovariate(rate / 60)
            await asyncio.sleep(sleep_sec)

            order = self._generate_order()
            await self.event_bus.publish(STREAM_ORDERS, "order_placed", order)
            self._order_count += 1

    def _generate_order(self) -> dict:
        rest_lat, rest_lng, zone = sample_restaurant()
        cust_lat, cust_lng = sample_customer(rest_lat, rest_lng)
        self._order_count += 1

        # Occasionally generate premium/perishable orders
        tier = random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0]
        perishable = random.random() < 0.3  # 30% are ice cream, milkshakes, etc.

        return {
            "order_id": f"sim-order-{self._order_count:06d}",
            "restaurant_lat": round(rest_lat, 6),
            "restaurant_lng": round(rest_lng, 6),
            "customer_lat": round(cust_lat, 6),
            "customer_lng": round(cust_lng, 6),
            "zone": zone,
            "sla_minutes": 45 if tier == 1 else 35,
            "customer_tier": tier,
            "is_perishable": perishable,
            "placed_at": datetime.utcnow().isoformat(),
        }

    @property
    def orders_generated(self) -> int:
        return self._order_count
