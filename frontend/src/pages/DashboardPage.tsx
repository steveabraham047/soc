import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AlertResponse } from "../api/alertsApi";
import { searchAlerts } from "../api/alertsApi";
import { searchEvents } from "../api/eventsApi";
import {
  fetchAlertsBySeverity,
  fetchEventsOverTime,
  fetchTopSourceIps,
  type SeverityBreakdown,
  type TopSourceIpItem,
} from "../api/statsApi";
import Panel from "../components/Panel";
import SeverityBadge from "../components/SeverityBadge";
import { severityColor, SEQUENTIAL_HUE } from "../lib/chartColors";
import { formatRelativeTime, formatTimeOnly } from "../lib/format";

interface DashboardData {
  totalEvents: number;
  eventsLast24h: number;
  severityBreakdown: SeverityBreakdown;
  eventsOverTime: { time: string; count: number }[];
  topSourceIps: TopSourceIpItem[];
  recentAlerts: AlertResponse[];
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const since24h = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
        const [totalRes, last24hRes, severity, overTime, topIps, alerts] = await Promise.all([
          searchEvents({ limit: 1 }),
          searchEvents({ limit: 1, start_time: since24h }),
          fetchAlertsBySeverity(),
          fetchEventsOverTime(24, 60),
          fetchTopSourceIps(5),
          searchAlerts({ limit: 5 }),
        ]);

        setData({
          totalEvents: totalRes.total,
          eventsLast24h: last24hRes.total,
          severityBreakdown: severity,
          eventsOverTime: overTime.points.map((p) => ({
            time: formatTimeOnly(p.bucket_start),
            count: p.count,
          })),
          topSourceIps: topIps,
          recentAlerts: alerts.items,
        });
      } catch {
        setError("Unable to load dashboard data.");
      }
    }

    void load();
  }, []);

  if (error) {
    return <p className="text-sm text-rose-300">{error}</p>;
  }

  if (!data) {
    return <p className="text-sm text-slate-400">Loading dashboard...</p>;
  }

  const severityData = (["critical", "high", "medium", "low", "info"] as const)
    .map((key) => ({ name: key, value: data.severityBreakdown[key] }))
    .filter((entry) => entry.value > 0);
  const totalAlerts = severityData.reduce((sum, entry) => sum + entry.value, 0);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Overview</p>
        <h1 className="mt-1 text-3xl font-bold text-white">Dashboard</h1>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <Panel title="Total Events" className="lg:col-span-1">
          <p className="text-4xl font-bold text-white">{data.totalEvents.toLocaleString()}</p>
          <p className="mt-2 text-sm text-slate-400">
            <span className="text-cyan-300">+{data.eventsLast24h.toLocaleString()}</span> in the last 24 hours
          </p>
        </Panel>

        <Panel title="Alerts by Severity" className="lg:col-span-2">
          {severityData.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">No alerts yet.</p>
          ) : (
            <div className="flex items-center gap-6">
              <div className="h-40 w-40 shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={severityData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={45}
                      outerRadius={70}
                      paddingAngle={2}
                      strokeWidth={0}
                    >
                      {severityData.map((entry) => (
                        <Cell key={entry.name} fill={severityColor(entry.name)} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                      labelStyle={{ color: "#e2e8f0" }}
                      formatter={(value, name) => [value, String(name).toUpperCase()]}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="flex-1 space-y-2">
                {severityData.map((entry) => (
                  <li key={entry.name} className="flex items-center justify-between text-sm">
                    <SeverityBadge severity={entry.name} />
                    <span className="text-slate-300">
                      {entry.value}{" "}
                      <span className="text-slate-500">({Math.round((entry.value / totalAlerts) * 100)}%)</span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Panel>
      </div>

      <Panel title="Events Over Time (last 24h)">
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.eventsOverTime} margin={{ left: -20, right: 10, top: 10 }}>
              <defs>
                <linearGradient id="eventsGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={SEQUENTIAL_HUE} stopOpacity={0.4} />
                  <stop offset="100%" stopColor={SEQUENTIAL_HUE} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="time" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} interval={2} />
              <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                labelStyle={{ color: "#e2e8f0" }}
              />
              <Area
                type="monotone"
                dataKey="count"
                stroke={SEQUENTIAL_HUE}
                strokeWidth={2}
                fill="url(#eventsGradient)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Top Source IPs">
          {data.topSourceIps.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">No source IPs recorded yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.topSourceIps} layout="vertical" margin={{ left: 10, right: 20 }}>
                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                  <YAxis
                    type="category"
                    dataKey="source_ip"
                    stroke="#64748b"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    width={110}
                  />
                  <Tooltip
                    contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                    labelStyle={{ color: "#e2e8f0" }}
                    cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
                  />
                  <Bar dataKey="event_count" name="Events" fill={SEQUENTIAL_HUE} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Panel>

        <Panel title="Recent Alerts" action={<Link to="/alerts" className="text-xs text-cyan-400 hover:text-cyan-300">View all</Link>}>
          {data.recentAlerts.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">No alerts yet.</p>
          ) : (
            <ul className="space-y-3">
              {data.recentAlerts.map((alert) => (
                <li key={alert.id} className="flex items-start justify-between gap-3 border-b border-slate-800/60 pb-3 last:border-0 last:pb-0">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-200">{alert.title}</p>
                    <p className="mt-0.5 text-xs text-slate-500">{formatRelativeTime(alert.last_triggered_at)}</p>
                  </div>
                  <SeverityBadge severity={alert.severity} />
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
    </div>
  );
}
