# Arbiter Lite — defense report

This template distinguishes committed configuration from evidence that still needs to be collected. Do not mark the pending items as verified until the corresponding run or screenshot exists.

| # | Admission criterion | Evidence |
| --- | --- | --- |
| 1 | Public source repository | TODO: public GitHub URL and instructor access check |
| 2 | No secrets in the tree or history | [.gitignore](.gitignore); TODO: scan published history and link Settings → Secrets screenshot (names only) |
| 3 | Reproducible startup instructions | [README.md](README.md#start-with-compose); TODO: verify on a clean environment |
| 4 | At least two responding HTTP endpoints, including `/health` | [API examples](README.md#api-examples), [smoke script](scripts/smoke.sh); TODO: record live output |
| 5 | CI on push and PR to main | [Workflow](.github/workflows/ci.yml); TODO: Actions run and failing/fixed PR links |
| 6 | Visible static analysis in CI | [Ruff settings](pyproject.toml); TODO: link Ruff job output |
| 7 | Single-command startup | [Compose configuration](docker-compose.yml); TODO: show `docker-compose up` and startup/health logs |
| 8 | Versioned image | [Image instructions](README.md#ci-and-image-versions); TODO: GHCR package/tag and pull/run evidence or local `docker images` and save/load evidence |
| 9 | Prometheus and Grafana | [Prometheus](monitoring/prometheus/prometheus.yml), [Grafana dashboard](monitoring/grafana/dashboards/arbiter-lite.json); TODO: screenshot and live demo |
| 10 | Documented load test and metrics correlation | [k6 scenario](loadtest/k6-route.js); TODO: complete the table below and link evidence from the same time window |

## Load report (pending)

Scenario: 30 s ramp to 20 VUs, 60 s hold, 30 s ramp down; nominal iterations: 60% route, 20% health, 20% chat flow. Record the observed throughput rather than treating VUs as a request rate.

| Item | Observed value |
| --- | --- |
| Date/time, time zone, measurement window | TODO |
| Hardware, software versions, image/commit | TODO |
| Request count, average/peak RPS | TODO |
| p50/p95 client latency | TODO |
| HTTP failure rate, check success rate, threshold verdict | TODO |
| Prometheus RPS, server latency, 4xx/5xx, availability | TODO |
| Comparison and explanation of differences | TODO |
| Summary artifact and Grafana screenshot | TODO: save public-safe evidence under `loadtest/results/` and `docs/screenshots/` and link it here |

## Defense sequence

1. Show an intentional test failure on a short-lived PR and the subsequent fix. Link both runs without merging the failing commit.
2. Show the green run on `main`, tag `v0.1.0`, and verify the resulting versioned artifact.
3. Start the stack and demonstrate `/health`, `/route`, and the clear/reply scenario.
4. Run k6, show the matching Grafana interval and explain what each measurement captures.
