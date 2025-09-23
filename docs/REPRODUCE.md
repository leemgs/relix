# Reproducing Paper Results

This document explains how to reproduce the core results, including **fault injections**, **prediction quality**, and **usability-facing dashboards**.

1. Run `make demo` to generate synthetic metrics, train, and infer.
2. Use `make cluster && make deploy` to launch a local kind cluster and deploy lightweight agents.
3. Use `make faults` to inject OOM, DB latency, and network partition in a sandboxed way.
4. Run `make eval` to execute statistical analysis and generate figures (saved to `docs/figs/`).

All steps are deterministic with fixed seeds where applicable.
