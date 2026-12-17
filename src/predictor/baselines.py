"""Reference detectors used as baselines for the ReLiX predictor.

Two baselines cover the two families that a practitioner would deploy without
a learned model:

* ``static_threshold`` - the multi-level band check of ``src/health/checks.py``
  evaluated per step (this is what the original scaffold did).
* ``ewma_zscore`` - an exponentially weighted moving average of each indicator
  with a z-score excursion rule; the standard statistical detector in
  monitoring stacks and the one most often used as a comparison in the
  literature.

Both return a continuous *score* and a binary *alert* so that AUROC and
threshold-based metrics can be computed identically across detectors.
"""

from typing import Dict

import numpy as np
import pandas as pd

FEATURES = ("cpu", "mem", "io", "latency")


def static_threshold(df: pd.DataFrame, thresholds: Dict[str, float] = None,
                     scale: float = 1.0):
    """Band check: alert when any indicator crosses its threshold x ``scale``."""
    th = {"cpu": 0.80, "mem": 0.80, "latency": 100.0}
    if thresholds:
        th.update(thresholds)
    ratios = np.vstack([
        df["cpu"].to_numpy() / (th["cpu"] * scale),
        df["mem"].to_numpy() / (th["mem"] * scale),
        df["latency"].to_numpy() / (th["latency"] * scale),
    ])
    score = ratios.max(axis=0)
    return score, (score >= 1.0).astype(int)


def ewma_zscore(df: pd.DataFrame, span: int = 30, k: float = 3.0, warmup: int = 30):
    """EWMA z-score detector; ``k`` is the alert multiplier on the z statistic."""
    out = np.zeros(len(df), dtype="float64")
    for col in ("cpu", "mem", "latency"):
        x = df[col].to_numpy(dtype="float64")
        mean = np.full(len(x), np.nan)
        var = np.full(len(x), np.nan)
        alpha = 2.0 / (span + 1.0)
        m = x[0]
        v = 0.0
        for i, xi in enumerate(x):
            m = alpha * xi + (1 - alpha) * m
            v = alpha * (xi - m) ** 2 + (1 - alpha) * v
            mean[i], var[i] = m, v
        z = np.zeros(len(x))
        valid = np.arange(len(x)) >= warmup
        z[valid] = np.abs(x[valid] - mean[valid]) / np.sqrt(np.maximum(var[valid], 1e-6))
        out = np.maximum(out, z)
    return out, (out >= k).astype(int)


def alert_episodes(flags: np.ndarray) -> list:
    """Return ``[(start, end_exclusive), ...]`` for runs of 1s in ``flags``."""
    episodes, start = [], None
    for i, f in enumerate(np.asarray(flags).astype(int)):
        if f and start is None:
            start = i
        elif not f and start is not None:
            episodes.append((start, i))
            start = None
    if start is not None:
        episodes.append((start, len(flags)))
    return episodes
