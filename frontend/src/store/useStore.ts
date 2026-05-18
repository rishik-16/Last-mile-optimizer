import { create } from "zustand";

export type AgentStatus = "idle"|"assigned"|"en_route_to_pickup"|"en_route_to_delivery"|"offline";

export interface Agent {
  id: string;
  lat: number;
  lng: number;
  status: AgentStatus;
  deliveries: number;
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

interface Store {
  token: string | null;
  setToken: (t: string | null) => void;

  agents: Record<string, Agent>;
  updateAgents: (list: Agent[]) => void;

  metrics: LiveMetrics | null;
  setMetrics: (m: LiveMetrics) => void;

  selectedAgent: string | null;
  setSelectedAgent: (id: string | null) => void;

  wsConnected: boolean;
  setWsConnected: (v: boolean) => void;

  isPaused: boolean;
  togglePause: () => void;

  simSpeed: number;
  setSimSpeed: (s: number) => void;

  orderHistory: {time: string; count: number}[];
  pushOrderTick: (count: number) => void;
}

export const useStore = create<Store>((set) => ({
  token: localStorage.getItem("lmo_token"),
  setToken: (token) => {
    if (token) localStorage.setItem("lmo_token", token);
    else localStorage.removeItem("lmo_token");
    set({ token });
  },

  agents: {},
  updateAgents: (list) =>
    set((s) => {
      if (s.isPaused) return s;
      const next = { ...s.agents };
      for (const a of list) next[a.id] = a;
      return { agents: next };
    }),

  metrics: null,
  setMetrics: (metrics) => set({ metrics }),

  selectedAgent: null,
  setSelectedAgent: (id) => set({ selectedAgent: id }),

  wsConnected: false,
  setWsConnected: (wsConnected) => set({ wsConnected }),

  isPaused: false,
  togglePause: () => set((s) => ({ isPaused: !s.isPaused })),

  simSpeed: 1,
  setSimSpeed: (simSpeed) => set({ simSpeed }),

  orderHistory: [],
  pushOrderTick: (count) =>
    set((s) => {
      const time = new Date().toLocaleTimeString("en", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });
      const next = [...s.orderHistory, { time, count }].slice(-20);
      return { orderHistory: next };
    }),
}));
