# Arbiter Lite — defense report

- Repository: <https://github.com/Hrusha782/arbiter-lite> (public, default branch `main`)
- Author: Hrusha782
- Report state: 2026-12-14. Facts below were verified against GitHub (repository, PRs, Actions runs, tags). Items marked `⏳ TODO` have not been executed yet and must not be presented as done.

## Summary of admission criteria

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Public source repository | ✅ done | <https://github.com/Hrusha782/arbiter-lite> (visibility `PUBLIC`) |
| 2 | No secrets in tree or history | ✅ done (screenshot ⏳) | [.gitignore](.gitignore), [.dockerignore](.dockerignore), `GITHUB_TOKEN` only in [ci.yml](.github/workflows/ci.yml); pattern scan clean |
| 3 | Reproducible startup instructions | ✅ done (clean-host check ⏳) | [README.md](README.md#quick-start-docker-compose) |
| 4 | ≥ 2 HTTP endpoints incl. `/health` | ✅ done (live output ⏳) | [Endpoints](README.md#endpoints), [smoke.sh](scripts/smoke.sh), 17 tests |
| 5 | CI on push/PR to main with run history | ✅ done (screenshots ⏳) | [ci.yml](.github/workflows/ci.yml), [PR #1](https://github.com/Hrusha782/arbiter-lite/pull/1) |
| 6 | Static analyzer in CI | ✅ done | Ruff step, failed run with annotations: [run 49325433569](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) |
| 7 | Single-command startup (`docker-compose up`) | ⏳ pending | [docker-compose.yml](docker-compose.yml); not yet run (Docker not installed on the dev machine) |
| 8 | Versioned image in a registry | 🟡 published by CI, visibility unverified | tag `v0.1.0`; CI `docker` job succeeded ([run 49323898841](https://github.com/Hrusha782/arbiter-lite/actions/runs/49323898841)) |
| 9 | Prometheus + Grafana | ⏳ pending | configs in [monitoring/](monitoring/); screenshots and live demo not done |
| 10 | Documented load test | ⏳ pending | [k6 scenario](loadtest/k6-route.js) ready; run not executed |

## Stage 1. Repository and secrets hygiene (criteria 1, 2)

- Public repository: <https://github.com/Hrusha782/arbiter-lite>.
- Commit history (`main`):

| Commit | Description |
| --- | --- |
| `a17cf06` | feat: arbiter-lite service, CI, monitoring (tag `v0.1.0`) |
| `d49f831` | test: deliberately break CI (demo) — on branch `demo/failing-ci` |
| `6c2fe6c` | Revert "test: deliberately break CI (demo)" |
| `935418a` | Merge pull request #1 from Hrusha782/demo/failing-ci |

- Secrets: `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `*.db`, `*.sqlite*`, k6 raw results; `.dockerignore` excludes the same plus `.git`, tests and screenshots. CI authenticates to GHCR with the automatic `GITHUB_TOKEN` (`${{ secrets.GITHUB_TOKEN }}`), no personal tokens or passwords are stored. Demo defaults in `docker-compose.yml` are documented as local-only.
- Verification command: `git grep -nIE 'gh[p]_|github_[p]at_|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY'` returns no matches.

> ⏳ TODO (owner: Hrusha): take a screenshot of **Settings → Secrets and variables → Actions** (secret names only, no values) and save it as `docs/screenshots/github-secrets.png`. If no secrets are configured, the screenshot should show that the workflow relies on the built-in `GITHUB_TOKEN`.

## Stage 2. Application and endpoints (criterion 4)

FastAPI + SQLAlchemy 2.0 service (`app/`). Endpoints: `GET /`, `GET /health`, `POST /route`, `POST /chats`, `GET /chats/{chat_id}`, `POST /chats/{chat_id}/messages`, `GET /chats/{chat_id}/messages`, `POST /chats/{chat_id}/clear`, `GET /messages/{message_id}`, `GET /metrics` (full table with `curl` examples in the [README](README.md#endpoints)). The `/clear` command marks messages as superseded; `/reply <id> <text>` quotes a message of the same chat. `RulesRouter` is the default; `LayaRouter` calls an HTTP Laya and falls back to rules (`backend = rules-fallback`) on network/HTTP errors, abstentions and malformed responses.

Automated tests: `pytest -q` → 17 passed (health incl. DB outage, chats/clear, reply, routing rules, Laya success and fallbacks, metrics labels).

> ⏳ TODO (owner: Hrusha): after the stack is up, run `./scripts/smoke.sh 2>&1 | tee docs/screenshots/smoke-output.txt` (expected last line: `Smoke OK: health, route, chat, clear, reply, metrics`) and save a screenshot of `curl -s 127.0.0.1:8080/health` as `docs/screenshots/health.png`.

## Stage 3. CI and static analysis (criteria 5, 6)

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml): triggers on push to `main`, push of `v*` tags and pull requests to `main`. Job `lint-test` runs `ruff check --output-format=github .` (inline annotations), `ruff format --check .` and `pytest -q --junitxml=pytest-report.xml` (uploaded as artifact `pytest-report`). Ruff rule sets: `E, F, I, B, UP` ([pyproject.toml](pyproject.toml)). Job `docker` runs only on push after `lint-test`.

**Fail-and-fix demonstration — [PR #1 "Demo: failing CI"](https://github.com/Hrusha782/arbiter-lite/pull/1) (merged):**

| Step | Result | Link |
| --- | --- | --- |
| Deliberately broken commit `d49f831` → PR run, job `lint-test` **failed** at the *Ruff lint* step with annotations `tests/test_health.py:1:8: F401 'os' imported but unused` and `tests/test_health.py:1:1: I001 Import block is un-sorted or un-formatted`; the *Ruff format* and *Pytest* steps were skipped because Ruff failed first | ❌ failure | [run 49325433569](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) |
| Revert commit `6c2fe6c` → PR run | ✅ success | [run 49325955267](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325955267) |
| Merge of PR #1 → push run on `main` (`lint-test` and `docker` both green) | ✅ success | [run 49326057672](https://github.com/Hrusha782/arbiter-lite/actions/runs/49326057672) |

Other runs: first push to `main` ([run 49323792820](https://github.com/Hrusha782/arbiter-lite/actions/runs/49323792820), success) and tag `v0.1.0` ([run 49323898841](https://github.com/Hrusha782/arbiter-lite/actions/runs/49323898841), success). The full history is at <https://github.com/Hrusha782/arbiter-lite/actions>.

> ⏳ TODO (owner: Hrusha): CI screenshots are not in the repository yet (`docs/screenshots/` is empty). Open the runs above and save:
> - `docs/screenshots/ci-red-run.png` — failed run 49325433569 with the Ruff annotations;
> - `docs/screenshots/ci-green-run.png` — green run 49326057672;
> - `docs/screenshots/actions-history.png` — the Actions list showing both red and green runs.

## Stage 4. Container image and versioning (criterion 8)

- [Dockerfile](Dockerfile): `python:3.12-slim`, non-root user `10001`, `HEALTHCHECK` on `/health`, OCI source label.
- Versioning by CI (`docker/metadata-action`): `0.1.0` (tag `v0.1.0`), `sha-<short-commit>`, `latest` on the default branch.
- Git tag `v0.1.0` exists on origin (commit `a17cf06`). The `docker` job succeeded on the tag run, on the first `main` push and on the merge of PR #1, so the image `ghcr.io/hrusha782/arbiter-lite` was pushed.
- Not verified from the CLI: the exact tag list and the package visibility (the GitHub token available to the agent lacks the `read:packages` scope). Status: **unverified**.

> ⏳ TODO (owner: Hrusha): open <https://github.com/Hrusha782/arbiter-lite/pkgs/container/arbiter-lite> → **Package settings → Change visibility → Public**. Then verify anonymously from a Docker host:
> ```sh
> docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0
> docker image ls ghcr.io/hrusha782/arbiter-lite
> ```
> Save screenshots as `docs/screenshots/ghcr-package.png` (package page with tags) and `docs/screenshots/docker-pull.png`.

## Stage 5. Startup with Docker Compose (criterion 7)

[docker-compose.yml](docker-compose.yml) defines `db` (PostgreSQL 16 with a healthcheck), `app` (built from the Dockerfile, waits for a healthy `db`), `prometheus` (v3.5.0) and `grafana` (12.1.1). Startup: `docker compose up -d --build` (or `docker-compose up`). Ports are bound to `127.0.0.1`: app 8080, Prometheus 9090, Grafana 3000.

> ⏳ TODO (owner: Hrusha): install Docker (see *Remaining work*), then from the repository root:
> ```sh
> docker compose up -d --build
> docker compose ps
> ./scripts/smoke.sh
> ```
> Save the `docker compose ps` output as `docs/screenshots/compose-ps.png` (all services running/healthy).

## Stage 6. Monitoring (criterion 9)

Design: Prometheus scrapes `app:8000/metrics` every 5 s ([prometheus.yml](monitoring/prometheus/prometheus.yml)); Grafana has a provisioned Prometheus data source and the dashboard [arbiter-lite.json](monitoring/grafana/dashboards/arbiter-lite.json). Metrics: `http_requests_total{method,path,status}`, `http_request_duration_seconds{method,path}`, `arbiter_routes_total{mode,backend}`, `arbiter_router_fallbacks_total{reason}`, `arbiter_app_info`. Dashboard panels: Request rate, Latency p50 / p95, HTTP errors, Availability (Prometheus scrape), Routes by mode, Laya fallbacks in the last 5m. The `path` label uses the route template, so cardinality stays low.

> ⏳ TODO (owner: Hrusha): with the stack running, capture:
> - `docs/screenshots/prometheus-targets.png` — <http://127.0.0.1:9090/targets>, job `arbiter-lite` is UP;
> - `docs/screenshots/grafana-dashboard.png` — **Dashboards → Arbiter Lite** (login `admin` / `admin`) with data on all panels.

## Stage 7. Load test and correlation (criterion 10)

Scenario [loadtest/k6-route.js](loadtest/k6-route.js): ramp 0→20 VUs in 30 s, hold 20 VUs for 60 s, ramp down in 30 s (2 min). Iteration mix: 60% `POST /route`, 20% `GET /health`, 20% chat message (the chat is created once per VU). Thresholds: `http_req_failed` rate < 1%, `http_req_duration` p(95) < 500 ms, `checks` rate > 99%.

> ⏳ TODO (owner: Hrusha): run the test and keep the artifacts (commands from the repository root, stack running, `k6` installed):
> ```sh
> mkdir -p loadtest/report
> BASE_URL=http://127.0.0.1:8080 k6 run loadtest/k6-route.js | tee loadtest/report/k6-output.txt
> cp loadtest/results/summary.json loadtest/report/summary-$(date +%F).json
> ```
> Immediately after the run save a Grafana screenshot of the same time window as `docs/screenshots/grafana-during-k6.png`, then fill in the table below.

Results (fill in after the run):

| VUs (max) | Duration | Requests | RPS (avg) | p50 | p95 | p99 | Error rate | Thresholds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO | TODO pass / fail |

Correlation with Grafana (⏳ TODO): compare k6 RPS and p95 against the *Request rate* and *Latency p50 / p95* panels for the same window, and explain differences (k6 measures client-side HTTP time, Grafana measures server-side handling; the availability panel is scrape success, not DB health).

## Error scenarios for the demo

- 404: `curl -i 127.0.0.1:8080/chats/9999` → appears in *HTTP errors* (4xx).
- Database outage: `docker compose stop db`, then `curl -i 127.0.0.1:8080/health` returns `503`; `docker compose start db` restores it.

> ⏳ TODO (owner: Hrusha): save a screenshot of the *HTTP errors* panel after these steps as `docs/screenshots/grafana-errors.png`.

## Known issues / limitations

- No real LLM: the assistant reply is a deterministic stub; this is a teaching service.
- Laya is optional. With `ROUTER_BACKEND=laya` and an unreachable Laya the service falls back to rules (`rules-fallback`); the default `rules` backend needs nothing external.
- Default demo credentials (`arbiter` / `admin`) in `docker-compose.yml` are for a loopback-only run; the API has no authentication.
- No `.env.example` in the repository: the agent environment blocked creating it. It can be added manually (variables are listed in the [README configuration table](README.md#configuration)); `.gitignore` already allows `.env.example`.
- The CI `docker` job runs only on push to `main` and on `v*` tags, not on pull requests.
- PostgreSQL must be reachable at startup (tables are created on boot); no migrations or multi-worker metrics aggregation.
- Package visibility and tag list in GHCR could not be verified from the CLI (missing `read:packages` scope).

## Remaining work

- [ ] Take CI screenshots (red run, green run, Actions history) → `docs/screenshots/`.
- [ ] Confirm tag `v0.1.0` on GitHub and make the GHCR package Public; `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0`.
- [ ] Fix pacman mirrors, `sudo pacman -Syu`, install `docker docker-compose docker-buildx`, enable the service, add the user to the `docker` group, re-login.
- [ ] Install k6 (`yay -S k6`).
- [ ] `docker compose up -d --build` + `./scripts/smoke.sh`; screenshot `docker compose ps`.
- [ ] Prometheus targets and Grafana dashboard screenshots.
- [ ] Run k6, save `loadtest/report/k6-output.txt` and `loadtest/report/summary-<date>.json`, fill in the results table, Grafana screenshot of the same window.
- [ ] Settings → Secrets screenshot.
- [ ] Replace every `⏳ TODO` block in this file with real results and push to `main`.
- [ ] Optional: add `.env.example` by hand.
