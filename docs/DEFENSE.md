# Defense preparation guide

Audience: a teammate preparing to present **Arbiter Lite**. Repository: <https://github.com/Hrusha782/arbiter-lite>. Read [README.md](../README.md) first, then [REPORT.md](../REPORT.md); `⏳ TODO` blocks in the report show what is still being collected. File:line references below point to the current `main`.

## 1. 30-second pitch

Arbiter Lite is a small REST service that reproduces the core of the Arbiter orchestrator: each request is routed to a mode (`quick`, `study`, `idea`, `research`, `planned`) by a rules router or an optional HTTP router (Laya) with automatic fallback, and chat history lives in a database with `/clear` and `/reply`. There are no LLM calls and no secrets. The point of the project is the delivery pipeline: every push goes through Ruff and pytest in GitHub Actions, tagged releases are published as versioned images to GHCR, the whole stack starts with one `docker compose up`, and Prometheus and Grafana show requests, latency, errors and availability, which we verified with a k6 load test.

## 2. Architecture in one minute

Client → FastAPI (`app/main.py`) → router (`RulesRouter` by default, `LayaRouter` when `ROUTER_BACKEND=laya`) → SQLAlchemy → PostgreSQL in Compose (SQLite locally and in tests). A middleware counts every request and its duration; `/metrics` exposes them; Prometheus scrapes every 5 s; Grafana reads Prometheus. The diagram is in the [README](../README.md#architecture).

## 3. Criterion by criterion: what to show and where

| # | Criterion | Show | Where |
| --- | --- | --- | --- |
| 1 | Public repository | Open the repo while logged out (private window) | <https://github.com/Hrusha782/arbiter-lite> |
| 2 | No secrets | `.gitignore` (`.env`, `.env.*` ignored) and `.dockerignore`; CI uses `GITHUB_TOKEN` only; run the scan command; Settings → Secrets screenshot | [.gitignore:8-10](../.gitignore), [.dockerignore:8-9](../.dockerignore), [ci.yml:49](../.github/workflows/ci.yml); `git grep -nIE 'gh[p]_\|github_[p]at_\|AKIA[0-9A-Z]{16}\|BEGIN [A-Z ]*PRIVATE KEY'` |
| 3 | README with startup | Scroll to Quick start; every command is copy-pasteable | [README.md](../README.md#quick-start-docker-compose) |
| 4 | ≥ 2 endpoints incl. `/health` | `curl` `/health`, `/route`, `/chats`; `/docs` | [main.py:98-105](../app/main.py) (`/health`), [main.py:107-109](../app/main.py) (`/route`), [main.py:183-185](../app/main.py) (`/metrics`), [smoke.sh](../scripts/smoke.sh) |
| 5 | CI on push/PR | Triggers; Actions history with red and green runs; PR #1 | [ci.yml:2-7](../.github/workflows/ci.yml); [PR #1](https://github.com/Hrusha782/arbiter-lite/pull/1); [red run](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569), [green run](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325955267) |
| 6 | Static analysis | Ruff step with `--output-format=github`; show the `F401` / `I001` annotations in the red run; rule sets in pyproject | [ci.yml:23-26](../.github/workflows/ci.yml), [pyproject.toml:1-6](../pyproject.toml) |
| 7 | Single command | `docker compose up -d --build`, then `docker compose ps` | [docker-compose.yml:1-51](../docker-compose.yml) |
| 8 | Versioned image | GHCR package page with tags `0.1.0`, `sha-…`, `latest`; `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0` | [ci.yml:36-67](../.github/workflows/ci.yml) (tag rules at lines 55-58), [Dockerfile:11-14](../Dockerfile) |
| 9 | Prometheus + Grafana | Prometheus **Status → Targets**, then Grafana dashboard **Arbiter Lite** | [prometheus.yml:1-10](../monitoring/prometheus/prometheus.yml), [metrics.py:24-46](../app/metrics.py), [arbiter-lite.json](../monitoring/grafana/dashboards/arbiter-lite.json) |
| 10 | Load test | `loadtest/report/` files, results table in REPORT, Grafana screenshot of the same window | [k6-route.js:5-12](../loadtest/k6-route.js) (stages and thresholds), [REPORT.md](../REPORT.md#stage-7-load-test-and-correlation-criterion-10) |

## 4. Ten-minute demo script

Prepare in advance: stack running (`docker compose up -d --build`), Grafana logged in (`admin` / `admin`) on the **Arbiter Lite** dashboard, browser tabs open for the steps below, a terminal in the repo root.

| Min | Step | Action | Say |
| --- | --- | --- | --- |
| 0:00 | 1. GitHub repo | Open the repo, show it is public, tag `v0.1.0`, commit history | "Public repo, no secrets, history is clean." |
| 1:00 | 2. README / REPORT | Quick start, endpoints table, criteria table, REPORT stages | "Everything is reproducible from the README." |
| 2:00 | 3. Actions red → green | Actions tab: failed run of PR #1, then the green one, merged | "A deliberate lint error was caught by CI and fixed by a revert." |
| 3:00 | 4. Ruff annotations | Open the red run: `F401` / `I001` annotations on `tests/test_health.py` | "Ruff runs with `--output-format=github`, so errors appear inline." |
| 3:45 | 5. GHCR + pull | Package page with tags; in terminal `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0` | "The image is versioned by git tag and commit SHA." |
| 4:30 | 6. Compose + smoke | `docker compose ps`; `./scripts/smoke.sh` | "One command starts app, PostgreSQL, Prometheus, Grafana." |
| 5:15 | 7. `/metrics` | `curl -s 127.0.0.1:8080/metrics \| grep http_requests_total` | "Counters by method, route template and status." |
| 5:45 | 8. Prometheus targets | <http://127.0.0.1:9090/targets> | "Target `arbiter-lite` is UP, scrape every 5 s." |
| 6:15 | 9. Grafana during k6 | Start `BASE_URL=http://127.0.0.1:8080 k6 run loadtest/k6-route.js` in a terminal and show the panels moving | "20 VUs, thresholds p95 < 500 ms and errors < 1%." |
| 8:15 | 10. Errors and outage | `curl -i 127.0.0.1:8080/chats/9999` (404); `docker compose stop db`, `curl -i 127.0.0.1:8080/health` (503); `docker compose start db` | "Errors and availability are visible on the dashboard." |
| 9:30 | Wrap-up | Open [REPORT.md](../REPORT.md) results table | "Measured results and the Grafana correlation are in the report." |

Tip: the k6 run takes 2 minutes; start it at minute 6 and talk through steps 6-8 results while it runs, or run it earlier and show the screenshot as a fallback. Do the `db` stop/start last and wait a few seconds before the final `/health`.

## 5. Likely examiner questions

- **Why FastAPI?** Async-capable, automatic OpenAPI docs at `/docs`, Pydantic validation, and it is easy to test with `TestClient`.
- **Why Ruff?** One fast tool replaces flake8, isort and pyupgrade; its `github` output format creates inline annotations in PRs. Rule sets `E, F, I, B, UP` ([pyproject.toml:5-6](../pyproject.toml)).
- **How are secrets handled?** None are in the repo. `.gitignore` excludes `.env*`; CI uses the automatic `GITHUB_TOKEN`; compose defaults are local-demo values that can be overridden by environment variables; real credentials would go to GitHub Secrets.
- **How is the image versioned?** `docker/metadata-action` derives tags from git: tag `v0.1.0` → `0.1.0`, every push → `sha-<commit>`, `main` → `latest` ([ci.yml:55-58](../.github/workflows/ci.yml)). The version is also baked in as `APP_VERSION` and returned by `/`.
- **Why does the docker job not run on PRs?** Publishing images from unreviewed code is unsafe; `if: github.event_name == 'push'` ([ci.yml:38](../.github/workflows/ci.yml)).
- **What does p95 mean?** 95% of requests were faster than this value; 5% were slower. It reflects user-visible latency better than the average. Our threshold is p95 < 500 ms.
- **How does Prometheus scraping work?** Prometheus pulls `/metrics` from `app:8000` every 5 seconds ([prometheus.yml:1-8](../monitoring/prometheus/prometheus.yml)); counters and histogram buckets are stored as time series, and Grafana computes rates and quantiles with PromQL.
- **Why do k6 and Grafana latencies differ?** k6 measures client-side time including network; Grafana measures server-side handling time. Also, Grafana rates are averaged over a window.
- **What does "Availability" measure?** Prometheus scrape success (`up`), not database health; `/health` is the DB check.
- **What happens when Laya is down?** `LayaRouter` catches network/HTTP/abstain/malformed cases, increments `arbiter_router_fallbacks_total{reason}` and answers with the rules router (`backend: rules-fallback`) ([router_backends.py:63-90](../app/router_backends.py)). The service stays up.
- **What happens when the DB is down?** `/health` returns `503` ([main.py:98-105](../app/main.py)); other DB endpoints fail with 5xx; the app recovers after `docker compose start db` thanks to `pool_pre_ping`.
- **What is `/clear`?** It sets `superseded = true` on the chat's active messages ([main.py:49-59](../app/main.py)); history is preserved and can be shown with `include_superseded=true`.
- **Why are the ports bound to 127.0.0.1?** The demo has no authentication, so nothing is exposed to the network.

## 6. Pre-defense checklist

- [ ] `git switch main && git pull`; `git status` is clean; the latest Actions run on `main` is green.
- [ ] GHCR package is **Public**; `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0` works without login.
- [ ] Docker daemon running, user in the `docker` group; no other process on ports 8080, 9090, 3000.
- [ ] `docker compose up -d --build` finished; `docker compose ps` shows everything running/healthy; `./scripts/smoke.sh` prints `Smoke OK`.
- [ ] Prometheus target `arbiter-lite` is UP; the Grafana dashboard shows data.
- [ ] `k6 version` works; `loadtest/report/` contains `k6-output.txt` and `summary-<date>.json`.
- [ ] All `⏳ TODO` blocks in REPORT.md are replaced with results; screenshots are in `docs/screenshots/`.
- [ ] Browser tabs ready: repo, Actions (red and green runs), PR #1, GHCR package, Prometheus targets, Grafana.
- [ ] Backup: screenshots of every step in case the network or Docker fails.
- [ ] The instructor has repository access (public link in the report).
