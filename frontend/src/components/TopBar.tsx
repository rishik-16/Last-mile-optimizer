import { useStore } from "../store/useStore";
import { Zap, Pause, Play, User, Wifi, WifiOff, ChevronDown } from "lucide-react";

const STATUS_COLORS = {
  idle:                    "#22c55e",
  assigned:                "#f59e0b",
  en_route_to_pickup:      "#3b82f6",
  en_route_to_delivery:    "#a855f7",
  offline:                 "#475569",
};

function KPI({ label, value, sub, color }: {label:string; value:string|number; sub?:string; color?:string}) {
  return (
    <div style={{
      display:"flex", flexDirection:"column", padding:"0 18px",
      borderRight:"1px solid var(--border)",
    }}>
      <span style={{fontSize:10, color:"var(--text-3)", textTransform:"uppercase", letterSpacing:"0.08em", fontWeight:600}}>{label}</span>
      <span style={{fontSize:20, fontWeight:700, color: color || "var(--text-1)", lineHeight:1.2, marginTop:2}}>{value}</span>
      {sub && <span style={{fontSize:10, color:"var(--text-3)", marginTop:1}}>{sub}</span>}
    </div>
  );
}

interface Props { onLoginClick: () => void; }

export default function TopBar({ onLoginClick }: Props) {
  const { metrics, wsConnected, isPaused, togglePause, simSpeed, setSimSpeed, token, setToken, agents } = useStore();

  const agentList = Object.values(agents);
  const idle = agentList.filter(a => a.status === "idle").length;
  const active = agentList.filter(a => a.status !== "idle" && a.status !== "offline").length;

  return (
    <div style={{
      display:"flex", alignItems:"center", height:56,
      background:"var(--bg-panel)",
      borderBottom:"1px solid var(--border)",
      padding:"0 16px", gap:0, flexShrink:0,
      boxShadow:"0 1px 0 0 rgba(59,130,246,0.1)"
    }}>
      {/* Brand */}
      <div style={{display:"flex", alignItems:"center", gap:10, paddingRight:20, borderRight:"1px solid var(--border)"}}>
        <div style={{
          width:32, height:32, borderRadius:8, display:"flex", alignItems:"center", justifyContent:"center",
          background:"linear-gradient(135deg,#1d4ed8,#7c3aed)"
        }}>
          <Zap size={18} color="#fff" />
        </div>
        <div>
          <div style={{fontSize:13, fontWeight:700, color:"var(--text-1)", lineHeight:1}}>LMO</div>
          <div style={{fontSize:10, color:"var(--text-3)", lineHeight:1, marginTop:2}}>Hyderabad</div>
        </div>
      </div>

      {/* KPIs */}
      <KPI label="Agents" value={agentList.length || "—"} sub={`${active} active`} />
      <KPI label="Avg Delivery" value={metrics ? `${metrics.avg_delivery_time_minutes.toFixed(1)}m` : "—"} sub="target 28m" />
      <KPI label="Idle Ratio" value={metrics ? `${(metrics.agent_idle_ratio*100).toFixed(0)}%` : "—"} sub="idle/total" color={metrics && metrics.agent_idle_ratio > 0.4 ? "#f59e0b" : "#22c55e"} />
      <KPI label="SLA Breach" value={metrics ? `${(metrics.sla_breach_rate*100).toFixed(1)}%` : "—"} sub="target <8%" color={metrics && metrics.sla_breach_rate > 0.08 ? "#ef4444" : "#22c55e"} />
      <KPI label="Dispatch" value={metrics ? `${metrics.avg_dispatch_latency_ms.toFixed(0)}ms` : "—"} sub="p99" />
      <KPI label="Orders/min" value={metrics ? metrics.orders_per_minute.toFixed(1) : "—"} sub="live" />

      {/* Legend */}
      <div style={{display:"flex", gap:12, padding:"0 16px", borderRight:"1px solid var(--border)"}}>
        {Object.entries(STATUS_COLORS).map(([s, c]) => (
          <div key={s} style={{display:"flex", alignItems:"center", gap:5}}>
            <div style={{width:8, height:8, borderRadius:"50%", background:c, boxShadow:`0 0 4px ${c}`}} />
            <span style={{fontSize:10, color:"var(--text-3)", textTransform:"capitalize"}}>
              {s.replace(/_/g," ").replace("en route to ","")}
            </span>
          </div>
        ))}
      </div>

      {/* Spacer */}
      <div style={{flex:1}} />

      {/* Controls */}
      <div style={{display:"flex", alignItems:"center", gap:8}}>
        {/* Speed */}
        <div style={{display:"flex", alignItems:"center", gap:6, padding:"4px 10px", background:"var(--bg-card)", borderRadius:8, border:"1px solid var(--border)"}}>
          <span style={{fontSize:10, color:"var(--text-3)"}}>Speed</span>
          <select value={simSpeed} onChange={e => setSimSpeed(Number(e.target.value))} style={{
            background:"none", border:"none", color:"var(--text-2)", fontSize:12, cursor:"pointer", outline:"none"
          }}>
            {[0.5,1,2,5].map(v => <option key={v} value={v}>{v}×</option>)}
          </select>
        </div>

        {/* Pause */}
        <button onClick={togglePause} style={{
          display:"flex", alignItems:"center", gap:6, padding:"6px 12px",
          background: isPaused ? "rgba(245,158,11,0.15)" : "rgba(59,130,246,0.15)",
          border:`1px solid ${isPaused ? "rgba(245,158,11,0.3)" : "rgba(59,130,246,0.3)"}`,
          borderRadius:8, cursor:"pointer", color: isPaused ? "#f59e0b" : "#60a5fa",
          fontSize:12, fontWeight:500
        }}>
          {isPaused ? <><Play size={12}/> Resume</> : <><Pause size={12}/> Pause</>}
        </button>

        {/* WS status */}
        <div style={{display:"flex", alignItems:"center", gap:5, padding:"6px 10px", background:"var(--bg-card)", borderRadius:8, border:"1px solid var(--border)"}}>
          {wsConnected
            ? <><Wifi size={13} color="#22c55e" /><span style={{fontSize:11, color:"#22c55e", fontWeight:500}}>Live</span></>
            : <><WifiOff size={13} color="#ef4444"/><span style={{fontSize:11, color:"#ef4444"}}>Offline</span></>
          }
        </div>

        {/* User */}
        {token
          ? <button onClick={() => setToken(null)} style={{
              display:"flex", alignItems:"center", gap:6, padding:"6px 10px",
              background:"var(--bg-card)", border:"1px solid var(--border)",
              borderRadius:8, cursor:"pointer", color:"var(--text-2)", fontSize:12
            }}>
              <User size={13}/> Logout
            </button>
          : <button onClick={onLoginClick} style={{
              padding:"6px 14px", background:"linear-gradient(135deg,#2563eb,#7c3aed)",
              border:"none", borderRadius:8, cursor:"pointer", color:"#fff",
              fontSize:12, fontWeight:600, boxShadow:"0 2px 12px rgba(37,99,235,0.3)"
            }}>
              Sign In
            </button>
        }
      </div>
    </div>
  );
}
