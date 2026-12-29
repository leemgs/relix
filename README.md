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
| `docker/k8s/`, `docker/kind_up.sh` | deployment sketch (namespace, sidecar collector) and a local kind cluster helper |
| `notebooks/analysis_entrypoint.py` | precision/recall/F1 and a score plot for the demo predictions (`make eval`) |
| `data/` | trace schema (`data/README.md`) and the train/validation/test series under `data/traces/exp/` |
| `paper/` | manuscript (Springer Nature `sn-jnl` class), reference database, `tools/verify_refs.py` (Crossref check) and `tools/check_layout.py` (PDF margins) |
| `results/` | every number of the paper, as produced by the drivers, plus the trained LSTM checkpoints (`results/models/`) |
| `docs/` | reproduction guide and generated figures |
| `tests/` | 38 unit tests |

## Requirements

- Python 3 (reference run: Python 3.12, CPU-only torch, `OMP_NUM_THREADS=2`)
- `requirements.txt`: numpy, pandas, scipy, statsmodels, scikit-learn, torch ≥ 2.0,
  matplotlib, networkx, flask, uvicorn, pydantic, fastapi, pyyaml, tqdm, pytest, pymupdf
- Optional: `kubernetes` (healing hook, `make cluster` / `make deploy`), Docker
  (`scripts/faults/oom.sh`), `kind` and `kubectl`, a TeX installation with
  `pdflatex`/`bibtex` for `make paper` (the Makefile also adds `~/.TinyTeX/bin/x86_64-linux` to `PATH`)

## Quick start

The Makefile runs everything with `.venv/bin/python`, so create the environment first.

```bash
make setup         # python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
make test          # unit tests
make demo          # synthetic stream -> train -> infer (about a minute)
make eval          # precision/recall/F1 on the demo predictions + one figure
make experiments   # every table and figure of the paper (about 10 minutes)
make paper         # build paper/main.pdf
make help          # list every target
```

Other targets: `experiments-detection`, `experiments-localization`,
`experiments-ablation`, `experiments-sensitivity`, `experiments-overhead` and
`figures` (the parts of `make experiments`); `layout` (PDF margin check);
`references` (re-verifies the bibliography against Crossref, needs network access,
rewrites `paper/reference-data.bib`); `faults` (guarded fault-injection scripts);
`cluster` / `deploy` (optional Kubernetes sketch); `clean`.

After `make demo`, `.venv/bin/python src/presenter/dashboard.py` serves the
latest predictions at http://127.0.0.1:8000. The dashboard locates the demo
CSV relative to the repository and reports unreadable or malformed predictions
as unavailable (HTTP 503) instead of displaying an empty result.

## Tests

`make test` (or `python -m pytest tests -q`) runs 38 unit tests for the generator,
health checks, localiser, predictor, dashboard and imports; the predictor and localiser tests
need torch and networkx.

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
