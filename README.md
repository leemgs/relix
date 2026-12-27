<p align="center">
  <img src="assets/repo-logo.svg" alt="relix logo" width="100%">
</p>

# ReLiX — reproducible artifact

**ReLiX** (Reliable Lightweight eXtensible) is a management framework for
cloud-native services. It couples a push-based sidecar collector, a three-level
health model (connectivity / system / service), a dependency-aware fault
localiser and a windowed LSTM early-warning predictor, and it closes the loop
with an orchestration hook. This repository is the artifact that accompanies
the paper: the implementation, the fault-injection scripts, the experiment
drivers, the raw result files, and the scripts that regenerate every table and
figure.

```
Sidecar collector ─▶ health model (L1/L2/L3) ─▶ localiser (dependency graph)
                         │                            │
                         └─▶ LSTM predictor ──────────┴─▶ presenter / alerts ─▶ healing hook
```

## What is in here

| Path | Content |
|---|---|
| `src/collector/` | `/proc` sampler and the deterministic synthetic telemetry generator (fault plans, ramps, labels) |
| `src/health/` | multi-level health checks and the dependency-aware localiser |
| `src/predictor/` | windowed LSTM, training/inference CLI, EWMA and static-band baselines |
| `src/presenter/` | FastAPI dashboard over the latest predictions |
| `src/orchestration/` | minimal healing hook (pod reschedule) |
| `scripts/experiments/` | detection, localisation, ablation, sensitivity, overhead, figures |
| `scripts/faults/` | guarded fault injection (OOM in a capped container, DB latency, partition, mesh-crash no-op) |
| `docker/k8s/` | deployment sketch (namespace, sidecar collector) |
| `paper/` | manuscript (Springer Nature class), reference database, reference verifier |
| `results/` | every number of the paper, as produced by the drivers |
| `docs/` | reproduction guide and generated figures |
| `tests/` | 35 unit tests |

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make test          # unit tests
make demo          # synthetic stream -> train -> infer (about a minute)
make experiments   # every table and figure of the paper (about 10 minutes)
make paper         # build paper/main.pdf
```

See [`docs/REPRODUCE.md`](docs/REPRODUCE.md) for the protocol, the mapping from
paper artifacts to commands, and the determinism guarantees.

## Headline results (synthetic benchmark, 5 held-out series, 1 s steps)

| Detector | F1 | AUROC | false alert episodes/h | mean lead time |
|---|---|---|---|---|
| Static bands (artifact default) | 0.695 ± 0.036 | 0.808 ± 0.026 | 3.99 ± 3.37 | 21.1 s |
| EWMA z-score | 0.313 ± 0.049 | 0.684 ± 0.030 | 6.35 ± 3.76 | 16.3 s |
| ReLiX LSTM | **0.887 ± 0.011** | **0.975 ± 0.004** | **1.75 ± 1.00** | **26.8 s** |

Dependency-aware localisation at 50 services: hit@1 0.594 with 1.42 candidate
services, versus 0.247 with 26.3 candidates for one-hop predecessors.

These numbers describe a controlled synthetic workload, not production
telemetry; the paper states that limitation explicitly.

## Licence

Apache-2.0 (`LICENSE.md`).
