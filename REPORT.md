# Arbiter Lite — defense report

- Repository: <https://github.com/Hrusha782/arbiter-lite> (public, default branch `main`)
- Authors (2, GitHub collaborators): [Hrusha782](https://github.com/Hrusha782) (repository owner), [P0Veli](https://github.com/P0Veli) (collaborator)
- Report state: 2026-12-15. The measurements below are from the saved smoke and load-test artifacts, container access logs, and checks against GitHub and GHCR. See [Screenshot evidence](#screenshot-evidence) for the corresponding captures.

## Summary of admission criteria

| # | Criterion | Evidence |
| --- | --- | --- |
| 1 | Public source repository | [Repository](https://github.com/Hrusha782/arbiter-lite), verified `PUBLIC` |
| 2 | No secrets in tree or history | [.gitignore](.gitignore), [.dockerignore](.dockerignore), built-in `GITHUB_TOKEN` in [CI](.github/workflows/ci.yml); targeted history scan and [Actions secrets check](docs/screenshots/github-secrets.png) |
| 3 | Reproducible startup instructions | [Quick start](README.md#quick-start-docker-compose); tested on the project Docker host, not a second clean host |
| 4 | At least two HTTP endpoints, including `/health` | [Endpoints](README.md#endpoints), [HTTP health and smoke screenshot](docs/screenshots/health.png), [smoke output](docs/screenshots/smoke-output.txt), 17 tests |
| 5 | CI on push/PR to `main` with run history | [Actions history screenshot](docs/screenshots/actions-history.png), [PR #1](https://github.com/Hrusha782/arbiter-lite/pull/1), [green PR check](docs/screenshots/ci-green-run.png) |
| 6 | Static analyzer in CI | [Ruff failure and annotations](docs/screenshots/ci-red-run.png) |
| 7 | Single-command Docker Compose startup | [Compose definition](docker-compose.yml), [four running services](docs/screenshots/compose-ps.png), [smoke output](docs/screenshots/smoke-output.txt) |
| 8 | Versioned image in a registry | [Public GHCR package with tag `0.1.0`](docs/screenshots/ghcr-package.png), [successful pull](docs/screenshots/docker-pull.png) |
| 9 | Prometheus + Grafana | [Provisioned monitoring](monitoring/), [target UP](docs/screenshots/prometheus-targets.png), [six Grafana panels](docs/screenshots/grafana-dashboard.png), [error scenario](docs/screenshots/grafana-errors.png) |
| 10 | Documented load test and correlation | [k6 summary](loadtest/report/summary-2026-12-15.json), [Grafana during k6](docs/screenshots/grafana-during-k6.png), comparison in [Stage 7](#stage-7-load-test-and-correlation-criterion-10) |

## Stage 1. Repository and secrets hygiene (criteria 1, 2)

- Public repository: <https://github.com/Hrusha782/arbiter-lite>.
- Git history: initial release `a17cf06` (tag `v0.1.0`), deliberate lint failure `d49f831` on `demo/failing-ci`, revert `6c2fe6c`, and merge of PR #1 `935418a`.
- `.gitignore` and `.dockerignore` exclude local environment files, databases and raw k6 results. Compose defaults are for a loopback-only demo, not production credentials.
- `gh secret list --app actions` returned no repository-level Actions secrets; the [GitHub settings capture](docs/screenshots/github-secrets.png) also shows no environment secrets. CI uses the automatically issued `GITHUB_TOKEN` for GHCR, not a custom secret.
- A targeted Git history scan for GitHub token prefixes, AWS access-key IDs, and private-key headers found no matching commits. This is a pattern check, not proof that arbitrary secrets cannot exist.

## Stage 2. Application and endpoints (criterion 4)

FastAPI and SQLAlchemy 2.0 serve `/health`, `/route`, chat and message endpoints, and `/metrics`. See [the full endpoint table](README.md#endpoints). `/clear` marks messages as superseded; `/reply <id> <text>` quotes a message from the same chat. The default `RulesRouter` requires no network; the optional `LayaRouter` falls back to rules on network/HTTP errors, abstentions and malformed responses.

- `pytest -q`: 17 passed, including health, chat history and routing/fallback checks.
- [Saved output](docs/screenshots/smoke-output.txt): `Smoke OK: health, route, chat, clear, reply, metrics`. The [health capture](docs/screenshots/health.png) shows `GET /health` returning HTTP `200` with `status` and `db` both `ok`.

## Stage 3. CI and static analysis (criteria 5, 6)

[CI workflow](.github/workflows/ci.yml): pushes to `main`, `v*` tags, and pull requests to `main`. `lint-test` runs Ruff with GitHub annotations, checks formatting, and publishes the pytest JUnit report. Ruff rule sets: `E, F, I, B, UP` ([pyproject.toml](pyproject.toml)). The `docker` job runs only on push after `lint-test`.

| Step in [PR #1: Demo: failing CI](https://github.com/Hrusha782/arbiter-lite/pull/1) | Result | Run |
| --- | --- | --- |
| Deliberately broken commit `d49f831` | Ruff lint failed with `F401` (unused `os` import) and `I001` (unsorted imports) in `tests/test_health.py` | [49325433569](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) |
| Revert `6c2fe6c` | PR check passed | [49325955267](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325955267) |
| Merge to `main` | `lint-test` and `docker` passed | [49326057672](https://github.com/Hrusha782/arbiter-lite/actions/runs/49326057672) |

See the [failed PR run](docs/screenshots/ci-red-run.png), [successful PR run after the fix](docs/screenshots/ci-green-run.png), and [captured run history](docs/screenshots/actions-history.png). The [full Actions history](https://github.com/Hrusha782/arbiter-lite/actions) also includes the [release-tag run](https://github.com/Hrusha782/arbiter-lite/actions/runs/49323898841) and the [later successful run on `main`](https://github.com/Hrusha782/arbiter-lite/actions/runs/49456739333).

## Stage 4. Container image and versioning (criterion 8)

- [Dockerfile](Dockerfile): `python:3.12-slim`, non-root user `10001`, `/health` healthcheck, OCI source label.
- CI publishes `0.1.0` from `v0.1.0`, `sha-<short-commit>`, and `latest` on the default branch. The [package capture](docs/screenshots/ghcr-package.png) shows the public package and its version tags.
- `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0` [succeeded on the Docker host](docs/screenshots/docker-pull.png). An anonymous GHCR manifest request returned HTTP `200`, with the same digest as the local pulled image: `sha256:c329c5bc4b6f7ed912de7fb527383e5eae3951adf22417ed6e37fb8d0c152185`.

## Stage 5. Startup with Docker Compose (criterion 7)

[docker-compose.yml](docker-compose.yml) starts `db` (PostgreSQL 16), `app` (waits for healthy `db`), `prometheus` (v3.5.0), and `grafana` (12.1.1). On the project host, `docker compose up -d --build` brought up the [four services](docs/screenshots/compose-ps.png) and the [smoke test passed](docs/screenshots/smoke-output.txt). Published ports are bound to loopback: app 8080, Prometheus 9090, Grafana 3000. Follow the [quick start](README.md#quick-start-docker-compose) for the live demo.

## Stage 6. Monitoring (criterion 9)

[Prometheus](monitoring/prometheus/prometheus.yml) scrapes `http://app:8000/metrics` every 5 s under job `arbiter-lite`. The [provisioned Grafana dashboard](monitoring/grafana/dashboards/arbiter-lite.json) uses Prometheus for six panels: Request rate, Latency p50 / p95, HTTP errors, Availability (Prometheus scrape), Routes by mode, and Laya fallbacks in the last 5m. Requests are labeled by method, route template, and status; the template avoids per-chat metric labels. `up` measures scrape success, not database health. The [Prometheus capture](docs/screenshots/prometheus-targets.png) shows the target UP, and the [Grafana capture](docs/screenshots/grafana-dashboard.png) shows all six panels with smoke-test traffic. Live URLs: [Prometheus targets](http://127.0.0.1:9090/targets) and [Arbiter Lite dashboard](http://127.0.0.1:3000/d/arbiter-lite/arbiter-lite).

## Stage 7. Load test and correlation (criterion 10)

[Scenario](loadtest/k6-route.js): ramp 0→20 VUs for 30 s, hold for 60 s, ramp down for 30 s. The mix is approximately 60% `POST /route`, 20% `GET /health`, and 20% chat messages. Each VU creates a chat once if it reaches the chat branch.

Run on 2026-12-15: [k6 console output](loadtest/report/k6-output.txt) and [JSON summary](loadtest/report/summary-2026-12-15.json).

| Metric | Observed result | Threshold |
| --- | --- | --- |
| Elapsed time | 120.590 s | — |
| Max VUs | 20 | — |
| Completed iterations | 1,817 (0 interrupted) | — |
| HTTP requests | 1,837 (15.233 req/s) | — |
| HTTP duration, avg / median | 4.055 / 2.226 ms | — |
| HTTP duration, p90 / p95 | 11.565 / 12.766 ms | p95 < 500 ms: passed |
| HTTP duration, p99 / max | 14.765 / 43.255 ms | — |
| Failed requests | 0 / 1,837 (0%) | < 1%: passed |
| Passed checks | 1,837 / 1,837 (100%) | > 99%: passed |

**Cross-check against application access logs.** In the approximate k6 window (04:52:50–04:54:50 MSK, inferred from the JSON file's modification time and recorded duration), the app logged 1,847 non-`/metrics` requests, or about **15.32 req/s**. The counts for `/route` (1,078), chat messages (368), and chat creation (20) match k6 checks exactly. The app logged 381 health requests vs. k6's 371, accounting for the difference of 10 non-k6 requests.

**Grafana/Prometheus comparison.** The k6 summary reports **15.23 req/s** overall and a client-side p95 of **12.77 ms**. The [Grafana capture over the same window](docs/screenshots/grafana-during-k6.png) shows `/route` peaking at about **12 req/s**, server-side p95 at about **18–19 ms** under load, no visible `4xx` or `5xx`, and scrape availability of `1`. The numbers measure different things: Grafana uses 1-minute rolling rates per path (excluding `/metrics`) and estimates p95 from server-side histogram buckets, while k6 aggregates client-side measurements for the whole scenario.

## Error scenarios for the demo

Container access logs on 2026-12-15 show the following responses outside the k6 window (times MSK):

| Time | Endpoint | Observed result |
| --- | --- | --- |
| 05:20:54–05:20:58 | `GET /chats/9999` | `404` five times |
| 05:21:02 | `GET /health` | `503` during the DB outage |
| 05:21:06 | `GET /chats/9999` | `500` during the DB outage |
| 05:21:12 | `GET /health` | First recorded `200` after the outage |

The [Grafana error capture](docs/screenshots/grafana-errors.png) shows a `4xx` spike and a p95 latency jump to about 4.5 s during the DB stop. The `503` and `500` are confirmed by the access logs, not by a distinct `5xx` spike in the screenshot. The scrape-availability panel is not a DB health check.

## Known issues / limitations

- No real LLM: the assistant response is a deterministic stub; this is a teaching service.
- Laya is optional; the `rules` backend needs nothing external.
- The API has no authentication; the default configuration is for a loopback-only run. See the [README configuration table](README.md#configuration) for overrides.
- The CI `docker` job runs on `main` and `v*` pushes, not on PRs.
- PostgreSQL must be reachable at app startup (tables are created on boot); no migrations or multi-worker metrics aggregation.

## Screenshot evidence

### Compose status

All four services are running, with the app and DB healthy. The app image appears as a local SHA-256 ID because the stack was started with `--build`.

![Four running Compose services](docs/screenshots/compose-ps.png)

### HTTP health and smoke test

`GET /health` returns HTTP `200` with `status: ok`, `db: ok`, and version `0.1.0`; the smoke test also passed.

![Smoke test output and HTTP health response](docs/screenshots/health.png)

### Prometheus target

The `arbiter-lite` job is `1/1 up` and `http://app:8000/metrics` is `UP`.

![Prometheus target UP](docs/screenshots/prometheus-targets.png)

### Grafana dashboard

All six panels are visible with smoke-test traffic, a 15-minute window, and a 5-second refresh interval.

![Arbiter Lite dashboard with six panels](docs/screenshots/grafana-dashboard.png)

### Deliberate CI failure

[PR #1 run `49325433569`](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) failed with Ruff `F401` and `I001` in `tests/test_health.py`.

![Failed CI run with Ruff annotations](docs/screenshots/ci-red-run.png)

### Successful CI after the fix

[PR #1 run `49325955267`](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325955267) passed `lint-test` after the fix; `docker` is skipped on PRs by design. The `main` runs [49326057672](https://github.com/Hrusha782/arbiter-lite/actions/runs/49326057672) and [49456739333](https://github.com/Hrusha782/arbiter-lite/actions/runs/49456739333) passed.

![Successful PR lint and test run with Docker job skipped](docs/screenshots/ci-green-run.png)

### Actions history

Seven runs are visible, including the red `Demo: failing CI` run #3 and subsequent green runs.

![GitHub Actions run history](docs/screenshots/actions-history.png)

### GitHub Actions secrets settings

The captured settings show no environment or repository secrets.

![Empty environment and repository secrets lists](docs/screenshots/github-secrets.png)

### Public GHCR package

The `arbiter-lite` package is marked Public; visible tags include `latest`, `0.1.0`, and commit-SHA tags.

![Public GHCR package with tag 0.1.0](docs/screenshots/ghcr-package.png)

### Docker pull

The terminal shows the full pull of `0.1.0`, the registry digest, and the resulting local image listing.

![Successful Docker pull with digest and image listing](docs/screenshots/docker-pull.png)

### Grafana during k6

During the load window, `/route` peaks at about 12 req/s and server-side p95 reaches about 18–19 ms; both error series are flat and scrape availability is `1`.

![Grafana request rate and latency during the k6 run](docs/screenshots/grafana-during-k6.png)

### Grafana during the database outage

The `4xx` rate spikes to about 0.03 req/s and p95 jumps to about 4.5 s. The app logs confirm `503` and `500`, but the panel does not show a distinct `5xx` spike.

![Grafana 4xx spike and latency jump during outage testing](docs/screenshots/grafana-errors.png)

## Независимое тестирование в Windows

Участник команды: P0Veli.

Выполнено независимое развёртывание проекта в Windows с WSL 2, функциональное тестирование REST API, проверка Prometheus и Grafana, а также нагрузочное тестирование с использованием k6.

Результаты нагрузочного тестирования:

- 1835 HTTP-запросов;
- 20 виртуальных пользователей;
- 0% HTTP-ошибок;
- 100% успешных проверок;
- p95 — 14,71 мс.

Подробный отчёт: [REPORT_WINDOWS.md](REPORT_WINDOWS.md).

Доказательства выполнения работы: [скриншоты и результаты тестирования](docs/windows-testing/).
