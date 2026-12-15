# Arbiter Lite — defense report

- Repository: <https://github.com/Hrusha782/arbiter-lite> (public, default branch `main`)
- Author: Hrusha782
- Report state: 2026-12-15. The measurements below are from the saved smoke and load-test artifacts, container access logs, and checks against GitHub and GHCR. See [Screenshot evidence status](#screenshot-evidence-status) for evidence that could not be published.

## Summary of admission criteria

| # | Criterion | Evidence |
| --- | --- | --- |
| 1 | Public source repository | [Repository](https://github.com/Hrusha782/arbiter-lite), verified `PUBLIC` |
| 2 | No secrets in tree or history | [.gitignore](.gitignore), [.dockerignore](.dockerignore), built-in `GITHUB_TOKEN` in [CI](.github/workflows/ci.yml); targeted history scan and Actions secrets check |
| 3 | Reproducible startup instructions | [Quick start](README.md#quick-start-docker-compose); tested on the project Docker host, not a second clean host |
| 4 | At least two HTTP endpoints, including `/health` | [Endpoints](README.md#endpoints), [smoke output](docs/screenshots/smoke-output.txt), 17 tests |
| 5 | CI on push/PR to `main` with run history | [Actions](https://github.com/Hrusha782/arbiter-lite/actions), [PR #1](https://github.com/Hrusha782/arbiter-lite/pull/1) |
| 6 | Static analyzer in CI | [Ruff failure and annotations](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) |
| 7 | Single-command Docker Compose startup | [Compose definition](docker-compose.yml), [smoke output](docs/screenshots/smoke-output.txt) from the started stack |
| 8 | Versioned image in a registry | [Public GHCR package](https://github.com/Hrusha782/arbiter-lite/pkgs/container/arbiter-lite), tag `0.1.0` verified anonymously |
| 9 | Prometheus + Grafana | [Provisioned monitoring](monitoring/); screenshot verification is outstanding |
| 10 | Documented load test and correlation | [k6 summary](loadtest/report/summary-2026-12-15.json), access-log comparison in [Stage 7](#stage-7-load-test-and-correlation-criterion-10); historical dashboard values unconfirmed |

## Stage 1. Repository and secrets hygiene (criteria 1, 2)

- Public repository: <https://github.com/Hrusha782/arbiter-lite>.
- Git history: initial release `a17cf06` (tag `v0.1.0`), deliberate lint failure `d49f831` on `demo/failing-ci`, revert `6c2fe6c`, and merge of PR #1 `935418a`.
- `.gitignore` and `.dockerignore` exclude local environment files, databases and raw k6 results. Compose defaults are for a loopback-only demo, not production credentials.
- `gh secret list --app actions` returned no repository-level Actions secrets. CI uses the automatically issued `GITHUB_TOKEN` for GHCR, not a custom secret.
- A targeted Git history scan for GitHub token prefixes, AWS access-key IDs, and private-key headers found no matching commits. This is a pattern check, not proof that arbitrary secrets cannot exist.

## Stage 2. Application and endpoints (criterion 4)

FastAPI and SQLAlchemy 2.0 serve `/health`, `/route`, chat and message endpoints, and `/metrics`. See [the full endpoint table](README.md#endpoints). `/clear` marks messages as superseded; `/reply <id> <text>` quotes a message from the same chat. The default `RulesRouter` requires no network; the optional `LayaRouter` falls back to rules on network/HTTP errors, abstentions and malformed responses.

- `pytest -q`: 17 passed, including health, chat history and routing/fallback checks.
- [Saved output](docs/screenshots/smoke-output.txt): `Smoke OK: health, route, chat, clear, reply, metrics`. The saved container logs also record HTTP `200` from `GET /health`.

## Stage 3. CI and static analysis (criteria 5, 6)

[CI workflow](.github/workflows/ci.yml): pushes to `main`, `v*` tags, and pull requests to `main`. `lint-test` runs Ruff with GitHub annotations, checks formatting, and publishes the pytest JUnit report. Ruff rule sets: `E, F, I, B, UP` ([pyproject.toml](pyproject.toml)). The `docker` job runs only on push after `lint-test`.

| Step in [PR #1: Demo: failing CI](https://github.com/Hrusha782/arbiter-lite/pull/1) | Result | Run |
| --- | --- | --- |
| Deliberately broken commit `d49f831` | Ruff lint failed with `F401` (unused `os` import) and `I001` (unsorted imports) in `tests/test_health.py` | [49325433569](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325433569) |
| Revert `6c2fe6c` | PR check passed | [49325955267](https://github.com/Hrusha782/arbiter-lite/actions/runs/49325955267) |
| Merge to `main` | `lint-test` and `docker` passed | [49326057672](https://github.com/Hrusha782/arbiter-lite/actions/runs/49326057672) |

See the [full Actions history](https://github.com/Hrusha782/arbiter-lite/actions) and [release-tag run](https://github.com/Hrusha782/arbiter-lite/actions/runs/49323898841).

## Stage 4. Container image and versioning (criterion 8)

- [Dockerfile](Dockerfile): `python:3.12-slim`, non-root user `10001`, `/health` healthcheck, OCI source label.
- CI publishes `0.1.0` from `v0.1.0`, `sha-<short-commit>`, and `latest` on the default branch.
- `docker pull ghcr.io/hrusha782/arbiter-lite:0.1.0` succeeded on the Docker host. An anonymous GHCR manifest request returned HTTP `200`, with the same digest as the local pulled image: `sha256:c329c5bc4b6f7ed912de7fb527383e5eae3951adf22417ed6e37fb8d0c152185`.

## Stage 5. Startup with Docker Compose (criterion 7)

[docker-compose.yml](docker-compose.yml) starts `db` (PostgreSQL 16), `app` (waits for healthy `db`), `prometheus` (v3.5.0), and `grafana` (12.1.1). On the project host, `docker compose up -d --build` brought up the four services and the [smoke test passed](docs/screenshots/smoke-output.txt). Published ports are bound to loopback: app 8080, Prometheus 9090, Grafana 3000. The services had already stopped when this report was reviewed; restart as described in the [quick start](README.md#quick-start-docker-compose) for the live demo.

## Stage 6. Monitoring (criterion 9)

[Prometheus](monitoring/prometheus/prometheus.yml) scrapes `http://app:8000/metrics` every 5 s under job `arbiter-lite`. The [provisioned Grafana dashboard](monitoring/grafana/dashboards/arbiter-lite.json) uses Prometheus for six panels: Request rate, Latency p50 / p95, HTTP errors, Availability (Prometheus scrape), Routes by mode, and Laya fallbacks in the last 5m. Requests are labeled by method, route template, and status; the template avoids per-chat metric labels. `up` measures scrape success, not database health. Live URLs: [Prometheus targets](http://127.0.0.1:9090/targets) and [Arbiter Lite dashboard](http://127.0.0.1:3000/d/arbiter-lite/arbiter-lite).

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

**Grafana/Prometheus comparison.** Grafana's Request rate panel uses 1-minute rolling rates per path, excluding `/metrics`, rather than one average for the whole run. Its p95 is estimated from server-side histogram buckets, whereas k6 reported a client-side HTTP p95 of **12.766 ms**. Prometheus was stopped at review time, so `query` and `query_range` could not return historical values. The access-log comparison confirms request volume, not exact Grafana rates or server-side p95.

## Error scenarios for the demo

Container access logs on 2026-12-15 show the following responses outside the k6 window (times MSK):

| Time | Endpoint | Observed result |
| --- | --- | --- |
| 05:20:54–05:20:58 | `GET /chats/9999` | `404` five times |
| 05:21:02 | `GET /health` | `503` during the DB outage |
| 05:21:06 | `GET /chats/9999` | `500` during the DB outage |
| 05:21:12 | `GET /health` | First recorded `200` after the outage |

The HTTP errors panel groups these as `4xx` and `5xx`; the scrape-availability panel is not a DB health check. This outage was not repeated for the report review.

## Known issues / limitations

- No real LLM: the assistant response is a deterministic stub; this is a teaching service.
- Laya is optional; the `rules` backend needs nothing external.
- The API has no authentication; the default configuration is for a loopback-only run. See the [README configuration table](README.md#configuration) for overrides.
- The CI `docker` job runs on `main` and `v*` pushes, not on PRs.
- PostgreSQL must be reachable at app startup (tables are created on boot); no migrations or multi-worker metrics aggregation.

## Screenshot evidence status

⏳ Pending visual verification: 14 source JPEGs were found alongside the assignment document. The remote file reader returned binary text for the JPEGs and for PNG previews instead of displaying them. None could be identified and checked for sensitive information, so none were published. Duplicates or unrelated images cannot be classified until visual review is possible. The text evidence above does not replace the required monitoring screenshots.

| Missing canonical screenshot | What must be visible |
| --- | --- |
| `compose-ps.png` | Four running Compose services; app and DB healthy |
| `health.png` | HTTP `200` with `status` and `db` both `ok` |
| `prometheus-targets.png` | `arbiter-lite`, `http://app:8000/metrics`, `UP` |
| `grafana-dashboard.png` | All six Arbiter Lite panels, with data |
| `ci-red-run.png` | Run `49325433569`, Ruff `F401` and `I001` in `tests/test_health.py` |
| `ci-green-run.png` | Run `49326057672`, `lint-test` and `docker` successful |
| `actions-history.png` | Red `Demo: failing CI` and subsequent green runs |
| `github-secrets.png` | Actions secrets list or empty state, without secret values |
| `ghcr-package.png` | Public `arbiter-lite` package, tag `0.1.0` |
| `docker-pull.png` | Pull of `0.1.0` with digest and status, and image listing |
| `grafana-during-k6.png` | Request rate and Latency p50 / p95 over the k6 window |
| `grafana-errors.png` | HTTP errors panel showing the `4xx` and `5xx` spikes |
