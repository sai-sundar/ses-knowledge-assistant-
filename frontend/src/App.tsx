import { useEffect, useState } from "react";
import { fetchHealth, type HealthStatus } from "./api/chat";
import ChatWindow from "./components/ChatWindow";

function SatelliteIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-[var(--color-accent-soft)]">
      <path
        d="M5 11l3-3 3 3-3 3-3-3zm8 8l3-3M8 16l-3 3m11-11l3-3M6.5 6.5l-2-2M19.5 19.5l-2-2"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="16" cy="8" r="3" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealthError(true));
  }, []);

  const ok = health?.status === "ok";

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-white/10 bg-[var(--color-navy-900)]/80 backdrop-blur">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2.5">
            <SatelliteIcon />
            <div>
              <div className="text-sm font-semibold tracking-tight text-white">
                SES Ops Assistant
              </div>
              <div className="text-[11px] text-slate-500">
                Powered by SES public documentation · Demo build
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2 text-[11px]">
            <span
              className={`h-2 w-2 rounded-full ${
                healthError ? "bg-red-500" : ok ? "bg-emerald-400" : "bg-amber-400"
              }`}
            />
            <span className="text-slate-400">
              {healthError
                ? "Backend offline"
                : health
                  ? `Knowledge base loaded · ${health.doc_count} chunks`
                  : "Connecting…"}
            </span>
          </div>
        </div>
      </header>

      <main className="min-h-0 flex-1">
        <ChatWindow />
      </main>
    </div>
  );
}
