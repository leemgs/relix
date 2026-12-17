"""Shared data plumbing for the ReLiX LSTM early-warning predictor.

Two decisions matter for reproducibility and for the honesty of the reported
numbers:

* **Normalisation** statistics are fitted on the training split only and saved
  with the model, so inference on a held-out series cannot leak information.
* **Horizon labelling**: ``y[t] = 1`` iff an incident is labelled inside
  ``(t, t + horizon]``.  With ``horizon = 0`` this degenerates to the
  concurrent detection task of the original scaffold.
"""

from typing import Dict, Tuple

import numpy as np
import pandas as pd

FEATURES = ("cpu", "mem", "io", "latency")


def load_frame(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in (*FEATURES, "label") if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: missing columns {missing}")
    return df


def horizon_labels(labels: np.ndarray, horizon: int) -> np.ndarray:
    """1 if any incident starts within the next ``horizon`` steps."""
    if horizon <= 0:
        return labels.astype("float32")
    out = np.zeros_like(labels, dtype="float32")
    for shift in range(1, horizon + 1):
        out[:-shift] = np.maximum(out[:-shift], labels[shift:])
    return out


def fit_normaliser(df: pd.DataFrame) -> Dict[str, list]:
    x = df[list(FEATURES)].to_numpy(dtype="float64")
    std = x.std(axis=0)
    std[std == 0] = 1.0
    return {"mean": x.mean(axis=0).tolist(), "std": std.tolist()}


def apply_normaliser(x: np.ndarray, stats: Dict[str, list]) -> np.ndarray:
    mean = np.asarray(stats["mean"], dtype="float32")
    std = np.asarray(stats["std"], dtype="float32")
    return ((x.astype("float32") - mean) / std).astype("float32")


def make_windows(df: pd.DataFrame, win: int, horizon: int,
                 stats: Dict[str, list]) -> Tuple[np.ndarray, np.ndarray]:
    """Return (windows, targets) with a full-length sliding window.

    Window ``i`` covers steps ``[i, i+win)`` and its target refers to step
    ``i+win-1`` (plus the horizon), so no future sample leaks into the input.
    """
    x = apply_normaliser(df[list(FEATURES)].to_numpy(), stats)
    y = horizon_labels(df["label"].to_numpy(), horizon)
    if len(df) <= win:
        return np.empty((0, win, len(FEATURES)), dtype="float32"), np.empty((0,), dtype="float32")
    idx = np.arange(len(df) - win + 1)
    windows = np.stack([x[i:i + win] for i in idx])
    targets = y[idx + win - 1]
    return windows, targets


def series_for_step(df: pd.DataFrame, win: int, horizon: int) -> pd.DataFrame:
    """Frame aligned to window outputs: ``t`` is the last observed step."""
    y = horizon_labels(df["label"].to_numpy(), horizon)
    idx = np.arange(win - 1, len(df))
    out = pd.DataFrame({
        "t": idx,
        "label": y[idx],
        "incident_now": df["label"].to_numpy()[idx],
    })
    if "fault" in df.columns:
        out["fault"] = df["fault"].fillna("").to_numpy()[idx]
    return out
