// @ts-nocheck
import { useMemo, useState } from "react";
import { useStore, Agent } from "../store/useStore";
import { Search, ChevronRight, Package, MapPin, Clock, TrendingUp } from "lucide-react";

const STATUS_META: Record<string, {label:string; color:string; bg:string}> = {
  idle:                    { label:"Idle",       color:"#22c55e", bg:"rgba(34,197,94,0.1)"   },
  assigned:                { label:"Assigned",   color:"#f59e0b", bg:"rgba(245,158,11,0.1)"  },
  en_route_to_pickup:      { label:"→ Pickup",   color:"#3b82f6", bg:"rgba(59,130,246,0.1)"  },
  en_route_to_delivery:    { label:"→ Delivery", color:"#a855f7", bg:"rgba(168,85,247,0.1)"  },
  offline:                 { label:"Offline",    color:"#475569", bg:"rgba(71,85,105,0.1)"   },
};

function AgentRow({ agent, selected, onClick }: { agent: Agent; selected: boolean; onClick: () => void }) {
  const meta = STATUS_META[agent.status] || STATUS_META.offline;
  return (
    <button onClick={onClick} style={{
      width:"100%", textAlign:"left", padding:"10px 14px",
      background: selected ? "rgba(59,130,246,0.12)" : "transparent",
      border: selected ? "1px solid rgba(59,130,246,0.35)" : "1px solid transparent",
      borderRadius:10, cursor:"pointer", transition:"all 0.15s",
      marginBottom:4,
    }}
    onMouseEnter={e => { if(!selected) e.currentTarget.style.background="var(--bg-hover)"; }}
    onMouseLeave={e => { if(!selected) e.currentTarget.style.background="transparent"; }}
    >
      <div style={{display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom:6}}>
        <span style={{fontSize:12, fontWeight:600, color:"var(--text-1)", fontFamily:"'JetBrains Mono',monospace"}}>
          {agent.id}
        </span>
        <span style={{
          fontSize:10, padding:"2px 8px", borderRadius:6, fontWeight:500,
          color: meta.color, background: meta.bg,
        }}>
          {meta.label}
        </span>
      </div>
      <div style={{display:"flex", gap:12, alignItems:"center"}}>
        <div style={{display:"flex", alignItems:"center", gap:4}}>
          <MapPin size={10} color="var(--text-3)" />
          <span style={{fontSize:10, color:"var(--text-3)", fontFamily:"'JetBrains Mono',monospace"}}>
            {agent.lat.toFixed(3)}, {agent.lng.toFixed(3)}
          </span>
        </div>
        <div style={{display:"flex", alignItems:"center", gap:4}}>
          <Package size={10} color="var(--text-3)" />
          <span style={{fontSize:10, color:"var(--text-3)"}}>{agent.deliveries}</span>
        </div>
      </div>
    </button>
  );
}

export default function AgentSidebar() {
  const { agents, selectedAgent, setSelectedAgent, metrics } = useStore();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<string>("all");

  const agentList = useMemo(() => {
    let list = Object.values(agents);
    if (filter !== "all") list = list.filter(a => a.status === filter);
    if (search) list = list.filter(a => a.id.toLowerCase().includes(search.toLowerCase()));
    return list.slice(0, 50); // cap at 50 for perf
  }, [agents, filter, search]);

  const selected = selectedAgent ? agents[selectedAgent] : null;

  return (
    <div style={{
      width:280, background:"var(--bg-panel)",
      borderLeft:"1px solid var(--border)",
      display:"flex", flexDirection:"column", overflow:"hidden",
    }}>
      {/* Header */}
      <div style={{padding:"14px 14px 10px", borderBottom:"1px solid var(--border)"}}>
        <div style={{display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom:10}}>
          <span style={{fontSize:13, fontWeight:700, color:"var(--text-1)"}}>
            Agents <span style={{color:"var(--text-3)", fontWeight:400}}>({Object.keys(agents).length})</span>
          </span>
          {selectedAgent && (
            <button onClick={() => setSelectedAgent(null)} style={{
              fontSize:11, color:"var(--text-3)", background:"none", border:"none",
              cursor:"pointer", padding:"2px 6px", borderRadius:4,
            }}>Clear</button>
          )}
        </div>

        {/* Search */}
        <div style={{position:"relative", marginBottom:8}}>
          <Search size={13} style={{position:"absolute", left:9, top:"50%", transform:"translateY(-50%)", color:"var(--text-3)"}} />
          <input
            placeholder="Search agent ID…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{
              width:"100%", padding:"7px 9px 7px 28px",
              background:"var(--bg-card)", border:"1px solid var(--border)",
              borderRadius:8, color:"var(--text-1)", fontSize:12, outline:"none",
            }}
          />
        </div>

        {/* Filter tabs */}
        <div style={{display:"flex", gap:4, flexWrap:"wrap"}}>
          {[["all","All"],["idle","Idle"],["en_route_to_delivery","Delivering"],["en_route_to_pickup","Pickup"]].map(([val,label]) => (
            <button key={val} onClick={() => setFilter(val)} style={{
              padding:"3px 8px", borderRadius:6, fontSize:10, fontWeight:500, cursor:"pointer",
              background: filter===val ? "var(--accent)" : "var(--bg-card)",
              color: filter===val ? "#fff" : "var(--text-3)",
              border: filter===val ? "1px solid var(--accent)" : "1px solid var(--border)",
            }}>{label}</button>
          ))}
        </div>
      </div>

      {/* Selected agent detail */}
      {selected && (
        <div style={{
          margin:"10px 10px 0",
          background:"rgba(59,130,246,0.07)", border:"1px solid rgba(59,130,246,0.2)",
          borderRadius:12, padding:"12px 14px",
        }}>
          <div style={{fontSize:10, color:"var(--accent)", fontWeight:600, textTransform:"uppercase", letterSpacing:"0.08em", marginBottom:8}}>
            Selected
          </div>
          <div style={{fontSize:14, fontWeight:700, color:"var(--text-1)", fontFamily:"'JetBrains Mono',monospace", marginBottom:6}}>
            {selected.id}
          </div>
          <div style={{display:"grid", gridTemplateColumns:"1fr 1fr", gap:8}}>
            {[
              ["Status",     selected.status.replace(/_/g," ")],
              ["Deliveries", selected.deliveries],
              ["Lat",        selected.lat.toFixed(4)],
              ["Lng",        selected.lng.toFixed(4)],
            ].map(([k,v]) => (
              <div key={k as string}>
                <div style={{fontSize:9, color:"var(--text-3)", textTransform:"uppercase", marginBottom:2}}>{k}</div>
                <div style={{fontSize:12, color:"var(--text-1)", fontWeight:500, fontFamily:"'JetBrains Mono',monospace"}}>{v}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Agent list */}
      <div style={{flex:1, overflowY:"auto", padding:"10px 10px 0"}}>
        {agentList.length === 0 ? (
          <div style={{textAlign:"center", color:"var(--text-3)", fontSize:13, marginTop:40}}>
            No agents found
          </div>
        ) : agentList.map(a => (
          <AgentRow
            key={a.id}
            agent={a}
            selected={a.id === selectedAgent}
            onClick={() => setSelectedAgent(a.id === selectedAgent ? null : a.id)}
          />
        ))}
        {Object.keys(agents).length > 50 && (
          <div style={{textAlign:"center", fontSize:11, color:"var(--text-3)", padding:"8px 0 12px"}}>
            Showing 50 of {Object.keys(agents).length}
          </div>
        )}
      </div>

      {/* Bottom metrics panel */}
      <div style={{
        borderTop:"1px solid var(--border)", padding:"12px 14px",
        background:"var(--bg-card)",
      }}>
        <div style={{fontSize:10, color:"var(--text-3)", textTransform:"uppercase", letterSpacing:"0.08em", marginBottom:8, fontWeight:600}}>
          System Health
        </div>
        {[
          ["Avg Delivery", metrics ? `${metrics.avg_delivery_time_minutes.toFixed(1)} min` : "—", metrics && metrics.avg_delivery_time_minutes < 30 ? "#22c55e" : "#f59e0b"],
          ["Dispatch p99", metrics ? `${metrics.avg_dispatch_latency_ms.toFixed(0)} ms` : "—",  metrics && metrics.avg_dispatch_latency_ms < 200 ? "#22c55e" : "#ef4444"],
          ["SLA Breaches", metrics ? `${(metrics.sla_breach_rate*100).toFixed(1)}%` : "—",        metrics && metrics.sla_breach_rate < 0.08 ? "#22c55e" : "#ef4444"],
        ].map(([label, val, color]) => (
          <div key={label as string} style={{display:"flex", justifyContent:"space-between", alignItems:"center", marginBottom:7}}>
            <span style={{fontSize:11, color:"var(--text-3)"}}>{label}</span>
            <span style={{fontSize:12, fontWeight:600, color: color as string, fontFamily:"'JetBrains Mono',monospace"}}>{val}</span>
          </div>
        ))}
        <div style={{
          marginTop:8, padding:"8px 10px",
          background:"rgba(59,130,246,0.06)", border:"1px solid rgba(59,130,246,0.15)",
          borderRadius:8, fontSize:10, color:"var(--text-3)", lineHeight:1.5,
        }}>
          <span style={{color:"var(--accent)"}}>●</span> Real-time via WebSocket · Geohash zone tracking active
        </div>
      </div>
    </div>
  );
}
