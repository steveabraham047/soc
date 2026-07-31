# Roadmap

Sentinel (v1.0) is the only version that's actually built. Everything past this
point is a plan, not a promise - listed here so the direction is clear, not
because there's a committed timeline behind it.

## v1.0 — Sentinel (done)

Core SIEM functionality: authentication, log collection from three source types,
parsing and normalization, a rule-based detection engine, a dashboard, and
cross-referenced search/investigation. Everything in this repository right now.

## v1.5 — Guardian (planned)

Threat intelligence enrichment. The idea is to cross-reference `ParsedEvent`
source IPs against external threat feeds (AbuseIPDB, a curated blocklist, or
similar) at ingestion time and surface a reputation score alongside each event -
turning "203.0.113.5 tried to log in" into "203.0.113.5, seen in 40 abuse
reports this month, tried to log in." This is the most natural next step given
the data model already tracks `source_ip` everywhere.

## v2.0 — Hunter (planned)

Proactive threat hunting rather than only reactive detection: saved/scheduled
searches, the ability to pivot across a wider correlation window than the fixed
ones the current detection rules use, and probably a proper alert lifecycle
(open / acknowledged / closed / false-positive) with an audit trail - something
Sentinel deliberately left out to keep the detection engine phase focused on
generating alerts correctly before building workflow around them.

## v3.0 — Oracle (planned)

This is where an LLM would actually earn its place in the architecture: given an
alert plus its contributing events plus any Guardian enrichment, draft a
plain-English incident summary and a suggested next step. Not auto-remediation -
just taking the "reading five correlated log lines and figuring out what
happened" step off an analyst's plate.

## v4.0 — Aegis (planned)

SOAR-style automation: turning a detection into an action (block an IP at a
firewall, disable an account, open a ticket) behind an approval gate. Everything
up to Hunter is about seeing and understanding; this is about acting.

## v5.0 — Nexus (planned)

Multi-tenant, role-based access control, and the operational hardening that
matters once more than one team is relying on the platform - proper secrets
management, audit logging of who did what, horizontal scaling of the ingestion
path. None of this matters for a single-analyst demo, which is why it's last.

## Things v1.0 deliberately left out

Worth naming explicitly rather than leaving as silent gaps:

- **No self-service registration.** Accounts are provisioned via the API
  directly. This matches how real SOC tooling usually works (an admin
  provisions analyst accounts) more than it reflects a technical limitation -
  see [INSTALLATION.md](INSTALLATION.md) for the actual command.
- **No alert lifecycle.** An alert exists or it doesn't; there's no
  acknowledge/close/false-positive state. Detection generation was the goal for
  this version, not triage workflow.
- **No expired-token cleanup job.** Revoked JWTs accumulate in `revoked_tokens`
  forever rather than being purged after their natural expiry. Harmless at demo
  scale, a real problem at scale - the natural fix is a scheduled cleanup job,
  which is really a small piece of the automation that Aegis is meant to bring.
- **Port scan detection is a volumetric proxy, not a real scan detector.** The
  platform doesn't collect raw packet or connection-level data, so "port scan"
  actually means "burst of many log lines from one IP in a short window." It's
  labeled `(simulated)` everywhere in the UI and API for exactly this reason.
