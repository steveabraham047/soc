import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { searchEvents, type ParsedEventResponse } from "../api/eventsApi";
import Pagination from "../components/Pagination";
import SeverityBadge from "../components/SeverityBadge";
import { formatDateTime, formatSourceType } from "../lib/format";

const SOURCE_TYPES = ["windows_event", "linux_syslog", "apache_access", "generic"];
const SEVERITIES = ["critical", "high", "medium", "low", "info"];
const LIMIT = 25;

interface Filters {
  source_type: string;
  severity: string;
  host: string;
  source_ip: string;
  username: string;
  q: string;
  start_date: string;
  end_date: string;
}

const EMPTY_FILTERS: Filters = {
  source_type: "",
  severity: "",
  host: "",
  source_ip: "",
  username: "",
  q: "",
  start_date: "",
  end_date: "",
};

function filtersFromSearchParams(params: URLSearchParams): Filters {
  return {
    source_type: params.get("source_type") ?? "",
    severity: params.get("severity") ?? "",
    host: params.get("host") ?? "",
    source_ip: params.get("source_ip") ?? "",
    username: params.get("username") ?? "",
    q: params.get("q") ?? "",
    start_date: params.get("start_date") ?? "",
    end_date: params.get("end_date") ?? "",
  };
}

export default function EventsPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState<Filters>(() => filtersFromSearchParams(searchParams));
  const [appliedFilters, setAppliedFilters] = useState<Filters>(() => filtersFromSearchParams(searchParams));
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<ParsedEventResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const result = await searchEvents({
          source_type: appliedFilters.source_type || undefined,
          severity: appliedFilters.severity || undefined,
          host: appliedFilters.host || undefined,
          source_ip: appliedFilters.source_ip || undefined,
          username: appliedFilters.username || undefined,
          q: appliedFilters.q || undefined,
          start_time: appliedFilters.start_date ? `${appliedFilters.start_date}T00:00:00Z` : undefined,
          end_time: appliedFilters.end_date ? `${appliedFilters.end_date}T23:59:59Z` : undefined,
          limit: LIMIT,
          offset,
        });
        setItems(result.items);
        setTotal(result.total);
      } catch {
        setError("Unable to load events.");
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
        <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Search &amp; Investigation</p>
        <h1 className="mt-1 text-3xl font-bold text-white">Events</h1>
      </header>

      <div className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
        <FilterSelect
          label="Event Type"
          value={filters.source_type}
          options={SOURCE_TYPES}
          format={formatSourceType}
          onChange={(v) => setFilters((f) => ({ ...f, source_type: v }))}
        />
        <FilterSelect
          label="Severity"
          value={filters.severity}
          options={SEVERITIES}
          onChange={(v) => setFilters((f) => ({ ...f, severity: v }))}
        />
        <FilterText
          label="Source IP"
          value={filters.source_ip}
          onChange={(v) => setFilters((f) => ({ ...f, source_ip: v }))}
          placeholder="203.0.113.5"
        />
        <FilterText
          label="Username"
          value={filters.username}
          onChange={(v) => setFilters((f) => ({ ...f, username: v }))}
        />
        <FilterText label="Host" value={filters.host} onChange={(v) => setFilters((f) => ({ ...f, host: v }))} />
        <FilterText
          label="Keyword"
          value={filters.q}
          onChange={(v) => setFilters((f) => ({ ...f, q: v }))}
          placeholder="Search message..."
        />
        <label className="flex flex-col gap-1 text-xs text-slate-400">
          From date
          <input
            type="date"
            value={filters.start_date}
            onChange={(e) => setFilters((f) => ({ ...f, start_date: e.target.value }))}
            className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
          />
        </label>
        <label className="flex flex-col gap-1 text-xs text-slate-400">
          To date
          <input
            type="date"
            value={filters.end_date}
            onChange={(e) => setFilters((f) => ({ ...f, end_date: e.target.value }))}
            className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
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
        {!error && isLoading && <p className="p-6 text-sm text-slate-400">Loading events...</p>}
        {!error && !isLoading && items.length === 0 && (
          <p className="p-6 text-sm text-slate-500">No events match these filters.</p>
        )}
        {!error && !isLoading && items.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Time</th>
                  <th className="px-4 py-3 font-medium">Type</th>
                  <th className="px-4 py-3 font-medium">Severity</th>
                  <th className="px-4 py-3 font-medium">Host</th>
                  <th className="px-4 py-3 font-medium">Source IP</th>
                  <th className="px-4 py-3 font-medium">Username</th>
                  <th className="px-4 py-3 font-medium">Message</th>
                  <th className="px-4 py-3 font-medium text-right">Count</th>
                </tr>
              </thead>
              <tbody>
                {items.map((event) => (
                  <tr
                    key={event.id}
                    onClick={() => navigate(`/events/${event.id}`)}
                    className="cursor-pointer border-b border-slate-800/60 last:border-0 hover:bg-slate-800/40"
                  >
                    <td className="whitespace-nowrap px-4 py-3 text-slate-400">{formatDateTime(event.event_time)}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-300">{formatSourceType(event.source_type)}</td>
                    <td className="px-4 py-3">
                      <SeverityBadge severity={event.severity} />
                    </td>
                    <td className="px-4 py-3 text-slate-300">{event.host ?? "—"}</td>
                    <td className="px-4 py-3 text-slate-300">{event.source_ip ?? "—"}</td>
                    <td className="px-4 py-3 text-slate-300">{event.username ?? "—"}</td>
                    <td className="max-w-xs truncate px-4 py-3 text-slate-300">{event.message}</td>
                    <td className="px-4 py-3 text-right text-slate-300">{event.occurrence_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination total={total} limit={LIMIT} offset={offset} onOffsetChange={setOffset} />
      </div>
    </div>
  );
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
  format = (v: string) => v,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
  format?: (value: string) => string;
}) {
  return (
    <label className="flex flex-col gap-1 text-xs text-slate-400">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white outline-none focus:border-cyan-500"
      >
        <option value="">All</option>
        {options.map((opt) => (
          <option key={opt} value={opt}>
            {format(opt)}
          </option>
        ))}
      </select>
    </label>
  );
}

function FilterText({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <label className="flex flex-col gap-1 text-xs text-slate-400">
      {label}
      <input
        type="text"
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-slate-700 bg-slate-950/60 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-500"
      />
    </label>
  );
}
