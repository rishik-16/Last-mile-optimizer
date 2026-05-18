import { useEffect, useRef } from "react";
import { useStore } from "../store/useStore";

// Dynamically resolve WS URL based on current page location
function getWsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host  = window.location.host;           // e.g. localhost:5173
  return `${proto}//${host}/ws/agents`;          // nginx proxies /ws/ → api
}

const RECONNECT_BASE = 2000;
const RECONNECT_MAX  = 30000;

export function useWebSocket() {
  const ws  = useRef<WebSocket | null>(null);
  const delay = useRef(RECONNECT_BASE);
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const { updateAgents, setWsConnected, pushOrderTick } = useStore();

  function connect() {
    if (ws.current?.readyState === WebSocket.OPEN) return;

    const socket = new WebSocket(getWsUrl());
    ws.current = socket;

    socket.onopen = () => {
      setWsConnected(true);
      delay.current = RECONNECT_BASE;
    };

    socket.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        if (msg.type === "agent_update" && Array.isArray(msg.agents)) {
          updateAgents(msg.agents);
          // derive simulated order count from active agents
          const active = msg.agents.filter((a: {status:string}) =>
            a.status !== "idle" && a.status !== "offline"
          ).length;
          pushOrderTick(active);
        }
        if (msg.type === "heartbeat") socket.send("ping");
      } catch {}
    };

    socket.onerror = () => {};

    socket.onclose = () => {
      setWsConnected(false);
      timer.current = setTimeout(() => {
        delay.current = Math.min(delay.current * 1.5, RECONNECT_MAX);
        connect();
      }, delay.current);
    };
  }

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(timer.current);
      ws.current?.close();
    };
  }, []);
}
