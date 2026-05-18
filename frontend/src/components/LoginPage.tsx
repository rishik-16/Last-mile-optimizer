import { useState, useEffect } from "react";
import { useStore } from "../store/useStore";
import { Zap, Lock, User, Eye, EyeOff } from "lucide-react";

// ← Paste your Google Client ID here
const GOOGLE_CLIENT_ID = "80973591391-9sr615anh91umgca72j754vqr12bjsjq.apps.googleusercontent.com";

function getApiBase() {
  return `${window.location.protocol}//${window.location.host}/api`;
}

interface Props { onSuccess: () => void; }

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: object) => void;
          renderButton: (el: HTMLElement, config: object) => void;
          prompt: () => void;
        };
      };
    };
  }
}

export default function LoginPage({ onSuccess }: Props) {
  const { setToken } = useStore();
  const [creds, setCreds] = useState({ username: "operator", password: "secret" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPw, setShowPw] = useState(false);

  // Load Google Identity Services
  useEffect(() => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => {
      if (!window.google || GOOGLE_CLIENT_ID === "YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com") return;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleResponse,
        auto_select: false,
      });
      const btn = document.getElementById("google-btn");
      if (btn) {
        window.google.accounts.id.renderButton(btn, {
          theme: "filled_black",
          size: "large",
          width: 340,
          text: "signin_with",
          shape: "rectangular",
        });
      }
    };
    document.body.appendChild(script);
    return () => { document.body.removeChild(script); };
  }, []);

  const handleGoogleResponse = async (response: { credential: string }) => {
    setLoading(true); setError("");
    try {
      const res = await fetch(`${getApiBase()}/auth/google`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ credential: response.credential }),
      });
      if (!res.ok) throw new Error("Google sign-in failed");
      const data = await res.json();
      setToken(data.access_token);
      onSuccess();
    } catch (e) {
      setError("Google sign-in failed. Use username/password instead.");
    } finally { setLoading(false); }
  };

  const login = async () => {
    setLoading(true); setError("");
    try {
      const res = await fetch(`${getApiBase()}/auth/token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(creds),
      });
      if (!res.ok) throw new Error("Invalid credentials");
      const data = await res.json();
      setToken(data.access_token);
      onSuccess();
    } catch (e) {
      setError((e as Error).message);
    } finally { setLoading(false); }
  };

  const inputStyle = {
    width: "100%", padding: "10px 12px 10px 36px",
    background: "var(--bg-panel)", border: "1px solid var(--border)",
    borderRadius: 10, color: "var(--text-1)", fontSize: 14, outline: "none",
  };

  return (
    <div style={{
      minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center",
      background: "var(--bg-base)",
      backgroundImage: "radial-gradient(ellipse at 20% 50%, rgba(59,130,246,0.08) 0%, transparent 60%), radial-gradient(ellipse at 80% 20%, rgba(168,85,247,0.06) 0%, transparent 50%)"
    }}>
      <div style={{
        width: 380, padding: 40,
        background: "var(--bg-card)", border: "1px solid var(--border-lit)",
        borderRadius: 20, boxShadow: "0 25px 80px rgba(0,0,0,0.6)"
      }}>
        {/* Logo */}
        <div style={{ textAlign: "center", marginBottom: 28 }}>
          <div style={{
            display: "inline-flex", alignItems: "center", justifyContent: "center",
            width: 56, height: 56, borderRadius: 16,
            background: "linear-gradient(135deg,#1d4ed8,#7c3aed)",
            marginBottom: 14, boxShadow: "0 8px 24px rgba(29,78,216,0.4)"
          }}>
            <Zap size={28} color="#fff" />
          </div>
          <div style={{ fontSize: 22, fontWeight: 700, color: "var(--text-1)" }}>Last-Mile Optimizer</div>
          <div style={{ fontSize: 13, color: "var(--text-3)", marginTop: 4 }}>Hyderabad Operations Dashboard</div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {/* Username */}
          <div>
            <label style={{ fontSize: 12, color: "var(--text-2)", fontWeight: 500, display: "block", marginBottom: 6 }}>Username</label>
            <div style={{ position: "relative" }}>
              <User size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-3)" }} />
              <input style={inputStyle} value={creds.username}
                onChange={e => setCreds(c => ({ ...c, username: e.target.value }))} />
            </div>
          </div>

          {/* Password */}
          <div>
            <label style={{ fontSize: 12, color: "var(--text-2)", fontWeight: 500, display: "block", marginBottom: 6 }}>Password</label>
            <div style={{ position: "relative" }}>
              <Lock size={15} style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)", color: "var(--text-3)" }} />
              <input type={showPw ? "text" : "password"}
                style={{ ...inputStyle, paddingRight: 36 }}
                value={creds.password}
                onChange={e => setCreds(c => ({ ...c, password: e.target.value }))}
                onKeyDown={e => e.key === "Enter" && login()} />
              <button onClick={() => setShowPw(p => !p)} style={{
                position: "absolute", right: 12, top: "50%", transform: "translateY(-50%)",
                background: "none", border: "none", cursor: "pointer", color: "var(--text-3)", padding: 0
              }}>
                {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>
          </div>

          {error && (
            <div style={{
              background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)",
              borderRadius: 8, padding: "8px 12px", fontSize: 13, color: "#f87171"
            }}>{error}</div>
          )}

          {/* Sign In button */}
          <button onClick={login} disabled={loading} style={{
            marginTop: 4, padding: "12px",
            background: loading ? "var(--bg-panel)" : "linear-gradient(135deg,#2563eb,#7c3aed)",
            border: "none", borderRadius: 10, color: "#fff",
            fontSize: 14, fontWeight: 600, cursor: loading ? "wait" : "pointer",
            boxShadow: loading ? "none" : "0 4px 20px rgba(37,99,235,0.4)",
          }}>
            {loading ? "Signing in…" : "Sign In"}
          </button>

          {/* Divider */}
          <div style={{ display: "flex", alignItems: "center", gap: 10, margin: "4px 0" }}>
            <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
            <span style={{ fontSize: 11, color: "var(--text-3)" }}>or continue with</span>
            <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
          </div>

          {/* Google Button */}
          {GOOGLE_CLIENT_ID !== "YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com" ? (
            <div id="google-btn" style={{ display: "flex", justifyContent: "center" }} />
          ) : (
            <div style={{
              padding: "10px 16px", borderRadius: 10,
              border: "1px dashed var(--border)", textAlign: "center",
              fontSize: 12, color: "var(--text-3)", lineHeight: 1.6
            }}>
              Google Sign-In: add your Client ID to<br />
              <code style={{ color: "var(--accent)", fontSize: 11 }}>LoginPage.tsx → GOOGLE_CLIENT_ID</code>
            </div>
          )}
        </div>

        {/* Demo credentials */}
        <div style={{
          marginTop: 20, padding: "10px 14px", background: "var(--bg-panel)",
          borderRadius: 10, border: "1px solid var(--border)"
        }}>
          <div style={{ fontSize: 10, color: "var(--text-3)", fontWeight: 600, marginBottom: 4 }}>DEMO CREDENTIALS</div>
          <div style={{ fontSize: 12, color: "var(--text-2)", fontFamily: "'JetBrains Mono', monospace" }}>
            operator / secret &nbsp;·&nbsp; admin / secret
          </div>
        </div>
      </div>
    </div>
  );
}