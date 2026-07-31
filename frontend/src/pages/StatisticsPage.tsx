import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  fetchAlertsByRule,
  fetchEventsBySourceType,
  fetchTopSourceIps,
  type RuleBreakdownItem,
  type SourceTypeBreakdownItem,
  type TopSourceIpItem,
} from "../api/statsApi";
import Panel from "../components/Panel";
import { sourceTypeColor } from "../lib/chartColors";
import { formatRuleName, formatSourceType } from "../lib/format";

const RANGE_OPTIONS = [
  { label: "24 hours", hours: 24 },
  { label: "7 days", hours: 24 * 7 },
  { label: "30 days", hours: 24 * 30 },
];

interface StatsData {
  alertsByRule: RuleBreakdownItem[];
  eventsBySourceType: SourceTypeBreakdownItem[];
  topSourceIps: TopSourceIpItem[];
}

export default function StatisticsPage() {
  const [hours, setHours] = useState(24);
  const [data, setData] = useState<StatsData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const [alertsByRule, eventsBySourceType, topSourceIps] = await Promise.all([
          fetchAlertsByRule(),
          fetchEventsBySourceType(),
          fetchTopSourceIps(20, hours),
        ]);
        setData({ alertsByRule, eventsBySourceType, topSourceIps });
      } catch {
        setError("Unable to load statistics.");
      }
    }

    void load();
  }, [hours]);

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Analytics</p>
          <h1 className="mt-1 text-3xl font-bold text-white">Statistics</h1>
        </div>
        <div className="flex gap-2">
          {RANGE_OPTIONS.map((option) => (
            <button
              key={option.hours}
              onClick={() => setHours(option.hours)}
              className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition ${
                hours === option.hours
                  ? "border-cyan-500/50 bg-cyan-500/10 text-cyan-300"
                  : "border-slate-700 text-slate-400 hover:border-slate-500"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </header>

      {error && <p className="text-sm text-rose-300">{error}</p>}
      {!error && !data && <p className="text-sm text-slate-400">Loading statistics...</p>}

      {data && (
        <>
          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title="Alerts by Rule">
              {data.alertsByRule.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">No alerts yet.</p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.alertsByRule} margin={{ left: -20, right: 10, top: 10 }}>
                      <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
                      <XAxis
                        dataKey="rule_name"
                        tickFormatter={formatRuleName}
                        stroke="#64748b"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                        interval={0}
                        angle={-15}
                        textAnchor="end"
                        height={50}
                      />
                      <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                        labelStyle={{ color: "#e2e8f0" }}
                        labelFormatter={(label) => formatRuleName(String(label))}
                        cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
                      />
                      <Bar dataKey="count" name="Alerts" fill="#3987e5" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Panel>

            <Panel title="Events by Source Type">
              {data.eventsBySourceType.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">No events yet.</p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.eventsBySourceType} margin={{ left: -20, right: 10, top: 10 }}>
                      <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
                      <XAxis
                        dataKey="source_type"
                        tickFormatter={formatSourceType}
                        stroke="#64748b"
                        fontSize={11}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} allowDecimals={false} />
                      <Tooltip
                        contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                        labelStyle={{ color: "#e2e8f0" }}
                        labelFormatter={(label) => formatSourceType(String(label))}
                        cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
                      />
                      <Bar dataKey="count" name="Events" radius={[4, 4, 0, 0]}>
                        {data.eventsBySourceType.map((entry) => (
                          <Cell key={entry.source_type} fill={sourceTypeColor(entry.source_type)} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Panel>
          </div>

          <Panel title={`Top Source IPs (${RANGE_OPTIONS.find((r) => r.hours === hours)?.label})`}>
            {data.topSourceIps.length === 0 ? (
              <p className="py-8 text-center text-sm text-slate-500">No source IPs in this range.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-800 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-4 py-3 font-medium">Rank</th>
                      <th className="px-4 py-3 font-medium">Source IP</th>
                      <th className="px-4 py-3 font-medium text-right">Events</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.topSourceIps.map((item, index) => (
                      <tr key={item.source_ip} className="border-b border-slate-800/60 last:border-0">
                        <td className="px-4 py-2.5 text-slate-500">{index + 1}</td>
                        <td className="px-4 py-2.5 text-slate-200">{item.source_ip}</td>
                        <td className="px-4 py-2.5 text-right text-slate-300">{item.event_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}
