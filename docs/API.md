# API Reference

Every endpoint below is auto-documented and testable at `/docs` (Swagger UI) once
the backend is running - this file is a curated companion for reading through the
API without spinning it up, and for pasting curl commands straight into a
terminal.

All routes are prefixed with `/api`. Every route except `/health`, `/auth/register`
and `/auth/login` requires a bearer token from the login response:

```
Authorization: Bearer <access_token>
```

## Authentication

### `POST /api/auth/register`

```json
{ "email": "analyst@example.com", "password": "at-least-8-chars", "full_name": "Jane Analyst" }
```

Returns `201` with the created user (no password field, ever). `409` if the email
is already registered.

### `POST /api/auth/login`

```json
{ "email": "analyst@example.com", "password": "at-least-8-chars" }
```

Returns `{ "access_token": "...", "token_type": "bearer" }`. `401` on bad
credentials. Tokens are HS256 JWTs, valid for 30 minutes by default
(`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`).

### `GET /api/auth/me`

Returns the authenticated user's profile.

### `POST /api/auth/logout`

Revokes the *current* token server-side (its `jti` is added to a denylist checked
on every request) - not just a client-side "forget the token" no-op. Returns `204`.

## Log collection

### `POST /api/logs/upload`

Multipart file upload, one log entry per line. `source_type` is a query param:
`windows_event`, `linux_syslog`, `apache_access`, or `generic`.

```bash
curl -X POST "http://localhost:8000/api/logs/upload?source_type=linux_syslog" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@sample_logs/linux_syslog.log"
```

```json
{
  "filename": "linux_syslog.log",
  "source_type": "linux_syslog",
  "lines_received": 6,
  "raw_logs_stored": 6,
  "raw_duplicates_skipped": 0,
  "events_parsed": 4,
  "event_duplicates": 1,
  "parse_failures": 1,
  "alerts_triggered": 0
}
```

Rejects empty files, files over the configured size limit (`MAX_LOG_UPLOAD_BYTES`,
5 MiB by default), and non-UTF-8 content, all with `400`.

### `POST /api/logs/ingest`

Single-event REST ingestion, for a forwarder/agent pushing one event at a time.

```bash
curl -X POST http://localhost:8000/api/logs/ingest \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"source_type": "linux_syslog", "content": "<34>Jul 30 09:00:00 web01 sshd[1]: Failed password for root from 203.0.113.5 port 4001 ssh2"}'
```

```json
{
  "raw_log_id": 101,
  "source_type": "linux_syslog",
  "raw_duplicate": false,
  "parsed": true,
  "event_duplicate": false,
  "parsed_event_id": 58,
  "parse_error": null,
  "alerts_triggered": 0
}
```

## Event search

### `GET /api/events`

Query params (all optional, all combinable): `source_type`, `severity`, `host`,
`source_ip`, `username`, `q` (keyword search in the message), `start_time`,
`end_time` (ISO 8601), `limit` (default 50, max 500), `offset`.

```bash
curl "http://localhost:8000/api/events?severity=critical&source_ip=203.0.113.5" \
  -H "Authorization: Bearer $TOKEN"
```

```json
{
  "total": 7,
  "limit": 50,
  "offset": 0,
  "items": [ { "id": 58, "source_type": "linux_syslog", "severity": "critical", "..." : "..." } ]
}
```

### `GET /api/events/{id}`

Full detail for one normalized event, including `raw_fields` (the full
source-specific field set before normalization).

### `GET /api/events/{id}/raw`

The original raw log line(s) that produced this event - there can be more than
one if the event was deduplicated.

### `GET /api/events/{id}/related-alerts`

Alerts that share this event's source IP or username. This is what powers the
"has this IP or user already been flagged?" panel on the Incident Details page.

## Alerts (detection log)

### `GET /api/alerts`

Query params: `rule_name`, `severity`, `source_ip`, `limit`, `offset`. Sorted by
`last_triggered_at` descending.

### `GET /api/alerts/{id}`

Full alert detail: `rule_name`, `group_key`, `description`, `severity`,
`matched_event_count`, `first_triggered_at`, `last_triggered_at`.

### `GET /api/alerts/{id}/events`

Every `ParsedEvent` that contributed to this alert - the evidence behind the
detection.

## Statistics

All five feed the Dashboard and Statistics pages directly.

| Endpoint | Returns |
|---|---|
| `GET /api/stats/alerts-by-severity` | `{ critical, high, medium, low, info }` counts |
| `GET /api/stats/alerts-by-rule` | `[{ rule_name, count }]`, sorted descending |
| `GET /api/stats/events-by-source-type` | `[{ source_type, count }]`, sorted descending |
| `GET /api/stats/top-source-ips?limit=10&hours=24` | `[{ source_ip, event_count }]`; `hours` is optional (all-time if omitted) |
| `GET /api/stats/events-over-time?hours=24&bucket_minutes=60` | A zero-filled time series - empty buckets are `count: 0`, not missing |

Note that "Total Events" and "Recent Alerts" on the dashboard don't have their
own stats endpoints - they're just `GET /api/events?limit=1` (read `.total`) and
`GET /api/alerts?limit=5`, since those already return everything needed.

## Health

`GET /api/health` (liveness) and `GET /api/health/db` (checks the database
connection) - neither requires authentication, both are meant for uptime checks.
