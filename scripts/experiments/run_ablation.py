"""Ablation and sensitivity study for the ReLiX predictor.

Every configuration below is trained and scored with the same protocol as the
main experiment (train seed 101, validation seed 102, held-out test seeds
201-202) so the numbers are comparable with Table~3 of the paper.

Configurations
--------------
horizon    early-warning horizon H in {0, 10, 30, 60} steps
window     input window length in {16, 32, 64} steps
norm       indicator standardisation on/off
logreg     logistic regression on the flattened window (learned reference)
threshold  alert-threshold sweep for the default model

    python scripts/experiments/run_ablation.py --parts horizon window norm logreg threshold
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "collector"))
sys.path.insert(0, str(ROOT / "src" / "predictor"))
sys.path.insert(0, str(ROOT / "scripts" / "experiments"))

from data import apply_normaliser, fit_normaliser, horizon_labels, load_frame, make_windows  # noqa: E402
from model import LSTMPredictor, count_parameters  # noqa: E402
from train_lstm import _auroc, best_threshold, evaluate  # noqa: E402
from run_detection import (generate_series, metrics, model_scores,  # noqa: E402
                           train_model)


def identity_stats():
    return {"mean": [0.0, 0.0, 0.0, 0.0], "std": [1.0, 1.0, 1.0, 1.0]}


def score_testset(model, stats, win, horizon, train_df, val_df, test_seeds, trace_dir):
    th = 0.5
    vx, vy = make_windows(val_df, win, horizon, stats)
    _, _, vprobs = evaluate(model, vx, vy)
    th, _ = best_threshold(vy, vprobs)
    rows = []
    for seed in test_seeds:
        path = trace_dir / f"test_s{seed}.csv"
        if not path.exists():
            generate_series(path, 4000, seed)
        df = load_frame(str(path))
        sc = model_scores(model, df, win, stats)
        y = horizon_labels(df["label"].to_numpy(), horizon)[win - 1:]
        labels_now = df["label"].to_numpy()[win - 1:]
        faults = df["fault"].fillna("").to_numpy()[win - 1:]
        m = metrics(y, sc, (sc >= th).astype(int), labels_now, horizon, 1.0, faults)
        m["series"] = seed
        m["threshold"] = th
        rows.append(m)
    return rows


def summarise(rows, **cfg):
    keys = ("precision", "recall", "f1", "auroc", "false_episodes_per_hour", "mean_lead_s",
            "incident_detection_rate")
    out = dict(cfg)
    for k in keys:
        vals = [r[k] for r in rows]
        out[k] = [float(np.mean(vals)), float(np.std(vals))]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts", nargs="+",
                    default=["horizon", "window", "norm", "logreg", "threshold"])
    ap.add_argument("--train-steps", type=int, default=12000)
    ap.add_argument("--val-steps", type=int, default=4000)
    ap.add_argument("--test-seeds", type=int, nargs="+", default=[201, 202])
    ap.add_argument("--train-seed", type=int, default=101)
    ap.add_argument("--val-seed", type=int, default=102)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--lr", type=float, default=3e-3)
    ap.add_argument("--model-seed", type=int, default=1000)
    ap.add_argument("--outdir", type=str, default="results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    trace_dir = ROOT / "data" / "traces" / "exp"
    trace_dir.mkdir(parents=True, exist_ok=True)
    train_csv = generate_series(trace_dir / f"train_s{args.train_seed}.csv",
                                args.train_steps, args.train_seed)
    val_csv = generate_series(trace_dir / f"val_s{args.val_seed}.csv",
                              args.val_steps, args.val_seed)
    train_df, val_df = load_frame(str(train_csv)), load_frame(str(val_csv))
    stats = fit_normaliser(train_df)

    records = []
    if "horizon" in args.parts:
        for horizon in (0, 10, 30, 60):
            model, _, _, vauroc = train_model(train_df, val_df, 32, horizon, args.model_seed,
                                              args.epochs, args.lr, stats)
            rows = score_testset(model, stats, 32, horizon, train_df, val_df,
                                 args.test_seeds, trace_dir)
            rec = summarise(rows, part="horizon", horizon=horizon, window=32, norm="on")
            records.append(rec)
            print("horizon", horizon, round(rec["f1"][0], 3), round(rec["auroc"][0], 3),
                  "lead", round(rec["mean_lead_s"][0], 1))
    if "window" in args.parts:
        for win in (16, 32, 64):
            model, _, _, _ = train_model(train_df, val_df, win, 30, args.model_seed,
                                         args.epochs, args.lr, stats)
            rows = score_testset(model, stats, win, 30, train_df, val_df, args.test_seeds, trace_dir)
            rec = summarise(rows, part="window", horizon=30, window=win, norm="on")
            records.append(rec)
            print("window", win, round(rec["f1"][0], 3), round(rec["auroc"][0], 3))
    if "norm" in args.parts:
        for label, st in (("on", stats), ("off", identity_stats())):
            model, _, _, _ = train_model(train_df, val_df, 32, 30, args.model_seed,
                                         args.epochs, args.lr, st)
            rows = score_testset(model, st, 32, 30, train_df, val_df, args.test_seeds, trace_dir)
            rec = summarise(rows, part="norm", horizon=30, window=32, norm=label)
            records.append(rec)
            print("norm", label, round(rec["f1"][0], 3), round(rec["auroc"][0], 3))
    if "logreg" in args.parts:
        from sklearn.linear_model import LogisticRegression
        win, horizon = 32, 30
        x, y = make_windows(train_df, win, horizon, stats)
        vx, vy = make_windows(val_df, win, horizon, stats)
        clf = LogisticRegression(max_iter=2000, C=1.0)
        clf.fit(x.reshape(len(x), -1), y)
        th, _ = best_threshold(vy, clf.predict_proba(vx.reshape(len(vx), -1))[:, 1])
        rows = []
        for seed in args.test_seeds:
            path = trace_dir / f"test_s{seed}.csv"
            if not path.exists():
                generate_series(path, 4000, seed)
            df = load_frame(str(path))
            tx, _ = make_windows(df, win, horizon, stats)
            prob = clf.predict_proba(tx.reshape(len(tx), -1))[:, 1]
            yt = horizon_labels(df["label"].to_numpy(), horizon)[win - 1:]
            m = metrics(yt, prob, (prob >= th).astype(int),
                        df["label"].to_numpy()[win - 1:], horizon, 1.0,
                        df["fault"].fillna("").to_numpy()[win - 1:])
            rows.append(m)
        rec = summarise(rows, part="logreg", horizon=30, window=32, norm="on")
        rec["coefficients"] = int(len(clf.coef_[0]))
        records.append(rec)
        print("logreg", round(rec["f1"][0], 3), round(rec["auroc"][0], 3))
    if "threshold" in args.parts:
        model, _, _, _ = train_model(train_df, val_df, 32, 30, args.model_seed,
                                     args.epochs, args.lr, stats)
        sweep = []
        for seed in args.test_seeds:
            path = trace_dir / f"test_s{seed}.csv"
            df = load_frame(str(path))
            sc = model_scores(model, df, 32, stats)
            y = horizon_labels(df["label"].to_numpy(), 30)[31:]
            labels_now = df["label"].to_numpy()[31:]
            faults = df["fault"].fillna("").to_numpy()[31:]
            for th in np.arange(0.05, 0.96, 0.05):
                m = metrics(y, sc, (sc >= th).astype(int), labels_now, 30, 1.0, faults)
                sweep.append({"series": seed, "threshold": float(th), **m})
        sdf = pd.DataFrame(sweep)
        sdf.to_csv(outdir / "ablation_threshold_sweep.csv", index=False)
        print("threshold sweep rows", len(sdf))

    out_path = outdir / "ablation.json"
    merged = json.loads(out_path.read_text()) if out_path.exists() else []
    done = {r["part"] for r in records}
    merged = [r for r in merged if r.get("part") not in done] + records
    pd.DataFrame(merged).to_json(out_path, orient="records", indent=2)
    print(pd.DataFrame(records)[["part", "horizon", "window", "norm"]] if records else "")


if __name__ == "__main__":
    main()
