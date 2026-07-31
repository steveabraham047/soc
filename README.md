# Autonomous SOC

![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

A small SIEM built from scratch: it takes in Windows Event Logs, Linux syslog,
and Apache access logs, normalizes them into one schema, runs them through a
rule-based detection engine, and gives an analyst a dashboard and a search
interface to investigate what it found.

This is **Sentinel**, version 1.0 of a longer-term project (see
[the roadmap](docs/ROADMAP.md) for what's planned beyond it). It's a portfolio
project, built phase by phase, and it's honest about what it does and doesn't do
yet - the [roadmap](docs/ROADMAP.md) has a section specifically listing what was
deliberately left out of this version and why.

## What it actually does

- **Authentication** - JWT-based, with server-side logout (token revocation, not
  just deleting it client-side).
- **Log collection** - file upload or single-event REST ingestion, for Windows
  Event Logs (JSON or the XML Event Viewer exports), Linux syslog (RFC 3164 and
  RFC 5424), and Apache/Nginx combined log format.
- **Parsing and normalization** - each source type has its own parser, but they
  all land in the same normalized event schema, so search and detection don't
  need to know or care where an event came from.
- **Deduplication** - at two levels: identical raw log lines are never stored
  twice, and repeating events collapse into one row with an occurrence counter
  instead of flooding the database.
- **Detection engine** - four rules (SSH brute force, multiple failed logins,
  simulated port scan, suspicious PowerShell), each with dynamic severity that
  escalates based on volume or indicator count, not a fixed label per rule.
  Repeated alerts extend an existing incident instead of spawning duplicates.
- **Dashboard** - total events, alerts by severity, an events-over-time chart,
  top source IPs, and recent alerts, all backed by real aggregate queries
  rather than the frontend pulling raw rows and summing them client-side.
- **Search and investigation** - filter events by IP, username, type, severity,
  or date range; an Incident Details page per event with the raw log lines
  behind it and any alerts that reference the same IP or user; searches are
  reflected in the URL, so they're shareable and survive a page reload.

## Screenshots

<!-- Add real screenshots to docs/screenshots/ - see docs/screenshots/README.md for exactly which pages and filenames -->

| | |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Events](docs/screenshots/events.png) |
| ![Incident Details](docs/screenshots/incident-details.png) | ![Alerts](docs/screenshots/alerts.png) |

## Tech stack

| | |
|---|---|
| Backend | FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, PostgreSQL |
| Frontend | React 19, TypeScript, Tailwind CSS, React Router, Recharts, Axios |
| Auth | JWT (HS256), bcrypt password hashing |
| Infra | Docker Compose for local Postgres (and optionally the full stack) |

## Architecture

Routes call services, services call repositories, repositories are the only
layer that touches SQLAlchemy. Log parsers and detection rules are each a small
Strategy-pattern registry - one file per format or rule, dispatched by name.

The full write-up, including the data model and the exact log-to-alert pipeline,
is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Short version:

```mermaid
flowchart LR
    Browser --> FE["React SPA"]
    FE -->|"/api"| BE["FastAPI"]
    BE --> DB[("PostgreSQL")]
```

## Getting started

```bash
git clone https://github.com/steveabraham047/soc.git
cd soc
docker compose up -d db

cd backend
python -m venv venv && venv\Scripts\activate   # or source venv/bin/activate on macOS/Linux
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

```bash
# separate terminal
cd frontend
npm install
cp .env.example .env
npm run dev
```

Then open `http://localhost:5173`. There's no public sign-up page - register an
account via the API first. The full walkthrough, including what to do if
Postgres's port is already taken by something else, is in
[docs/INSTALLATION.md](docs/INSTALLATION.md).

Want to see it with data in it right away instead of an empty dashboard? Upload
the sample logs in [`sample_logs/`](sample_logs/) - there's one file per
detection rule, each written to actually trip it.

## Project structure

```
soc/
├── backend/
│   └── app/
│       ├── api/routes/       # HTTP route handlers
│       ├── services/         # business logic (auth, ingestion, detection)
│       │   ├── parsers/      # one parser per log source type
│       │   └── detection/    # one class per detection rule
│       ├── repositories/     # the only layer that talks to the database
│       ├── models/           # SQLAlchemy models
│       └── schemas/          # Pydantic request/response shapes
├── frontend/
│   └── src/
│       ├── pages/            # Dashboard, Events, Alerts, Statistics, Incident Details
│       ├── components/       # shared UI (layout, badges, pagination, panels)
│       └── api/              # typed Axios clients per resource
├── sample_logs/              # test data, including one file per detection rule
└── docs/                     # architecture, API reference, install guide, roadmap
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md) - system design, data model, and the log-to-alert pipeline
- [API Reference](docs/API.md) - every endpoint, grouped by resource, with example requests
- [Installation Guide](docs/INSTALLATION.md) - full setup, including troubleshooting
- [Roadmap](docs/ROADMAP.md) - what's planned for v1.5 through v5.0, and what v1.0 left out on purpose
- [Testing Checklist](docs/TESTING_CHECKLIST.md) - manual QA checklist (there's no automated suite yet)

## Roadmap

| Version | Codename | Focus |
|---|---|---|
| 1.0 | Sentinel | Core SIEM - **this repository** |
| 1.5 | Guardian | Threat intelligence enrichment |
| 2.0 | Hunter | Proactive threat hunting, alert lifecycle |
| 3.0 | Oracle | LLM-assisted incident summaries |
| 4.0 | Aegis | SOAR-style automated response |
| 5.0 | Nexus | Multi-tenancy and enterprise hardening |

Details and reasoning in [docs/ROADMAP.md](docs/ROADMAP.md).

## License

MIT - see [LICENSE](LICENSE).
