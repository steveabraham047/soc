# Sample security logs

Used to exercise Sentinel's log collection and parsing pipeline (Phases 3–4).
Each file has one log entry per line and can be uploaded as-is via
`POST /api/logs/upload?source_type=<type>`.

| File | `source_type` | Format |
|---|---|---|
| `linux_syslog.log` | `linux_syslog` | RFC 3164 and RFC 5424 syslog lines |
| `apache_access.log` | `apache_access` | Apache/Nginx Combined Log Format |
| `windows_events.xml` | `windows_event` | One `<Event>` XML fragment per line, as produced by Event Viewer's XML export |
| `windows_events.jsonl` | `windows_event` | One JSON-rendered event per line, as a log-forwarding agent might send |

Each file deliberately includes:
- a duplicate event (same host/user/message, different timestamp) to demonstrate
  duplicate detection — the second occurrence increments `occurrence_count`
  instead of creating a new row
- one malformed line to demonstrate the parse-failure path (`parse_status=failed`,
  raw content is still stored)

Example upload:

```bash
curl -X POST "http://localhost:8000/api/logs/upload?source_type=linux_syslog" \
  -H "Authorization: Bearer <token>" \
  -F "file=@sample_logs/linux_syslog.log"
```

## Detection engine scenarios (Phase 5)

Each file below is crafted to cross exactly one detection rule's threshold when
uploaded with its matching `source_type`:

| File | `source_type` | Rule triggered |
|---|---|---|
| `attack_ssh_bruteforce.log` | `linux_syslog` | SSH Brute Force — 7 failed attempts from one IP; severity escalates from `high` to `critical` partway through |
| `attack_multiple_failed_logins.xml` | `windows_event` | Multiple Failed Logins — 4 identical Windows 4625 events for user `jdoe`, which Phase 4 dedup collapses into one `ParsedEvent` with `occurrence_count=4` (the rule sums occurrences, not rows, so it still fires) |
| `attack_port_scan.log` | `apache_access` | Port Scan (simulated) — 6 rapid requests to different paths from one IP |
| `attack_powershell.jsonl` | `windows_event` | Suspicious PowerShell — one event with several obfuscation/download indicators (`critical`), one with a single indicator (`high`) |

Check results via:

```bash
curl "http://localhost:8000/api/alerts" -H "Authorization: Bearer <token>"
```
