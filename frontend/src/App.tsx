import { useState } from "react";
import { useWebSocket } from "./hooks/useWebSocket";
import { useMetrics } from "./hooks/useMetrics";
import { useStore } from "./store/useStore";
import TopBar from "./components/TopBar";
import MapPanel from "./components/MapPanel";
import AgentSidebar from "./components/AgentSidebar";
import LoginPage from "./components/LoginPage";

export default function App() {
  const { token } = useStore();

  useWebSocket();
  useMetrics();

  // For demo: skip login if no token (show map anyway since WS is public)
  // Show login only when user tries to access protected routes
  const [showLogin, setShowLogin] = useState(false);

  if (showLogin && !token) {
    return <LoginPage onSuccess={() => setShowLogin(false)} />;
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", background: "var(--bg-base)" }}>
      <TopBar onLoginClick={() => setShowLogin(true)} />
      <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>
        <MapPanel />
        <AgentSidebar />
      </div>
    </div>
  );
}
