import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  fetchApiHealth,
  fetchDatabaseHealth,
  type DatabaseHealthResponse,
  type HealthResponse,
} from "../api/client";
import { useAuth } from "../context/AuthContext";

type LoadState = "loading" | "ready" | "error";

function StatusBadge({ label, value, tone }: { label: string; value: string; tone: "green" | "red" | "amber" | "slate" }) {
  const toneClasses = {
    green: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
    red: "border-rose-500/40 bg-rose-500/10 text-rose-300",
    amber: "border-amber-500/40 bg-amber-500/10 text-amber-300",
    slate: "border-slate-600 bg-slate-800/80 text-slate-300",
  };

  return (
    <div className={`rounded-xl border px-4 py-3 ${toneClasses[tone]}`}>
      <p className="text-xs uppercase tracking-[0.2em] text-slate-400">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
    </div>
  );
}

export default function HomePage() {
  const { isAuthenticated } = useAuth();
  const [apiState, setApiState] = useState<LoadState>("loading");
  const [dbState, setDbState] = useState<LoadState>("loading");
  const [apiHealth, setApiHealth] = useState<HealthResponse | null>(null);
  const [dbHealth, setDbHealth] = useState<DatabaseHealthResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    async function loadHealth() {
      try {
        const health = await fetchApiHealth();
        setApiHealth(health);
        setApiState("ready");
      } catch {
        setApiState("error");
        setErrorMessage("Unable to reach the backend API.");
      }

      try {
        const databaseHealth = await fetchDatabaseHealth();
        setDbHealth(databaseHealth);
        setDbState(databaseHealth.status === "ok" ? "ready" : "error");
      } catch {
        setDbState("error");
        setDbHealth({
          status: "error",
          database: "disconnected",
          detail: "Database health check failed.",
        });
      }
    }

    void loadHealth();
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-900 to-slate-950">
      <div className="mx-auto flex min-h-screen max-w-6xl flex-col px-6 py-10">
        <header className="mb-12 flex items-center justify-between border-b border-slate-800 pb-6">
          <div>
            <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Version 1.0</p>
            <h1 className="mt-2 text-4xl font-bold text-white">Autonomous SOC</h1>
            <p className="mt-2 text-slate-400">Sentinel — Core SIEM Platform</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-4 py-2 text-sm text-cyan-300">
              Phase 2 Authentication
            </div>
            <Link
              to={isAuthenticated ? "/dashboard" : "/login"}
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-300"
            >
              {isAuthenticated ? "Dashboard" : "Sign In"}
            </Link>
          </div>
        </header>

        <main className="grid flex-1 gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-8 shadow-2xl shadow-black/20">
            <h2 className="text-2xl font-semibold text-white">Project Foundation Online</h2>
            <p className="mt-4 max-w-2xl text-slate-300">
              The development environment is initialized with a FastAPI backend, React frontend,
              PostgreSQL connectivity, and environment-based configuration. This phase validates
              that the platform stack is ready for Sentinel feature development.
            </p>

            <div className="mt-8 grid gap-4 sm:grid-cols-2">
              <StatusBadge
                label="API Status"
                value={
                  apiState === "loading"
                    ? "Checking..."
                    : apiState === "error"
                      ? "Unavailable"
                      : apiHealth?.status ?? "Unknown"
                }
                tone={apiState === "ready" ? "green" : apiState === "error" ? "red" : "amber"}
              />
              <StatusBadge
                label="Database"
                value={
                  dbState === "loading"
                    ? "Checking..."
                    : dbHealth?.database === "connected"
                      ? "Connected"
                      : "Disconnected"
                }
                tone={
                  dbHealth?.database === "connected"
                    ? "green"
                    : dbState === "loading"
                      ? "amber"
                      : "red"
                }
              />
              <StatusBadge
                label="Environment"
                value={apiHealth?.environment ?? "development"}
                tone="slate"
              />
              <StatusBadge
                label="Release"
                value={apiHealth?.version ?? "1.0.0-sentinel"}
                tone="slate"
              />
            </div>

            {errorMessage && (
              <p className="mt-6 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                {errorMessage}
              </p>
            )}

            {dbHealth?.detail && dbHealth.database !== "connected" && (
              <p className="mt-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-100">
                Database detail: {dbHealth.detail}
              </p>
            )}
          </section>

          <aside className="rounded-2xl border border-slate-800 bg-slate-950/80 p-8">
            <h3 className="text-lg font-semibold text-white">Stack</h3>
            <ul className="mt-6 space-y-4 text-sm text-slate-300">
              <li className="rounded-lg border border-slate-800 px-4 py-3">FastAPI + SQLAlchemy + Pydantic</li>
              <li className="rounded-lg border border-slate-800 px-4 py-3">React + TypeScript + Tailwind CSS</li>
              <li className="rounded-lg border border-slate-800 px-4 py-3">PostgreSQL + Alembic migrations</li>
              <li className="rounded-lg border border-slate-800 px-4 py-3">JWT-ready configuration</li>
            </ul>

            <div className="mt-8 border-t border-slate-800 pt-6">
              <p className="text-xs uppercase tracking-[0.25em] text-slate-500">Quick Links</p>
              <div className="mt-4 flex flex-col gap-3 text-sm">
                <a
                  href="http://localhost:8000/docs"
                  target="_blank"
                  rel="noreferrer"
                  className="text-cyan-400 transition hover:text-cyan-300"
                >
                  Open API Docs
                </a>
                <a
                  href="http://localhost:8000/api/health"
                  target="_blank"
                  rel="noreferrer"
                  className="text-cyan-400 transition hover:text-cyan-300"
                >
                  View Health Endpoint
                </a>
              </div>
            </div>
          </aside>
        </main>
      </div>
    </div>
  );
}
