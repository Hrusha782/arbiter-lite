# Arbiter Lite

A small REST service for demonstrating **code change → CI → versioned image → run → metrics**. It reproduces Arbiter's request routing and chat-history commands, not its agent execution. The default router is deterministic; the optional HTTP backend speaks Laya's `/route` contract. The assistant is a stub: there are no LLM calls, private packages, model weights, or router logs in this repository.

```text
curl / k6 → FastAPI → rules (default) or Laya HTTP → rules fallback
                   → SQLAlchemy → PostgreSQL (Compose) / SQLite (local, tests)
                   → /metrics ← Prometheus ← Grafana
GitHub push/PR → Ruff + pytest → GHCR image (pushes only)
```

## Start with Compose

Install Docker Engine and Docker Compose v2 (`docker-compose` or `docker compose`). From the repository root, no environment file is required:

```sh
docker-compose up
# Or run in the background with the v2 plugin:
docker compose up -d --build
./scripts/smoke.sh
```

- API and OpenAPI UI: <http://127.0.0.1:8080> and <http://127.0.0.1:8080/docs>.
- Prometheus: <http://127.0.0.1:9090>. Check **Status → Targets** after one or two scrapes.
- Grafana: <http://127.0.0.1:3000>. Open **Dashboards → Arbiter Lite**; the default local login is `admin` / `admin`.
- `docker compose down` stops the stack and keeps PostgreSQL history. Database and dashboard setup is automatic.

The defaults are **only** for a loopback-only demo. PostgreSQL is not exposed on the host. Configure `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` and `GRAFANA_ADMIN_PASSWORD` in the Compose environment if needed. PostgreSQL initializes these values on the first run with a fresh volume; use URL-safe PostgreSQL credentials with the provided DSN template. Never commit actual credentials. `APP_IMAGE`, `APP_VERSION`, `ROUTER_BACKEND`, `LAYA_URL`, `LAYA_TIMEOUT` and `LOG_LEVEL` are optional overrides. Each published Compose port is bound to loopback; the API does not authenticate callers.

## Start without Docker

Use Python 3.12 (the CI and image version), then:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
```

The default database is `sqlite:///./arbiter-lite.db`; override `DATABASE_URL` to use another database. For an optional real Laya on a VPS that you can access, keep this tunnel open in another terminal:

```sh
ssh -N -L 8010:127.0.0.1:8010 <vps>
# Check the tunnel and start the API locally:
curl -fsS http://127.0.0.1:8010/health
ROUTER_BACKEND=laya LAYA_URL=http://127.0.0.1:8010 \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
```

For native Linux Docker, `host.docker.internal` resolves to the configured Docker host gateway, not to the host's loopback. To use Laya from Compose, arrange a forward bound to **only** that Docker gateway address (not all interfaces), for example `ssh -N -L 172.17.0.1:8010:127.0.0.1:8010 <vps>` if `172.17.0.1` is the actual gateway, then run `ROUTER_BACKEND=laya docker compose up`. If no usable Laya response arrives, routing falls back to rules; `/health` checks the database, not Laya.

## API examples

Set `B=http://127.0.0.1:8080`; replace chat and message IDs with those in your responses. Include `Content-Type: application/json` for JSON bodies.

| Method and path | Example | Result |
| --- | --- | --- |
| `GET /` | `curl -fsS "$B/"` | Service and version |
| `GET /health` | `curl -fsS "$B/health"` | DB status; 503 if unavailable |
| `POST /route` | `curl -fsS "$B/route" -H 'Content-Type: application/json' -d '{"request":"Explain Python"}'` | Mode, probabilities, domains and backend |
| `POST /chats` | `curl -fsS "$B/chats" -H 'Content-Type: application/json' -d '{"title":"Demo"}'` | New chat |
| `GET /chats/{chat_id}` | `curl -fsS "$B/chats/1"` | Chat metadata |
| `POST /chats/{chat_id}/messages` | `curl -fsS "$B/chats/1/messages" -H 'Content-Type: application/json' -d '{"content":"Explain Python"}'` | User/assistant message pair |
| `GET /chats/{chat_id}/messages` | `curl -fsS "$B/chats/1/messages?include_superseded=true"` | History, including superseded messages on request |
| `POST /chats/{chat_id}/clear` | `curl -fsS -X POST "$B/chats/1/clear"` | Count of messages marked superseded |
| `GET /messages/{message_id}` | `curl -fsS "$B/messages/1"` | A message, even if superseded |
| `GET /metrics` | `curl -fsS "$B/metrics"` | Prometheus metrics |

Posting `{"content":"/clear"}` is equivalent to POSTing to the clear endpoint. Posting `{"content":"/reply 1 continue"}` after a clear injects the selected same-chat message into the next response, even if superseded. IDs from other chats are rejected. The stub shows the routing decision, the count of active messages before the new pair and a snippet of the quoted message.

## CI and image versions

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest -q
./scripts/smoke.sh
```

Ruff annotations are visible in Actions; pytest uploads a JUnit report. Pushes to `main` and `v*` tags run CI and publish after the checks pass; pull requests to `main` run checks but do not publish. A tag such as `v0.1.0` produces `0.1.0` and `sha-<short-commit>`. The main branch also updates `latest`. After the first publish, ensure the GHCR package is public. Replace `owner` below with the lowercase GitHub owner and update the placeholder in Compose and the Dockerfile when publishing the actual project.

```sh
docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0
docker run --rm -p 127.0.0.1:8080:8000 ghcr.io/hrusha782/arbiter-lite:0.1.0
# Alternative: save the versioned image built by Compose and reload it elsewhere.
docker save -o arbiter-lite-0.1.0.tar ghcr.io/hrusha782/arbiter-lite:0.1.0
docker load -i arbiter-lite-0.1.0.tar
```

Standalone `docker run` defaults to SQLite inside the disposable container. Stop Compose first if it already uses port 8080.

## Load and monitoring evidence

Run against your own local stack from the repository root, with the rules router enabled:

```sh
BASE_URL=http://127.0.0.1:8080 k6 run loadtest/k6-route.js
```

The run ramps to 20 VUs, holds one minute, and ramps down (two minutes in total). Iterations mix health, route and chat-message requests with a one-second pause. Thresholds: error rate <1%, p95 latency <500 ms, checks >99%. Raw data is written to `loadtest/results/summary.json` (ignored); record measured results and evidence in [REPORT.md](REPORT.md). Compare the same time window in Grafana: RPS by path, p50/p95, 4xx/5xx, availability, route modes and Laya fallbacks. Grafana's latency measures the server, whereas k6 measures client-side HTTP time, so they need not match exactly. The availability panel measures Prometheus scrape success, not DB health.

## Known limitations

- Local teaching service only; no auth, migrations, multi-worker metrics aggregation or LLM execution.
- PostgreSQL must be reachable at startup to initialize tables. If the DB fails after startup, `/health` returns 503. If Laya is down, inspect the fallback counter and the response's `backend` field.
- If a local port is occupied, stop the conflicting demo first or change the host port and set `BASE_URL` for the smoke/load scripts.
