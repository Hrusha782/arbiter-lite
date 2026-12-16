# Arbiter Lite

[![CI](https://github.com/Hrusha782/arbiter-lite/actions/workflows/ci.yml/badge.svg)](https://github.com/Hrusha782/arbiter-lite/actions/workflows/ci.yml)
[![GHCR](https://img.shields.io/badge/ghcr.io-hrusha782%2Farbiter--lite-blue?logo=docker)](https://github.com/Hrusha782/arbiter-lite/pkgs/container/arbiter-lite)

**Arbiter Lite** is a lightweight REST service that reproduces the core ideas of the Arbiter orchestrator: every request is routed to a mode (`quick`, `study`, `idea`, `research`, `planned`) by a pluggable router (the deterministic `RulesRouter` or an HTTP `LayaRouter` that falls back to rules when Laya is unavailable), and chat history is stored in a database with the `/clear` (messages are marked *superseded*, not deleted) and `/reply <id>` commands. The assistant is a deterministic stub: there are **no LLM calls, no private packages, no model weights and no secrets** in this repository. The project demonstrates the full path *code change → CI → versioned image → run → metrics → load test*.

## Architecture

```mermaid
flowchart LR
    client["Client: curl / k6"] --> api["FastAPI app :8000"]
    api --> router{"Router"}
    router -->|default| rules["RulesRouter"]
    router -->|ROUTER_BACKEND=laya| laya["LayaRouter (HTTP)"]
    laya -.->|error / abstain / malformed| rules
    api --> orm["SQLAlchemy 2.0"]
    orm --> pg[("PostgreSQL (Compose) / SQLite (local, tests)")]
    prom["Prometheus :9090"] -->|scrape /metrics every 5s| api
    graf["Grafana :3000"] -->|PromQL| prom
```

Delivery pipeline: `git push / PR` → GitHub Actions (Ruff + pytest) → GHCR image (pushes to `main` and `v*` tags only).

## Features

- Request routing: `RulesRouter` (keyword rules) and `LayaRouter` (HTTP backend with automatic fallback and a fallback counter).
- Chat history with `/clear` (marks messages superseded) and `/reply <id> <text>` (quotes a message of the same chat, even a superseded one).
- Health check that verifies the database (`503` when the DB is unavailable).
- Prometheus metrics and a provisioned 6-panel Grafana dashboard.
- Single-command startup with Docker Compose (app + PostgreSQL + Prometheus + Grafana).
- CI with Ruff (static analysis) and pytest; versioned image published to GHCR.
- k6 load-test scenario with thresholds.

## Endpoints

Set `B=http://127.0.0.1:8080`. Include `Content-Type: application/json` for JSON bodies.

| Method | Path | Description | Example |
| --- | --- | --- | --- |
| GET | `/` | Service name and version | `curl -fsS "$B/"` |
| GET | `/health` | DB status; `503` if the DB is unavailable | `curl -fsS "$B/health"` |
| POST | `/route` | Routing decision: mode, probabilities, domains, backend | `curl -fsS "$B/route" -H 'Content-Type: application/json' -d '{"request":"Explain Python"}'` |
| POST | `/chats` | Create a chat (`201`) | `curl -fsS "$B/chats" -H 'Content-Type: application/json' -d '{"title":"Demo"}'` |
| GET | `/chats/{chat_id}` | Chat metadata (`404` if missing) | `curl -fsS "$B/chats/1"` |
| POST | `/chats/{chat_id}/messages` | Send a message; returns the user/assistant pair. Handles `/clear` and `/reply <id> <text>` | `curl -fsS "$B/chats/1/messages" -H 'Content-Type: application/json' -d '{"content":"Explain Python"}'` |
| GET | `/chats/{chat_id}/messages` | History; `?include_superseded=true` also returns cleared messages | `curl -fsS "$B/chats/1/messages?include_superseded=true"` |
| POST | `/chats/{chat_id}/clear` | Mark all active messages superseded; returns their count | `curl -fsS -X POST "$B/chats/1/clear"` |
| GET | `/messages/{message_id}` | A single message, even if superseded | `curl -fsS "$B/messages/1"` |
| GET | `/metrics` | Prometheus metrics | `curl -fsS "$B/metrics"` |

Interactive OpenAPI UI: <http://127.0.0.1:8080/docs>. Posting `{"content":"/reply 1 continue"}` after a clear injects the selected same-chat message into the next response; IDs from other chats are rejected with `400`.

## Quick start (Docker Compose)

Requirements: Docker Engine and Docker Compose v2. No environment file is needed.

```sh
git clone https://github.com/Hrusha782/arbiter-lite.git
cd arbiter-lite
docker compose up -d --build     # or: docker-compose up
docker compose ps                # all services running, db and app healthy
./scripts/smoke.sh               # end-to-end check: health, route, chat, clear, reply, metrics
```

| Service | URL | Notes |
| --- | --- | --- |
| App (API) | <http://127.0.0.1:8080> | `/health`, `/docs`, `/metrics` |
| Prometheus | <http://127.0.0.1:9090> | **Status → Targets** must show `arbiter-lite` as UP |
| Grafana | <http://127.0.0.1:3000> | **Dashboards → Arbiter Lite**; local demo login `admin` / `admin` (from `GRAFANA_ADMIN_PASSWORD` default in `docker-compose.yml`) |

PostgreSQL is not published on the host. All published ports are bound to loopback (`127.0.0.1`). The API does not authenticate callers. `docker compose down` stops the stack and keeps the PostgreSQL volume (`postgres-data`); add `-v` to delete it.

## Local development

Python 3.12 is used by CI and the image.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest -q
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
```

The default database is `sqlite:///./arbiter-lite.db`; tests use SQLite. To try the optional real Laya on a VPS you can access, keep a tunnel open and start the API with the Laya backend:

```sh
ssh -N -L 8010:127.0.0.1:8010 <vps>
curl -fsS http://127.0.0.1:8010/health
ROUTER_BACKEND=laya LAYA_URL=http://127.0.0.1:8010 \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8080
```

If no usable Laya response arrives, routing falls back to rules (`backend` = `rules-fallback`); `/health` checks the database, not Laya. For native Linux Docker, `host.docker.internal` resolves to the Docker host gateway, not to the host loopback: forward to the gateway address only (for example `ssh -N -L 172.17.0.1:8010:127.0.0.1:8010 <vps>`), then run `ROUTER_BACKEND=laya docker compose up`.

## Configuration

Application settings (`app/config.py`) are read from environment variables; Compose variables come from `docker-compose.yml`.

| Variable | Default | Used by | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./arbiter-lite.db` (image: `sqlite:////data/arbiter-lite.db`; Compose: PostgreSQL DSN) | app | SQLAlchemy URL |
| `ROUTER_BACKEND` | `rules` | app | `rules` or `laya` |
| `LAYA_URL` | `http://host.docker.internal:8010` | app | Laya base URL |
| `LAYA_TIMEOUT` | `2.0` | app | Laya request timeout, seconds (> 0) |
| `APP_VERSION` | `0.1.0` | app, image build arg | Reported by `/` and `/health` |
| `LOG_LEVEL` | `INFO` | app | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `POSTGRES_USER` | `arbiter` | Compose | PostgreSQL user |
| `POSTGRES_PASSWORD` | `arbiter` | Compose | PostgreSQL password |
| `POSTGRES_DB` | `arbiter` | Compose | PostgreSQL database |
| `GRAFANA_ADMIN_PASSWORD` | `admin` | Compose | Grafana admin password |
| `APP_IMAGE` | `ghcr.io/hrusha782/arbiter-lite` | Compose | Image name for the `app` service |

> The defaults are **for a local loopback-only demo**. Set real values via environment variables, and keep real credentials in GitHub Secrets or your own environment, never in the repository. PostgreSQL applies its credentials on the first start with a fresh volume; use URL-safe values with the provided DSN template.

## CI/CD

Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

- **Triggers:** push to `main`, push of `v*` tags, pull requests to `main`.
- **Job `lint-test`:** `ruff check --output-format=github .` (inline annotations in the PR), `ruff format --check .`, `pytest -q --junitxml=pytest-report.xml`; the JUnit file is uploaded as the `pytest-report` artifact.
- **Job `docker`:** runs only on push (not on pull requests) after `lint-test` passes; logs in to GHCR with the built-in `GITHUB_TOKEN`, builds and pushes the image.
- **Image tags:** `0.1.0` (from tag `v0.1.0`), `sha-<short-commit>`, and `latest` (default branch only).

```sh
docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0
docker run --rm -p 127.0.0.1:8080:8000 ghcr.io/hrusha782/arbiter-lite:0.1.0
# Alternative: save and load the image locally
docker save -o arbiter-lite-0.1.0.tar ghcr.io/hrusha782/arbiter-lite:0.1.0
docker load -i arbiter-lite-0.1.0.tar
```

The [GHCR package](https://github.com/Hrusha782/arbiter-lite/pkgs/container/arbiter-lite) is **Public**; the `0.1.0` manifest is accessible anonymously. Standalone `docker run` uses SQLite inside the disposable container; stop Compose first if it occupies port 8080. To publish a new version: `git tag v0.1.1 && git push origin v0.1.1`.

## Monitoring

Prometheus scrapes `app:8000/metrics` every 5 seconds (`monitoring/prometheus/prometheus.yml`). Application metrics (`app/metrics.py`):

| Metric | Type | Labels |
| --- | --- | --- |
| `http_requests_total` | counter | `method`, `path`, `status` |
| `http_request_duration_seconds` | histogram | `method`, `path` |
| `arbiter_routes_total` | counter | `mode`, `backend` |
| `arbiter_router_fallbacks_total` | counter | `reason` (`network`, `http`, `malformed`, `abstain`) |
| `arbiter_app_info` | info | `version`, `router_backend` |

The Grafana dashboard **Arbiter Lite** is provisioned automatically (`monitoring/grafana/dashboards/arbiter-lite.json`) and has 6 panels: **Request rate**, **Latency p50 / p95**, **HTTP errors**, **Availability (Prometheus scrape)**, **Routes by mode**, **Laya fallbacks in the last 5m**. The availability panel measures scrape success (`up`), not DB health.

## Load testing

Tool: [k6](https://k6.io/) (on Arch/CachyOS: `yay -S k6`). Scenario: [`loadtest/k6-route.js`](loadtest/k6-route.js).

```sh
mkdir -p loadtest/results
BASE_URL=http://127.0.0.1:8080 k6 run loadtest/k6-route.js 2>&1 | tee loadtest/results/k6-output.txt
```

Profile: ramp to 20 VUs in 30 s, hold 60 s, ramp down 30 s (2 minutes total). Each iteration does one of: `/health` (every 5th), chat message `Explain Python` (every 5th, offset 1), or `POST /route` with `Deploy Docker` (remaining 60%), then sleeps 1 s. Thresholds: `http_req_failed` rate < 1%, `http_req_duration` p(95) < 500 ms, `checks` rate > 99%. k6 writes raw data to `loadtest/results/summary.json` (git-ignored); copy the results you want to keep into the tracked directory `loadtest/report/`. Compare the same time window in Grafana; client-side k6 latency and server-side Grafana latency need not match exactly. Results are recorded in [REPORT.md](REPORT.md).

## Project structure

```text
.
├── app/                    # FastAPI service: main, config, db, models, schemas, metrics, router_backends
├── tests/                  # pytest suite (SQLite)
├── monitoring/
│   ├── prometheus/         # prometheus.yml
│   └── grafana/            # provisioning (datasource, dashboards) + arbiter-lite.json
├── loadtest/
│   ├── k6-route.js         # load scenario
│   ├── report/             # tracked load-test evidence
│   └── results/            # raw k6 output (git-ignored)
├── scripts/smoke.sh        # end-to-end smoke test
├── docs/
│   ├── DEFENSE.md          # defense preparation guide
│   └── screenshots/        # evidence screenshots
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml          # Ruff and pytest settings
├── requirements.txt / requirements-dev.txt
└── REPORT.md               # stage-by-stage report
```

## Security notes

- No credentials are stored in the repository. `.gitignore` and `.dockerignore` exclude `.env`, `.env.*` (except `.env.example`), local databases and k6 raw results.
- Demo defaults in `docker-compose.yml` (`arbiter` / `admin`) are for a loopback-only local run. Override them via environment variables.
- CI uses only the automatically issued `GITHUB_TOKEN` (permissions `contents: read`, plus `packages: write` in the `docker` job only). Any additional credentials belong in **Settings → Secrets and variables → Actions**.
- The container runs as the unprivileged user `10001`. The API has no authentication and is not meant to be exposed publicly.

## Admission criteria and evidence

The [defense report](REPORT.md) maps all ten criteria to evidence and embeds the [verified screenshots](REPORT.md#screenshot-evidence). The [defense guide](docs/DEFENSE.md) covers the live demo.

- **Compose and endpoints:** [four running services](docs/screenshots/compose-ps.png), [HTTP health response](docs/screenshots/health.png), and [smoke output](docs/screenshots/smoke-output.txt).
- **CI:** [PR #1](https://github.com/Hrusha782/arbiter-lite/pull/1), with a [Ruff failure](docs/screenshots/ci-red-run.png), a [passing PR run](docs/screenshots/ci-green-run.png), and [Actions history](docs/screenshots/actions-history.png).
- **Container:** [public GHCR package with tag `0.1.0`](docs/screenshots/ghcr-package.png) and [successful Docker pull](docs/screenshots/docker-pull.png).
- **Monitoring:** [Prometheus target UP](docs/screenshots/prometheus-targets.png), [six Grafana panels](docs/screenshots/grafana-dashboard.png), and [Grafana during the error scenario](docs/screenshots/grafana-errors.png).
- **Load:** [k6 output](loadtest/report/k6-output.txt), [JSON summary](loadtest/report/summary-2026-12-15.json), and [Grafana during k6](docs/screenshots/grafana-during-k6.png). k6 averaged **15.233 req/s** at **12.766 ms p95**, with no failed requests and all thresholds passing. The [report](REPORT.md#stage-7-load-test-and-correlation-criterion-10) compares these results with application logs and server-side Grafana metrics.

## Authors

The project has 2 authors, both GitHub collaborators of this repository:

- [Hrusha782](https://github.com/Hrusha782) — repository owner
- [P0Veli](https://github.com/P0Veli) — collaborator
