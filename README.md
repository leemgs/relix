# ReLiX Reproduction Package

This repository provides an **open, end-to-end reproduction** of the ReLiX framework described in the paper.
It includes source code, Infrastructure-as-Code (IaC) scripts, automated **fault injection**, and **analysis notebooks**.

> Goals: quick start (≤1 hour on a workstation), transparency, and extensibility.

## TL;DR

```bash
# 1) Create and activate a Python env (Python 3.10+ recommended)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2) Run a local demo pipeline with synthetic metrics
make demo

# 3) (Optional) Spin up a local K8s (kind) cluster and deploy agents
make cluster
make deploy

# 4) Inject faults (OOM, DB latency, network partition)
make faults

# 5) Run prediction + analysis and open the dashboard
make eval
```

## Repo Layout

```
relix/
├ data/            # Anonymized sample traces & synthetic generators
├ scripts/         # Fault injection, automation, helpers
├ notebooks/       # Statistical analysis & plotting
├ src/             # ReLiX modules
│  ├ collector/    # Lightweight metrics/data collectors
│  ├ health/       # Multi-level health checks
│  ├ predictor/    # LSTM predictor (PyTorch)
│  ├ presenter/    # Minimal Flask dashboard (dependency graph view)
│  └ orchestration/# Hooks to K8s (operator-style actions)
├ docker/          # IaC: kind cluster, K8s manifests
├ docs/            # Guides & design notes
├ tests/           # Sanity tests
├ Makefile
├ requirements.txt
└ LICENSE.md
```

## What This Reproduces

- **Observe–diagnose–predict–report–heal** loop with a lightweight LSTM predictor.
- **Dependency-aware** visualization to reduce MTTR (toy UI for demonstration).
- **Fault injection**: OOM crash, DB bottleneck, network partition, service mesh proxy crash (simulated).

The implementation focuses on **clarity and reproducibility**. It is modular so you can replace components (e.g., try a TCN/Transformer).

## Quick Notes

- Default demo uses **synthetic metrics** plus local `/proc` readers, so it runs on a laptop.
- K8s flow uses **kind** to avoid cloud requirements.
- Fault-injection scripts are **guarded**; they ask for confirmation or run in containerized sandboxes by default.

## Citation
If you use this package in academic work, please cite the ReLiX paper.
