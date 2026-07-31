# Installation Guide

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) - only used
  for PostgreSQL in local development, but the full stack (frontend + backend +
  database) can also run entirely in containers
- Python 3.12+ (developed and tested on 3.14)
- Node.js 20+
- Git

You don't need PostgreSQL installed natively - it runs in a container either way.

## 1. Clone the repository

```bash
git clone https://github.com/steveabraham047/soc.git
cd soc
```

## 2. Start PostgreSQL

```bash
docker compose up -d db
```

Check it came up healthy:

```bash
docker ps --filter name=asoc-postgres
```

**If port 5432 (or whatever port is in `docker-compose.yml`) is already taken** -
this happened during development on a machine with three different native
PostgreSQL versions installed as Windows services, each quietly holding its own
port - change the `db` service's port mapping in `docker-compose.yml` (the left
side of `"5435:5432"` is the host port) and update `DATABASE_URL` in
`backend/.env` to match. The backend container itself is unaffected either way,
since it talks to Postgres over the internal Docker network at `db:5432`
regardless of what the host-side port is.

## 3. Backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

`.env` ships with working defaults for local development (matching the Docker
Compose Postgres credentials). Change `JWT_SECRET_KEY` before deploying this
anywhere real - the default is a placeholder, not a secret.

Confirm it's up:

```bash
curl http://localhost:8000/api/health/db
```

## 4. Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Leave `VITE_API_BASE_URL` empty in `.env` - the Vite dev server proxies `/api`
requests to `http://localhost:8000` on its own (see `vite.config.ts`), which
avoids CORS entirely during development.

Open `http://localhost:5173`.

## 5. Create an account and load sample data

There's no public sign-up page by design (see [ROADMAP.md](ROADMAP.md) for why),
so register through the API directly:

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"ChangeMe123","full_name":"Your Name"}'
```

Then log in through the UI, or grab a token and upload the bundled sample logs to
see the dashboard populated with real data:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"ChangeMe123"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -X POST "http://localhost:8000/api/logs/upload?source_type=linux_syslog" \
  -H "Authorization: Bearer $TOKEN" -F "file=@sample_logs/attack_ssh_bruteforce.log"
```

See [sample_logs/README.md](../sample_logs/README.md) for the full set - there's
one file per detection rule, each crafted to actually trip it.

## Running everything in Docker instead

```bash
docker compose up --build
```

This builds and runs all three services. The frontend container still talks to
the backend at `http://localhost:8000` from the browser's point of view (the
`VITE_API_BASE_URL` environment variable in `docker-compose.yml` handles that),
while the backend talks to Postgres over the internal `db` hostname.

## Troubleshooting

**`password authentication failed for user "asoc_user"`** - almost always means
something else on the machine is already listening on the port Postgres is
supposed to be mapped to, and the connection is silently reaching that other
service instead of the container. Check with `netstat -ano | grep 5432` (or
whatever port is configured) before assuming the credentials are wrong.

**Backend can't reach the database from inside Docker Compose but works
standalone** - check `depends_on.db.condition: service_healthy` is actually
being honored; a plain `depends_on: [db]` only waits for the container to start,
not for Postgres to finish initializing.

**Alembic complains about a missing revision** - run `alembic upgrade head`
again after pulling new changes; new phases add new migrations, and they don't
apply themselves.
