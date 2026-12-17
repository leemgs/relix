"""Unit tests for the predictor data path and model contract."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "predictor"))

from baselines import alert_episodes, ewma_zscore, static_threshold  # noqa: E402
from data import (apply_normaliser, fit_normaliser, horizon_labels,  # noqa: E402
                  make_windows, series_for_step)
from model import LSTMPredictor, count_parameters  # noqa: E402


def frame(n=64, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        "cpu": rng.uniform(0.1, 0.9, n),
        "mem": rng.uniform(0.1, 0.9, n),
        "io": rng.uniform(0.0, 0.3, n),
        "latency": rng.uniform(5, 50, n),
        "label": [1 if i in range(20, 30) else 0 for i in range(n)],
        "fault": ["latency_spike" if 20 <= i < 30 else "" for i in range(n)],
    })


def test_horizon_labels_mark_the_steps_that_see_the_incident_coming():
    labels = np.zeros(20, dtype=int)
    labels[10:12] = 1
    y = horizon_labels(labels, 3)
    assert y[7] == 1 and y[8] == 1 and y[9] == 1
    assert y[6] == 0
    assert y[20 - 1] == 0


def test_zero_horizon_is_concurrent_detection():
    labels = np.zeros(10, dtype=int)
    labels[4] = 1
    assert np.array_equal(horizon_labels(labels, 0), labels)


def test_windows_do_not_look_into_the_future():
    df = frame(40)
    stats = fit_normaliser(df)
    x, y = make_windows(df, win=8, horizon=0, stats=stats)
    assert x.shape == (33, 8, 4)
    # the target of window i is the label of its last step
    assert y[0] == df["label"].iloc[7]
    assert y[-1] == df["label"].iloc[-1]


def test_series_for_step_aligns_with_window_outputs():
    df = frame(40)
    out = series_for_step(df, win=8, horizon=4)
    assert len(out) == 33
    assert out["t"].iloc[0] == 7
    assert out["incident_now"].iloc[0] == df["label"].iloc[7]


def test_normaliser_is_fitted_on_the_training_split_only():
    train, other = frame(64, seed=1), frame(64, seed=2)
    stats = fit_normaliser(train)
    z = apply_normaliser(other[["cpu", "mem", "io", "latency"]].to_numpy(), stats)
    assert abs(float(z.mean())) < 1.0          # roughly centred, not exactly zero
    assert np.allclose(np.asarray(stats["std"]) > 0, True)


def test_model_returns_logits_and_has_a_small_footprint():
    model = LSTMPredictor()
    out = model(torch.zeros(2, 16, 4))
    assert out.shape == (2, 1)
    assert count_parameters(model) < 100_000
    with torch.no_grad():
        proba = model.predict_proba(torch.zeros(2, 16, 4))
    assert torch.all(proba >= 0) and torch.all(proba <= 1)


def test_static_threshold_alert_fires_on_a_latency_excursion():
    df = frame(64)
    df.loc[40:, "latency"] = 400.0
    score, alert = static_threshold(df)
    assert alert[40:].all()
    assert score[40:].max() > 1.0


def test_ewma_flags_a_sustained_shift_but_not_the_baseline():
    """A step change in a quiet indicator must raise the z statistic; the
    baseline before the change must stay below the alert multiplier."""
    df = frame(120)
    df["mem"] = 0.20 + np.random.default_rng(3).uniform(-0.05, 0.05, len(df))
    df.loc[60:, "mem"] = 0.99
    score, alert = ewma_zscore(df, span=30, k=2.0, warmup=20)
    assert alert[:20].sum() == 0
    assert alert[60:].any()
    assert score[60:].max() > score[:20].max()


def test_alert_episodes_groups_consecutive_flags():
    assert alert_episodes(np.array([0, 1, 1, 0, 1, 0])) == [(1, 3), (4, 5)]
    assert alert_episodes(np.array([1, 1])) == [(0, 2)]
    assert alert_episodes(np.array([0, 0])) == []


def test_window_longer_than_the_series_yields_no_samples():
    df = frame(10)
    x, y = make_windows(df, win=32, horizon=0, stats=fit_normaliser(df))
    assert len(x) == 0 and len(y) == 0
