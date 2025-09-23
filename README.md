# ReLiX Reproducible Artifacts

**ReLiX (Reliable Lightweight eXtensible framework)** — reference implementation to reproduce the paper's experiments:
- Multi-layer diagnostics (Connectivity / System / Service)
- Push-based sidecar data collection
- Dependency-aware fault localization
- Real-time notifications (Slack) and lightweight dashboard
- Cloud-native deployment (Kubernetes) and local compose

## Quick Start (Local)

```bash
make setup
make run
# send sample metrics from a "sidecar"
python relix/collector/sender_sidecar.py --service api --interval 1
```

Open the dashboard: http://localhost:9003

## With Docker Compose
```bash
make compose
```

## With Kubernetes
```bash
make k8s-up
# port-forward as needed:
kubectl -n relix port-forward svc/relix-presenter 9003:9003
```

## Experiments

1) **Fault detection latency**
```bash
python scripts/measure_latency.py
```

2) **Database slowdown**
```bash
python scripts/inject_db_slowdown.py
```

3) **OOM kill**
```bash
python scripts/inject_oom_kill.py
```

4) **Prometheus vs ReLiX (optional)**
```bash
python scripts/compare_prometheus.py
```

## Repository Layout
```
relix/
  collector/    # sidecar sender + receiver API
  checker/      # health checker + dependency-aware graph
  presenter/    # REST API + Slack notifier + web dashboard
k8s/            # manifests
scripts/        # fault injections + measurement
docs/           # figures
benchmarks/     # example dataset
```

## Configuration
See `examples/sample_config.yaml` for thresholds and dependencies.
Environment variables:
- `SLACK_WEBHOOK` (optional)
- `RECEIVER_URL` (checker -> receiver)
- `PRESENTER_URL` (checker -> presenter)

## License
Apache-2.0
\n## Automated Report

1) Run trials:
```bash
python scripts/bench_latency.py --trials 20 --outfile benchmarks/latency_trials.csv
```

2) Generate report (Markdown + PNG charts):
```bash
python scripts/generate_report.py --in benchmarks/latency_trials.csv --outdir reports
```

Artifacts:
- `reports/summary.md`
- `reports/latency_hist.png`
- `reports/latency_box.png`\n