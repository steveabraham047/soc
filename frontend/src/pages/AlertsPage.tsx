import { useEffect, useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { fetchAlertEvents, searchAlerts, type AlertResponse } from "../api/alertsApi";
import type { ParsedEventResponse } from "../api/eventsApi";
import Pagination from "../components/Pagination";
import SeverityBadge from "../components/SeverityBadge";
import { formatDateTime, formatRuleName } from "../lib/format";

const RULE_NAMES = ["ssh_brute_force", "multiple_failed_logins", "port_scan_simulation", "suspicious_powershell"];
const SEVERITIES = ["critical", "high", "medium", "low", "info"];
const LIMIT = 25;

interface Filters {
  rule_name: string;
  severity: string;
  source_ip: string;
}

const EMPTY_FILTERS: Filters = { rule_name: "", severity: "", source_ip: "" };

function filtersFromSearchParams(params: URLSearchParams): Filters {
  return {
    rule_name: params.get("rule_name") ?? "",
    severity: params.get("severity") ?? "",
    source_ip: params.get("source_ip") ?? "",
  };
}

export default function AlertsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState<Filters>(() => filtersFromSearchParams(searchParams));
  const [appliedFilters, setAppliedFilters] = useState<Filters>(() => filtersFromSearchParams(searchParams));
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<AlertResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AlertResponse | null>(null);

  useEffect(() => {
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const result = await searchAlerts({
          rule_name: appliedFilters.rule_name || undefined,
          severity: appliedFilters.severity || undefined,
          source_ip: appliedFilters.source_ip || undefined,
          limit: LIMIT,
          offset,
        });
        setItems(result.items);
        setTotal(result.total);
      } catch {
        setError("Unable to load alerts.");
      } finally {
        setIsLoading(false);
      }
    }

    void load();
  }, [appliedFilters, offset]);

  function handleSearch() {
    setOffset(0);
    setAppliedFilters(filters);
    const params: Record<string, string> = {};
    for (const [key, value] of Object.entries(filters)) {
      if (value) params[key] = value;
    }
    setSearchParams(params);
  }

  function handleClear() {
    setFilters(EMPTY_FILTERS);
    setAppliedFilters(EMPTY_FILTERS);
    setOffset(0);
    setSearchParams({});
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Detection Log</p>
        <h1 className="mt-1 text-3xl font-bold text-white">Alerts</h1>
      </header>

      <div className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
        <label className="flex flex-col gap-1 text-xs text-slate-400">
          Rule
          <select
            value={filters.rule_name}
            onChange={(e) => setFilters((f) => ({ ...f, rule_name: e.target.value }))}
            className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
          >
            <option value="">All</option>
            {RULE_NAMES.map((rule) => (
              <option key={rule} value={rule}>
                {formatRuleName(rule)}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-slate-400">
          Severity
          <select
            value={filters.severity}
            onChange={(e) => setFilters((f) => ({ ...f, severity: e.target.value }))}
            className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
          >
            <option value="">All</option>
            {SEVERITIES.map((sev) => (
              <option key={sev} value={sev}>
                {sev}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-slate-400">
          Source IP
          <input
            type="text"
            value={filters.source_ip}
            onChange={(e) => setFilters((f) => ({ ...f, source_ip: e.target.value }))}
            className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-500"
            placeholder="203.0.113.5"
          />
        </label>
        <button
          onClick={handleSearch}
          className="rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
        >
          Search
        </button>
        <button
          onClick={handleClear}
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-slate-500"
        >
          Clear
        </button>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60">
        {error && <p className="p-6 text-sm text-rose-300">{error}</p>}
        {!error && isLoading && <p className="p-6 text-sm text-slate-400">Loading alerts...</p>}
        {!error && !isLoading && items.length === 0 && (
          <p className="p-6 text-sm text-slate-500">No alerts match these filters.</p>
        )}
        {!error && !isLoading && items.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Last Triggered</th>
                  <th className="px-4 py-3 font-medium">Rule</th>
                  <th className="px-4 py-3 font-medium">Title</th>
                  <th className="px-4 py-3 font-medium">Severity</th>
                  <th className="px-4 py-3 font-medium text-right">Matches</th>
                </tr>
              </thead>
              <tbody>
                {items.map((alert) => (
                  <tr
                    key={alert.id}
                    onClick={() => setSelected(alert)}
                    className="cursor-pointer border-b border-slate-800/60 last:border-0 hover:bg-slate-800/40"
                  >
                    <td className="whitespace-nowrap px-4 py-3 text-slate-400">
                      {formatDateTime(alert.last_triggered_at)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-300">{formatRuleName(alert.rule_name)}</td>
                    <td className="max-w-sm truncate px-4 py-3 text-slate-200">{alert.title}</td>
                    <td className="px-4 py-3">
                      <SeverityBadge severity={alert.severity} />
                    </td>
                    <td className="px-4 py-3 text-right text-slate-300">{alert.matched_event_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination total={total} limit={LIMIT} offset={offset} onOffsetChange={setOffset} />
      </div>

      {selected && <AlertDetailDrawer alert={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function AlertDetailDrawer({ alert, onClose }: { alert: AlertResponse; onClose: () => void }) {
  const [events, setEvents] = useState<ParsedEventResponse[] | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchAlertEvents(alert.id)
      .then((data) => {
        if (!cancelled) setEvents(data);
      })
      .catch(() => {
        if (!cancelled) setEvents([]);
      });
    return () => {
      cancelled = true;
    };
  }, [alert.id]);

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50" onClick={onClose}>
      <div
        className="h-full w-full max-w-lg overflow-y-auto border-l border-slate-800 bg-slate-950 p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs uppercase tracking-wide text-cyan-400">Alert #{alert.id}</p>
            <h2 className="mt-1 text-lg font-semibold text-white">{alert.title}</h2>
          </div>
          <button onClick={onClose} className="text-slate-500 hover:text-slate-300">
            ✕
          </button>
        </div>

        <div className="mt-4">
          <SeverityBadge severity={alert.severity} />
        </div>

        <p className="mt-4 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-sm text-slate-300">
          {alert.description}
        </p>

        <dl className="mt-6 space-y-3 text-sm">
          <Row label="Rule">{formatRuleName(alert.rule_name)}</Row>
          <Row label="Group key">{alert.group_key}</Row>
          <Row label="First triggered">{formatDateTime(alert.first_triggered_at)}</Row>
          <Row label="Last triggered">{formatDateTime(alert.last_triggered_at)}</Row>
          <Row label="Matched events">{alert.matched_event_count}</Row>
          <Row label="Source IP">{alert.source_ip ?? "—"}</Row>
          <Row label="Username">{alert.username ?? "—"}</Row>
          <Row label="Host">{alert.host ?? "—"}</Row>
        </dl>

        <div className="mt-6">
          <p className="text-xs uppercase tracking-wide text-slate-500">
            Contributing events {events ? `(${events.length})` : ""}
          </p>
          {events === null && <p className="mt-2 text-sm text-slate-500">Loading...</p>}
          <ul className="mt-2 space-y-2">
            {events?.map((event) => (
              <li key={event.id}>
                <Link
                  to={`/events/${event.id}`}
                  className="block rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-sm transition hover:border-cyan-500/50"
                >
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>{formatDateTime(event.event_time)}</span>
                    <span>{event.occurrence_count}x</span>
                  </div>
                  <p className="mt-1 truncate text-slate-300">{event.message}</p>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-center justify-between border-b border-slate-800/60 pb-2">
      <dt className="text-slate-500">{label}</dt>
      <dd className="text-slate-200">{children}</dd>
    </div>
  );
}
