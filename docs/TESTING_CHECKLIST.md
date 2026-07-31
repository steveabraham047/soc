# Manual Testing Checklist

There's no automated test suite yet - see [ROADMAP.md](ROADMAP.md). Until there
is, this is the checklist to run through after any non-trivial change, covering
every phase's core behavior. Grouped by area so you can run just the section
that's relevant to what you touched.

## Setup

- [ ] `docker compose up -d db` brings up a healthy Postgres container
- [ ] `alembic upgrade head` applies with no errors on a fresh database
- [ ] Backend starts and `GET /api/health/db` reports `connected`
- [ ] Frontend starts and loads the homepage without console errors

## Authentication

- [ ] Register a new account - returns `201` with no password field in the response
- [ ] Register the same email again - returns `409`
- [ ] Login with correct credentials - returns a token
- [ ] Login with wrong password - returns `401`
- [ ] `GET /api/auth/me` without a token - returns `401`
- [ ] `GET /api/auth/me` with a valid token - returns the user
- [ ] Log out, then reuse the same token on any protected route - returns `401`
      (confirms server-side revocation, not just client-side token deletion)
- [ ] Log in through the UI, refresh the page - session persists (token
      rehydrated from storage, not lost on reload)
- [ ] Log out through the UI - redirected to `/login`, and navigating directly to
      `/dashboard` afterward also redirects to `/login`

## Log collection & parsing

For each source type (`linux_syslog`, `apache_access`, `windows_event` as both
JSON and XML), upload the matching file from `sample_logs/`:

- [ ] Valid lines parse successfully and appear under `/events`
- [ ] The deliberately malformed line in each file produces a `RawLog` with
      `parse_status: failed` and a `parse_error` - not a dropped/lost line
- [ ] Re-uploading the same file a second time reports every line as a raw
      duplicate (`raw_duplicates_skipped` equals the line count, nothing new
      created)
- [ ] The duplicate event built into each sample file collapses into one
      `ParsedEvent` with `occurrence_count > 1`, not a second row
- [ ] `GET /api/events/{id}/raw` on a deduplicated event returns every raw line
      that contributed to it

## Detection engine

Upload each `sample_logs/attack_*` file and confirm:

- [ ] `attack_ssh_bruteforce.log` produces an `ssh_brute_force` alert, and its
      severity is `critical` (not `high`) once the attempt count passes 2x the
      threshold partway through the file
- [ ] The same file also produces a `port_scan_simulation` alert (both rules
      legitimately fire on the same burst - this is expected, not a duplicate bug)
- [ ] `attack_multiple_failed_logins.xml` produces one `multiple_failed_logins`
      alert with `matched_event_count` reflecting summed occurrences, even though
      the four XML lines dedup into a single `ParsedEvent`
- [ ] `attack_port_scan.log` produces a `port_scan_simulation` alert
- [ ] `attack_powershell.jsonl` produces two `suspicious_powershell` alerts with
      different severities (`critical` for the multi-indicator message, `high`
      for the single-indicator one)
- [ ] Re-triggering the same rule within its correlation window extends the
      existing alert (`matched_event_count` grows, `last_triggered_at` advances)
      rather than creating a new row
- [ ] `GET /api/alerts/{id}/events` returns every contributing event

## Search & investigation

- [ ] Events page: each filter (event type, severity, source IP, username, host,
      keyword, date range) narrows results correctly on its own
- [ ] Filtering narrows results and updates the URL query string; reloading the
      URL directly reproduces the same filtered results
- [ ] Clicking an event opens its Incident Details page at `/events/{id}`
- [ ] Incident Details shows raw fields, raw log lines, and any related alerts
      sharing the event's IP or username
- [ ] The "all events from this IP / user" pivot buttons land back on `/events`
      pre-filtered correctly
- [ ] Alerts page filters (rule, severity, source IP) work independently and
      combined; a related-alert link from Incident Details lands pre-filtered
- [ ] A contributing event inside an alert's detail links through to that
      event's Incident Details page

## Dashboard & statistics

- [ ] Dashboard's five widgets all render with real (non-mock) data after
      uploading sample logs: Total Events, Alerts by Severity, Events Over Time,
      Top Source IPs, Recent Alerts
- [ ] Events Over Time shows zero-filled buckets for periods with no activity,
      not gaps in the line
- [ ] Statistics page's time-range toggle (24h / 7d / 30d) actually changes the
      data shown, not just the label
- [ ] No chart shows a broken/empty state when there's genuinely no data yet -
      each has a plain-language empty message instead

## Cross-cutting

- [ ] No endpoint under `/api` other than `/health*`, `/auth/register`, and
      `/auth/login` is reachable without a valid token
- [ ] Browser console is free of errors on every page, not just the happy path
- [ ] `npm run build` and `npm run lint` both pass with no errors
- [ ] `ruff check app` (from `backend/`) passes with no errors
