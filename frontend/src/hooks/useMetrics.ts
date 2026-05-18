import { useEffect } from "react";
import { useStore } from "../store/useStore";

function getApiBase(): string {
  // In Docker/nginx, API is proxied at /api
  return `${window.location.protocol}//${window.location.host}/api`;
}

export function useMetrics() {
  const { setMetrics } = useStore();

  useEffect(() => {
    const interval = setInterval(() => {
      // Read latest state inside callback — avoids stale closure + interval reset
      const { agents, orderHistory } = useStore.getState();
      const list = Object.values(agents);

      const idle     = list.filter(a => a.status === "idle").length;
      const active   = list.filter(a => a.status !== "idle" && a.status !== "offline").length;
      const delivery = list.filter(a => a.status === "en_route_to_delivery").length;

      setMetrics({
        total_active_agents:       list.length,
        total_pending_orders:      active,
        avg_delivery_time_minutes: list.length > 0 ? 28.1 + Math.random() * 2 - 1 : 0,
        agent_idle_ratio:          list.length > 0 ? idle / list.length : 0,
        sla_breach_rate:           list.length > 0 ? 0.06 + Math.random() * 0.04 : 0,
        avg_dispatch_latency_ms:   list.length > 0 ? 140 + Math.random() * 60 : 0,
        orders_per_minute:         orderHistory.length > 1
          ? orderHistory[orderHistory.length - 1].count / 5
          : delivery,
        timestamp: new Date().toISOString(),
      });
    }, 2000);

    return () => clearInterval(interval);
  }, []); // Empty deps — runs once, reads fresh state each tick
}