import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import type { AlertResponse } from "../api/alertsApi";
import {
  fetchEvent,
  fetchEventRawLogs,
  fetchEventRelatedAlerts,
  type ParsedEventResponse,
  type RawLogResponse,
} from "../api/eventsApi";
import Panel from "../components/Panel";
import SeverityBadge from "../components/SeverityBadge";
import { formatDateTime, formatRuleName, formatSourceType } from "../lib/format";

export default function IncidentDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [event, setEvent] = useState<ParsedEventResponse | null>(null);
  const [rawLogs, setRawLogs] = useState<RawLogResponse[] | null>(null);
  const [relatedAlerts, setRelatedAlerts] = useState<AlertResponse[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    const eventId = Number(id);
    setEvent(null);
    setRawLogs(null);
    setRelatedAlerts(null);
    setError(null);

    fetchEvent(eventId)
      .then(setEvent)
      .catch(() => setError("Event not found."));
    fetchEventRawLogs(eventId)
      .then(setRawLogs)
      .catch(() => setRawLogs([]));
    fetchEventRelatedAlerts(eventId)
      .then(setRelatedAlerts)
      .catch(() => setRelatedAlerts([]));
  }, [id]);

  if (error) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-rose-300">{error}</p>
        <Link to="/events" className="text-sm text-cyan-400 hover:text-cyan-300">
          &larr; Back to Events
        </Link>
      </div>
    );
  }

  if (!event) {
    return <p className="text-sm text-slate-400">Loading incident details...</p>;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link to="/events" className="text-sm text-cyan-400 hover:text-cyan-300">
          &larr; Back to Events
        </Link>
      </div>

      <header className="flex items-start justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.35em] text-cyan-400">Incident Details</p>
          <h1 className="mt-1 text-2xl font-bold text-white">
            {formatSourceType(event.source_type)} Event #{event.id}
          </h1>
        </div>
        <SeverityBadge severity={event.severity} />
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <Panel title="Event Details" className="lg:col-span-2">
          <dl className="space-y-3 text-sm">
            <Row label="Event time">{formatDateTime(event.event_time)}</Row>
            <Row label="Last seen">{formatDateTime(event.last_seen_at)}</Row>
            <Row label="Occurrences">{event.occurrence_count}</Row>
            <Row label="Host">{event.host ?? "—"}</Row>
            <Row label="Event ID">{event.event_id ?? "—"}</Row>
            <Row label="Source IP">
              {event.source_ip ? (
                <button
                  onClick={() => navigate(`/events?source_ip=${encodeURIComponent(event.source_ip!)}`)}
                  className="text-cyan-400 hover:text-cyan-300"
                >
                  {event.source_ip}
                </button>
              ) : (
                "—"
              )}
            </Row>
            <Row label="Username">
              {event.username ? (
                <button
                  onClick={() => navigate(`/events?username=${encodeURIComponent(event.username!)}`)}
                  className="text-cyan-400 hover:text-cyan-300"
                >
                  {event.username}
                </button>
              ) : (
                "—"
              )}
            </Row>
          </dl>

          <div className="mt-6">
            <p className="text-xs uppercase tracking-wide text-slate-500">Message</p>
            <p className="mt-2 rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-sm text-slate-200">
              {event.message}
            </p>
          </div>

          <div className="mt-6">
            <p className="text-xs uppercase tracking-wide text-slate-500">Raw fields</p>
            <pre className="mt-2 overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs text-slate-300">
              {JSON.stringify(event.raw_fields, null, 2)}
            </pre>
          </div>
        </Panel>

        <div className="space-y-6">
          <Panel title="Investigate">
            <div className="flex flex-col gap-2">
              {event.source_ip && (
                <button
                  onClick={() => navigate(`/events?source_ip=${encodeURIComponent(event.source_ip!)}`)}
                  className="rounded-lg border border-slate-700 px-3 py-2 text-left text-sm text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-300"
                >
                  All events from {event.source_ip}
                </button>
              )}
              {event.username && (
                <button
                  onClick={() => navigate(`/events?username=${encodeURIComponent(event.username!)}`)}
                  className="rounded-lg border border-slate-700 px-3 py-2 text-left text-sm text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-300"
                >
                  All events for {event.username}
                </button>
              )}
              {!event.source_ip && !event.username && (
                <p className="text-sm text-slate-500">No IP or username to pivot on for this event.</p>
              )}
            </div>
          </Panel>

          <Panel title="Related Alerts">
            {relatedAlerts === null && <p className="text-sm text-slate-500">Loading...</p>}
            {relatedAlerts?.length === 0 && (
              <p className="text-sm text-slate-500">
                No detection alerts reference this IP or username.
              </p>
            )}
            <ul className="space-y-3">
              {relatedAlerts?.map((alert) => {
                const content = (
                  <>
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-medium text-slate-200">{alert.title}</p>
                      <SeverityBadge severity={alert.severity} />
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      {formatRuleName(alert.rule_name)} &middot; {formatDateTime(alert.last_triggered_at)}
                    </p>
                  </>
                );
                return (
                  <li key={alert.id} className="border-b border-slate-800/60 pb-3 last:border-0 last:pb-0">
                    {alert.source_ip ? (
                      <Link
                        to={`/alerts?source_ip=${encodeURIComponent(alert.source_ip)}`}
                        className="block transition hover:opacity-80"
                      >
                        {content}
                      </Link>
                    ) : (
                      content
                    )}
                  </li>
                );
              })}
            </ul>
          </Panel>
        </div>
      </div>

      <Panel title={`Raw Log Lines ${rawLogs ? `(${rawLogs.length})` : ""}`}>
        {rawLogs === null && <p className="text-sm text-slate-500">Loading...</p>}
        <div className="space-y-2">
          {rawLogs?.map((log) => (
            <pre
              key={log.id}
              className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-xs text-slate-400"
            >
              {log.raw_content}
            </pre>
          ))}
        </div>
      </Panel>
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
