# Architecture

This document covers how Sentinel (v1.0) is put together: the system boundary, the
backend's internal layering, and the path a log line takes from upload to alert.

## System overview

```mermaid
flowchart LR
    subgraph Client
        Browser["Browser"]
    end

    subgraph "Docker network"
        FE["React SPA<br/>(Vite dev server, :5173)"]
        BE["FastAPI backend<br/>(:8000)"]
        DB[("PostgreSQL 16<br/>(:5432 in-container)")]
    end

    Browser -->|HTTPS / JWT bearer| FE
    FE -->|"/api/* (proxied)"| BE
    BE -->|SQLAlchemy| DB
```

In development the frontend and backend run as separate processes (Vite proxies
`/api` to the backend so there's no CORS dance), but `docker-compose.yml` runs all
three as containers on one network. Only Postgres needs a container in day-to-day
development — see [INSTALLATION.md](INSTALLATION.md).

## Backend layering

The backend follows a conventional layered structure. Each layer only talks to the
one below it — routes never touch the database directly, and services never
import FastAPI:

```mermaid
flowchart TD
    Route["Routes (app/api/routes)<br/>parse HTTP, call a service, map exceptions to status codes"]
    Service["Services (app/services)<br/>business rules, framework-agnostic"]
    Repo["Repositories (app/repositories)<br/>the only layer that touches SQLAlchemy"]
    Model["Models (app/models)<br/>ORM table definitions"]

    Route --> Service
    Service --> Repo
    Repo --> Model
```

A couple of routes (`events`, `alerts`, `stats`) call repositories directly since
there's no business logic to abstract for a read-only search or aggregate query -
adding a service layer there would just be an extra file that forwards arguments.

Detection rules and log parsers each get their own small package
(`app/services/detection/`, `app/services/parsers/`) using a Strategy pattern:
one class per rule or per log format, all implementing the same interface, plus a
registry that dispatches by name. Adding a new log source or detection rule means
writing one new file, not touching existing ones.

## Log processing pipeline

This is the part that matters most - it's the actual data path from "someone
uploads a file" to "an alert shows up on the dashboard":

```mermaid
flowchart TD
    Upload["POST /api/logs/upload or /api/logs/ingest"]
    Split["Split into individual lines<br/>(one RawLog row per line, always)"]
    Hash1{"content_hash already seen?"}
    StoreRaw["Store RawLog<br/>(verbatim, never mutated)"]
    Skip1["Skip - already ingested"]
    Parser["Parser for this source_type<br/>(syslog / apache / windows_event / generic)"]
    Fail["parse_status = failed<br/>(raw log is still kept)"]
    Hash2{"event_hash already seen?"}
    Extend["Bump occurrence_count + last_seen_at<br/>on the existing ParsedEvent"]
    NewEvent["Create a new ParsedEvent<br/>(normalized fields + raw_fields JSON)"]
    Detect["DetectionService runs all 4 rules<br/>against the event"]
    Fire{"Any rule's threshold crossed?"}
    HotAlert{"Matching alert already open<br/>for this rule + IP/user, still in window?"}
    ExtendAlert["Extend it (bump count, re-check severity)"]
    NewAlert["Create a new Alert"]
    Done["No alert"]

    Upload --> Split --> Hash1
    Hash1 -- yes --> Skip1
    Hash1 -- no --> StoreRaw --> Parser
    Parser -- error --> Fail
    Parser -- ok --> Hash2
    Hash2 -- yes --> Extend
    Hash2 -- no --> NewEvent
    Extend --> Detect
    NewEvent --> Detect
    Detect --> Fire
    Fire -- no --> Done
    Fire -- yes --> HotAlert
    HotAlert -- yes --> ExtendAlert
    HotAlert -- no --> NewAlert
```

Two things worth calling out because they're easy to get wrong:

- **Two separate dedup layers.** Raw dedup (`content_hash`) stops the exact same
  bytes from being stored twice - useful when a file gets re-uploaded. Event dedup
  (`event_hash`, built from source type + host + IP + user + event id + message,
  deliberately excluding timestamp) collapses a repeating event into one row with
  a counter instead of flooding the table. A brute-force attempt that varies its
  source port each time won't dedup at the event level (different message each
  time) - which is exactly what you want, since each attempt should count toward
  the detection threshold.
- **Detection reads `last_seen_at`, not `event_time`.** `event_time` is frozen at
  the row's first occurrence; `last_seen_at` moves forward on every repeat. Using
  the wrong one means a detection rule's time window silently anchors itself to
  the first time something happened rather than the most recent one - an actual
  bug that showed up during Phase 5 testing and got fixed by switching which field
  the window math reads from.

## Data model

```mermaid
erDiagram
    USER ||--o{ RAW_LOG : submits
    RAW_LOG }o--o| PARSED_EVENT : "parses into"
    PARSED_EVENT ||--o{ ALERT_EVENT : "linked from"
    ALERT ||--o{ ALERT_EVENT : links

    USER {
        int id PK
        string email
        string hashed_password
        bool is_active
    }
    RAW_LOG {
        int id PK
        string source_type
        text raw_content
        string content_hash
        string parse_status
        int submitted_by_user_id FK
        int parsed_event_id FK
    }
    PARSED_EVENT {
        int id PK
        string source_type
        string event_hash
        datetime event_time
        string host
        string source_ip
        string username
        string severity
        int occurrence_count
        datetime last_seen_at
    }
    ALERT {
        int id PK
        string rule_name
        string group_key
        string severity
        int matched_event_count
        datetime last_triggered_at
    }
    ALERT_EVENT {
        int alert_id FK
        int parsed_event_id FK
    }
```

`RawLog` and `ParsedEvent` are 1:many in this direction on purpose - many raw
lines (repeat occurrences with different raw text) can point at the same
`ParsedEvent`. `Alert` and `ParsedEvent` go through a join table because a single
event can legitimately trigger more than one rule (an SSH brute-force burst also
looks like a port scan to the volumetric rule, and that's correct - both are real
detections of the same underlying activity).
