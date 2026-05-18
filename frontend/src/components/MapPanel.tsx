// @ts-nocheck
import { useEffect, useRef, useMemo } from "react";
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from "react-leaflet";
import { useStore } from "../store/useStore";
import { AreaChart, Area, ResponsiveContainer, XAxis, YAxis, Tooltip as RTooltip } from "recharts";

const STATUS_COLOR: Record<string, string> = {
  idle:                    "#22c55e",
  assigned:                "#f59e0b",
  en_route_to_pickup:      "#3b82f6",
  en_route_to_delivery:    "#a855f7",
  offline:                 "#475569",
};

function AgentMarkers() {
  const { agents, selectedAgent, setSelectedAgent } = useStore();
  return (
    <>
      {Object.values(agents).map(a => (
        <CircleMarker
          key={a.id}
          center={[a.lat, a.lng]}
          radius={a.id === selectedAgent ? 8 : 5}
          pathOptions={{
            color: STATUS_COLOR[a.status] || "#fff",
            fillColor: STATUS_COLOR[a.status] || "#fff",
            fillOpacity: 0.9,
            weight: a.id === selectedAgent ? 2 : 1,
            opacity: 0.9,
          }}
          eventHandlers={{ click: () => setSelectedAgent(a.id === selectedAgent ? null : a.id) }}
        >
          <Tooltip>
            <div style={{fontSize:12, fontFamily:"monospace"}}>
              <b>{a.id}</b><br/>
              {a.status.replace(/_/g," ")}<br/>
              {a.deliveries} deliveries
            </div>
          </Tooltip>
        </CircleMarker>
      ))}
    </>
  );
}

export default function MapPanel() {
  const { orderHistory, agents } = useStore();

  const statusCounts = useMemo(() => {
    const list = Object.values(agents);
    return {
      idle:     list.filter(a => a.status === "idle").length,
      pickup:   list.filter(a => a.status === "en_route_to_pickup").length,
      delivery: list.filter(a => a.status === "en_route_to_delivery").length,
      assigned: list.filter(a => a.status === "assigned").length,
    };
  }, [agents]);

  return (
    <div style={{ flex:1, display:"flex", flexDirection:"column", position:"relative", overflow:"hidden" }}>
      {/* Map */}
      <div style={{ flex:1, position:"relative" }}>
        <MapContainer
          center={[17.385, 78.486]}
          zoom={12}
          style={{ width:"100%", height:"100%", background:"#04060f" }}
          zoomControl={true}
        >
          <TileLayer
            url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            attribution=""
            maxZoom={19}
          />
          <AgentMarkers />
        </MapContainer>

        {/* Floating stats overlay */}
        <div style={{
          position:"absolute", top:12, left:12, zIndex:1000,
          display:"flex", flexDirection:"column", gap:8,
        }}>
          {/* Status breakdown */}
          <div style={{
            background:"rgba(8,13,26,0.92)", border:"1px solid var(--border-lit)",
            borderRadius:12, padding:"12px 16px", backdropFilter:"blur(12px)",
            minWidth:160,
          }}>
            <div style={{fontSize:10, color:"var(--text-3)", textTransform:"uppercase", letterSpacing:"0.1em", marginBottom:10, fontWeight:600}}>
              Agent Status
            </div>
            {[
              ["Idle",     statusCounts.idle,     "#22c55e"],
              ["Pickup",   statusCounts.pickup,   "#3b82f6"],
              ["Delivery", statusCounts.delivery, "#a855f7"],
              ["Assigned", statusCounts.assigned, "#f59e0b"],
            ].map(([label, count, color]) => (
              <div key={label as string} style={{display:"flex", alignItems:"center", justifyContent:"space-between", marginBottom:7}}>
                <div style={{display:"flex", alignItems:"center", gap:8}}>
                  <div style={{width:8, height:8, borderRadius:"50%", background:color as string, boxShadow:`0 0 5px ${color}`}} />
                  <span style={{fontSize:12, color:"var(--text-2)"}}>{label}</span>
                </div>
                <span style={{fontSize:12, fontWeight:600, color:"var(--text-1)", fontFamily:"'JetBrains Mono',monospace"}}>{count}</span>
              </div>
            ))}
            <div style={{borderTop:"1px solid var(--border)", marginTop:6, paddingTop:7, display:"flex", justifyContent:"space-between"}}>
              <span style={{fontSize:11, color:"var(--text-3)"}}>Total</span>
              <span style={{fontSize:12, fontWeight:700, color:"var(--accent)", fontFamily:"'JetBrains Mono',monospace"}}>
                {Object.values(agents).length}
              </span>
            </div>
          </div>
        </div>

        {/* DSA badge */}
        <div style={{
          position:"absolute", bottom:12, left:12, zIndex:1000,
          background:"rgba(8,13,26,0.92)", border:"1px solid rgba(59,130,246,0.3)",
          borderRadius:10, padding:"8px 14px", backdropFilter:"blur(12px)",
          display:"flex", alignItems:"center", gap:8,
        }}>
          <div style={{width:6, height:6, borderRadius:"50%", background:"var(--accent)", boxShadow:"0 0 6px var(--accent)"}} className="pulse" />
          <span style={{fontSize:11, color:"var(--text-2)"}}>
            Geohash O(1) lookup · TSP cheapest-insert · Priority queue dispatch
          </span>
        </div>
      </div>

      {/* Bottom chart */}
      <div style={{
        height:100, background:"var(--bg-panel)", borderTop:"1px solid var(--border)",
        padding:"10px 16px 6px",
      }}>
        <div style={{fontSize:10, color:"var(--text-3)", textTransform:"uppercase", letterSpacing:"0.08em", marginBottom:6, fontWeight:600}}>
          Active Orders — Live
        </div>
        <ResponsiveContainer width="100%" height={68}>
          <AreaChart data={orderHistory}>
            <defs>
              <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.3}/>
                <stop offset="100%" stopColor="#3b82f6" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <XAxis dataKey="time" tick={{fontSize:9, fill:"#475569"}} interval="preserveStartEnd" />
            <YAxis tick={{fontSize:9, fill:"#475569"}} width={28} />
            <RTooltip contentStyle={{background:"var(--bg-card)",border:"1px solid var(--border)",borderRadius:8,fontSize:11}} />
            <Area type="monotone" dataKey="count" stroke="#3b82f6" fill="url(#grad)" strokeWidth={2} dot={false} name="Active" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
