"""Sensitivity and error analysis.

Three analyses that answer the questions a reviewer asks about the two
components separately:

1. **Localiser sensitivity** - how the candidate set and hit@1 degrade as the
   observation model gets worse (missed unhealthy signals, spurious alarms).
2. **Predictor error analysis** - lead-time distribution, false-alert
   composition, and the score margin between the pre-incident ramp and the
   healthy baseline.
3. **Reproducibility check** - regenerate the training series and confirm it is
   byte-identical to the one used for training.

    python scripts/experiments/run_sensitivity.py
"""

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[2]
for sub in ("src/collector", "src/predictor", "src/health", "scripts/experiments"):
    sys.path.insert(0, str(ROOT / sub))

import synthetic_stream  # noqa: E402
from baselines import alert_episodes  # noqa: E402
from data import horizon_labels, load_frame  # noqa: E402
from localize import localise  # noqa: E402
from model import LSTMPredictor  # noqa: E402
from run_detection import model_scores  # noqa: E402
from run_localization import layered_dag, observe  # noqa: E402


def localizer_sweep(sizes, trials, graph_seeds):
    rows = []
    for p_miss in (0.0, 0.1, 0.2, 0.3):
        for p_false in (0.0, 0.02, 0.05, 0.10):
            hits1, hitset, cands = [], [], []
            for seed in graph_seeds:
                g = layered_dag(sizes, 0.35, seed)
                if not nx.is_directed_acyclic_graph(g):
                    continue
                rng = random.Random(geom := 7919 * seed + int(p_miss * 100) + int(p_false * 1000))
                for _ in range(trials):
                    origin = rng.choice(list(g.nodes))
                    unhealthy = observe(g, origin, p_miss, p_false, rng)
                    if not unhealthy:
                        continue
                    ranked = localise(g, unhealthy, method="rootmost")
                    cands.append(len(ranked))
                    hitset.append(int(origin in ranked))
                    hits1.append(int(bool(ranked) and ranked[0] == origin))
            n = max(1, len(hits1))
            rows.append({"p_miss": p_miss, "p_false": p_false,
                         "hit@1": sum(hits1) / n, "hit@set": sum(hitset) / n,
                         "candidate_size": float(np.mean(cands)) if cands else float("nan"),
                         "trials": n})
    return rows


def error_analysis(results_dir, trace_dir, seeds, modalities):
    rows, leads, false_info, ramp_scores = [], [], [], []
    for i in range(modalities):
        bundle = json.loads((results_dir / "models" / f"lstm_m{i}.json").read_text())
        model = LSTMPredictor()
        model.load_state_dict(torch.load(results_dir / "models" / f"lstm_m{i}.pt",
                                         map_location="cpu"))
        model.eval()
        win, horizon, th = bundle["win"], bundle["horizon"], bundle["threshold"]
        stats = bundle["normaliser"]
        for seed in seeds:
            df = load_frame(str(trace_dir / f"test_s{seed}.csv"))
            sc = model_scores(model, df, win, stats)
            labels_now = df["label"].to_numpy()[win - 1:]
            faults = df["fault"].fillna("").to_numpy()[win - 1:]
            alert = (sc >= th).astype(int)
            # lead time per detected incident
            for s, e in alert_episodes(labels_now):
                lo = max(0, s - horizon)
                hits = np.flatnonzero(alert[lo:e])
                if len(hits):
                    leads.append(s - (lo + hits[0]))   # positive = early warning
            # false alert episodes
            for s, e in alert_episodes(alert):
                if not (labels_now[s:e] == 1).any():
                    false_info.append({"duration": e - s,
                                       "max_score": float(sc[s:e].max()),
                                       "score_over_threshold": float(sc[s:e].max() / th)})
            # score margin: ramp phase vs quiet phase
            for s, e in alert_episodes(labels_now):
                ramp = slice(max(0, s - horizon), s)
                if ramp.stop - ramp.start > 5:
                    ramp_scores.append(float(sc[ramp].mean()))
            rows.append({"model": i, "series": seed})
    quiet = []
    lead_arr = np.asarray(leads)
    return {
        "lead_steps": {"min": float(lead_arr.min()), "p10": float(np.percentile(lead_arr, 10)),
                       "median": float(np.median(lead_arr)), "mean": float(lead_arr.mean()),
                       "p90": float(np.percentile(lead_arr, 90)), "max": float(lead_arr.max()),
                       "n": int(lead_arr.size), "late_fraction": float((lead_arr < 0).mean())},
        "lead_note": "positive = raised before the incident window opened",
        "false_episodes": {"n": len(false_info),
                           "mean_duration": float(np.mean([f["duration"] for f in false_info])),
                           "mean_max_score": round(float(np.mean([f["max_score"] for f in false_info])), 3),
                           "mean_score_over_threshold": round(
                               float(np.mean([f["score_over_threshold"] for f in false_info])), 3)},
        "ramp_mean_score": float(np.mean(ramp_scores)) if ramp_scores else float("nan"),
        "runs": rows,
    }


def score_profile(results_dir, trace_dir, seeds):
    """Mean score by phase: quiet, ramp, incident, recovery -- per fault type."""
    bundle = json.loads((results_dir / "models" / "lstm_m0.json").read_text())
    model = LSTMPredictor()
    model.load_state_dict(torch.load(results_dir / "models" / "lstm_m0.pt", map_location="cpu"))
    model.eval()
    win, horizon = bundle["win"], bundle["horizon"]
    stats = bundle["normaliser"]
    prof = {}
    for seed in seeds:
        df = load_frame(str(trace_dir / f"test_s{seed}.csv"))
        sc = model_scores(model, df, win, stats)
        # score index i corresponds to step i + win - 1
        for s, e in alert_episodes(df["label"].to_numpy()):
            ftype = df["fault"].fillna("")[s] or "unknown"
            def mean_between(a, b):
                idx = [i - (win - 1) for i in range(max(a, win - 1), min(b, len(df)))
                       if 0 <= i - (win - 1) < len(sc)]
                return float(sc[idx].mean()) if idx else float("nan")
            d = prof.setdefault(ftype, {"ramp": [], "incident": [], "quiet": []})
            d["ramp"].append(mean_between(s - horizon, s))
            d["incident"].append(mean_between(s, e))
            d["quiet"].append(mean_between(max(win - 1, s - horizon - 120), s - horizon))
    return {k: {ph: float(np.nanmean(v)) for ph, v in d.items()} for k, d in prof.items()}


def reproduce_check(trace_dir, steps, seed):
    """Regenerate the training series and compare it sample by sample.

    The timestamp column is excluded: series written before the generator
    gained the ``t0`` option carry wall-clock stamps.  Every numeric field, the
    label and the fault type must match exactly.
    """
    path = trace_dir / f"train_s{seed}.csv"
    if not path.exists():
        return {"checked": False}
    tmp = trace_dir / f"regen_s{seed}.csv"
    synthetic_stream.write_csv(str(tmp), steps, seed=seed, interval=0.0)
    a = pd.read_csv(path).drop(columns=["timestamp"])
    b = pd.read_csv(tmp).drop(columns=["timestamp"])
    same = a.equals(b)
    digest = hashlib.sha256(a.to_csv(index=False).encode()).hexdigest()
    tmp.unlink()
    return {"checked": True, "identical": bool(same), "content_sha256": digest[:16],
            "rows": int(len(a)), "seed": seed}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results")
    ap.add_argument("--sizes", type=int, default=30)
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--graph-seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--test-seeds", type=int, nargs="+", default=[201, 202, 203, 204, 205])
    ap.add_argument("--modalities", type=int, default=3)
    ap.add_argument("--outdir", default="results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    trace_dir = ROOT / "data" / "traces" / "exp"

    sweep = localizer_sweep(args.sizes, args.trials, args.graph_seeds)
    pd.DataFrame(sweep).to_csv(outdir / "localization_sensitivity.csv", index=False)
    print(pd.DataFrame(sweep).round(3).to_string(index=False))

    err = error_analysis(outdir, trace_dir, args.test_seeds, args.modalities)
    err["score_profile_by_fault"] = score_profile(outdir, trace_dir, args.test_seeds)
    err["reproduction"] = reproduce_check(trace_dir, 12000, 101)
    (outdir / "error_analysis.json").write_text(json.dumps(err, indent=2))
    print(json.dumps({k: v for k, v in err.items() if k != "runs"}, indent=2))


if __name__ == "__main__":
    main()
