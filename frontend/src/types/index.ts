export interface Agent {
  id: string;
  name?: string;
  lat: number;
  lng: number;
  status: "idle" | "assigned" | "en_route_to_pickup" | "en_route_to_delivery" | "offline";
  eta_minutes?: number;
  deliveries_today?: number;
  current_route?: RouteStop[];
  zone_id?: string;
}

export interface Order {
  id: string;
  restaurant_id: string;
  customer_lat: number;
  customer_lng: number;
  agent_id?: string;
  status: "pending" | "assigned" | "picked_up" | "delivered" | "cancelled";
  priority_score: number;
  predicted_eta_minutes?: number;
  placed_at: string;
  assigned_at?: string;
}

export interface RouteStop {
  lat: number;
  lng: number;
  stop_type: "pickup" | "delivery";
  order_id?: string;
  eta_minutes: number;
}

export interface ZoneStats {
  zone_id: string;
  active_agents: number;
  pending_orders: number;
  avg_eta_minutes?: number;
  sla_breach_count: number;
  demand_forecast?: number;
  saturation: "starved" | "balanced" | "saturated";
}

export interface LiveMetrics {
  total_active_agents: number;
  total_pending_orders: number;
  avg_delivery_time_minutes: number;
  agent_idle_ratio: number;
  sla_breach_rate: number;
  avg_dispatch_latency_ms: number;
  orders_per_minute: number;
  timestamp: string;
}

export interface WSMessage {
  type: "agent_update" | "order_event" | "heartbeat";
  agents?: Pick<Agent, "id" | "lat" | "lng" | "status">[];
  event?: { type: string; data: Record<string, unknown> };
}
