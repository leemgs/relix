"""Detection / early-warning experiment.

Protocol
--------
1. One *training* series (seed ``--train-seed``), one *validation* series
   (``--val-seed``).  Every detector picks its operating point on the
   validation series only.
2. ``--n-models`` LSTM models are trained from different initialisations on the
   same training series.
3. Each detector is evaluated on ``--test-seeds`` held-out series.  Test series
   are generated with different seeds, so both the fault schedule and the noise
   realisation are unseen during training and tuning.
4. Operating points are chosen on validation with a **common false-alarm
   budget** (``--far-budget`` alert episodes per hour), so that a detector
   cannot buy recall with an unbounded alarm rate.  The unconstrained
   F1-optimal point of every detector is reported alongside, for reference.
5. Metrics per (detector, series): precision, recall, F1, AUROC, false-positive
   rate, false alert episodes per hour, incident detection rate (overall and
   per fault type) and mean early-warning lead time.

Outputs
-------
``results/detection_runs.csv``     one row per (detector, model, series)
``results/detection_summary.json`` mean/std per detector, tuning and protocol
``results/models/``                the trained predictors and their bundles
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
sys.path.insert(0, str(ROOT / "src" / "health"))

import synthetic_stream  # noqa: E402
from baselines import alert_episodes, ewma_zscore, static_threshold  # noqa: E402
from data import (apply_normaliser, fit_normaliser, horizon_labels,  # noqa: E402
                  load_frame, make_windows)
from model import LSTMPredictor, count_parameters  # noqa: E402
from train_lstm import _auroc, best_threshold, evaluate  # noqa: E402


def generate_series(path: Path, steps: int, seed: int):
    synthetic_stream.write_csv(str(path), steps, seed=seed, interval=0.0)
    return path


def train_model(train_df, val_df, win, horizon, seed, epochs, lr, stats):
    torch.manual_seed(seed)
    np.random.seed(seed)
    x, y = make_windows(train_df, win, horizon, stats)
    vx, vy = make_windows(val_df, win, horizon, stats)
    ds = TensorDataset(torch.from_numpy(x), torch.from_numpy(y).unsqueeze(1))
    dl = DataLoader(ds, batch_size=64, shuffle=True,
                    generator=torch.Generator().manual_seed(seed))
    model = LSTMPredictor()
    opt = optim.Adam(model.parameters(), lr=lr)
    lossf = torch.nn.BCEWithLogitsLoss()
    for _ in range(epochs):
        model.train()
        for xb, yb in dl:
            opt.zero_grad()
            loss = lossf(model(xb), yb)
            loss.backward()
            opt.step()
    model.eval()
    _, vauroc, vprobs = evaluate(model, vx, vy)
    th, val_f1 = best_threshold(vy, vprobs)
    return model, th, val_f1, vauroc


def model_scores(model, df, win, stats, batch=512):
    x = apply_normaliser(df[["cpu", "mem", "io", "latency"]].to_numpy(), stats)
    idx = np.arange(win - 1, len(df))
    scores = np.zeros(len(idx), dtype="float64")
    with torch.no_grad():
        for s in range(0, len(idx), batch):
            chunk = idx[s:s + batch]
            xb = torch.from_numpy(np.stack([x[i - win + 1:i + 1] for i in chunk]))
            scores[s:s + len(chunk)] = torch.sigmoid(model(xb)).numpy().ravel()
    return scores


def metrics(y_true, score, alert, labels_now, horizon, interval, faults=None):
    y_true = np.asarray(y_true).astype(int)
    alert = np.asarray(alert).astype(int)
    tp = int(((alert == 1) & (y_true == 1)).sum())
    fp = int(((alert == 1) & (y_true == 0)).sum())
    fn = int(((alert == 0) & (y_true == 1)).sum())
    tn = int(((alert == 0) & (y_true == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    hours = len(alert) * interval / 3600.0

    false_ep = sum(1 for s, e in alert_episodes(alert) if not (y_true[s:e] == 1).any())

    # One detection opportunity per incident: first alert inside
    # [start - horizon, end).  A negative delay is an early warning.
    incidents = alert_episodes(labels_now)
    delays, per_fault = [], {}
    for s, e in incidents:
        lo = max(0, s - horizon)
        hits = np.flatnonzero(alert[lo:e])
        hit = len(hits) > 0
        if hit:
            delays.append((lo + hits[0]) - s)
        if faults is not None:
            ftype = faults[s] or "unknown"
            d = per_fault.setdefault(ftype, [0, 0])
            d[0] += int(hit)
            d[1] += 1
    det_rate = len(delays) / len(incidents) if incidents else float("nan")
    mean_lead = -float(np.mean(delays)) * interval if delays else float("nan")

    out = {
        "precision": prec, "recall": rec, "f1": f1,
        "auroc": _auroc(y_true, score),
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "false_episodes_per_hour": false_ep / hours if hours else float("nan"),
        "incident_detection_rate": det_rate,
        "mean_lead_s": mean_lead,
        "n_incidents": len(incidents),
        "positives": int(y_true.sum()),
    }
    for ftype, (hit, total) in (per_fault or {}).items():
        out[f"det_{ftype}"] = hit / total if total else float("nan")
    return out


def tune(candidates, budget, vy, labels_now, horizon, interval, faults=None):
    """Pick the validation operating point with the best F1 under a FAR budget.

    ``candidates`` yields ``(params, score, alert)``.  Returns a dict with the
    chosen configuration, its validation metrics, and the unconstrained best.
    """
    feasible, best_any = None, None
    for params, score, alert in candidates:
        m = metrics(vy, score, alert, labels_now, horizon, interval, faults)
        if best_any is None or m["f1"] > best_any[1]["f1"]:
            best_any = (params, m)
        if m["false_episodes_per_hour"] <= budget:
            key = (m["f1"], -m["false_episodes_per_hour"])
            if feasible is None or key > feasible[0]:
                feasible = (key, params, m)
    if feasible is None:            # budget unreachable: take the quietest point
        quietest = None
        for params, score, alert in candidates:
            m = metrics(vy, score, alert, labels_now, horizon, interval, faults)
            if quietest is None or m["false_episodes_per_hour"] < quietest[1]["false_episodes_per_hour"]:
                quietest = (params, m)
        return {"params": quietest[0], "val": quietest[1],
                "f1_optimal": {"params": best_any[0], "val": best_any[1]},
                "budget_met": False}
    return {"params": feasible[1], "val": feasible[2],
            "f1_optimal": {"params": best_any[0], "val": best_any[1]},
            "budget_met": True}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train-steps", type=int, default=12000)
    ap.add_argument("--val-steps", type=int, default=4000)
    ap.add_argument("--test-steps", type=int, default=4000)
    ap.add_argument("--train-seed", type=int, default=101)
    ap.add_argument("--val-seed", type=int, default=102)
    ap.add_argument("--test-seeds", type=int, nargs="+", default=[201, 202, 203, 204, 205])
    ap.add_argument("--n-models", type=int, default=3)
    ap.add_argument("--win", type=int, default=32)
    ap.add_argument("--horizon", type=int, default=30)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--lr", type=float, default=3e-3)
    ap.add_argument("--far-budget", type=float, default=1.0,
                    help="max false alert episodes per hour on validation")
    ap.add_argument("--interval", type=float, default=1.0,
                    help="seconds represented by one step (for FAR and lead time)")
    ap.add_argument("--outdir", type=str, default="results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    (outdir / "models").mkdir(parents=True, exist_ok=True)
    trace_dir = ROOT / "data" / "traces" / "exp"
    trace_dir.mkdir(parents=True, exist_ok=True)

    train_csv = generate_series(trace_dir / f"train_s{args.train_seed}.csv",
                                args.train_steps, args.train_seed)
    val_csv = generate_series(trace_dir / f"val_s{args.val_seed}.csv",
                              args.val_steps, args.val_seed)
    train_df, val_df = load_frame(str(train_csv)), load_frame(str(val_csv))
    stats = fit_normaliser(train_df)

    win, horizon, interval = args.win, args.horizon, args.interval
    vy = horizon_labels(val_df["label"].to_numpy(), horizon)[win - 1:]
    val_labels = val_df["label"].to_numpy()[win - 1:]
    val_faults = val_df["fault"].fillna("").to_numpy()[win - 1:]

    # --- tune the rule-based detectors on validation -----------------------
    static_cands = []
    for scale in np.arange(0.60, 2.01, 0.05):
        score, alert = static_threshold(val_df, scale=float(scale))
        static_cands.append(({"scale": float(scale)}, score[win - 1:], alert[win - 1:]))
    static_tune = tune(static_cands, args.far_budget, vy, val_labels, horizon, interval, val_faults)

    ewma_cands = []
    for span in (10, 20, 30, 60, 120, 240):
        for k in np.arange(0.5, 8.01, 0.25):
            score, alert = ewma_zscore(val_df, span=span, k=float(k))
            ewma_cands.append(({"span": span, "k": float(k)}, score[win - 1:], alert[win - 1:]))
    ewma_tune = tune(ewma_cands, args.far_budget, vy, val_labels, horizon, interval, val_faults)

    print("validation tuning (FAR budget %.2f/h):" % args.far_budget)
    print("  static_threshold:", json.dumps(static_tune["params"]), "budget_met", static_tune["budget_met"])
    print("  ewma_zscore     :", json.dumps(ewma_tune["params"]), "budget_met", ewma_tune["budget_met"])

    # --- train the learned detectors --------------------------------------
    models = []
    for i in range(args.n_models):
        seed = 1000 + i
        model, th, val_f1, val_auroc = train_model(
            train_df, val_df, win, horizon, seed, args.epochs, args.lr, stats)
        models.append((model, th))
        torch.save(model.state_dict(), outdir / "models" / f"lstm_m{i}.pt")
        (outdir / "models" / f"lstm_m{i}.json").write_text(json.dumps(
            {"win": win, "horizon": horizon, "seed": seed, "normaliser": stats,
             "threshold": th, "val_f1": val_f1, "val_auroc": val_auroc}, indent=2))
        print(f"model {i}: val_auroc={val_auroc:.4f} val_f1={val_f1:.4f} threshold={th:.2f}")

    rows = []
    for seed in args.test_seeds:
        test_csv = generate_series(trace_dir / f"test_s{seed}.csv", args.test_steps, seed)
        df = load_frame(str(test_csv))
        labels_now = df["label"].to_numpy()[win - 1:]
        faults = df["fault"].fillna("").to_numpy()[win - 1:]
        y_true = horizon_labels(df["label"].to_numpy(), horizon)[win - 1:]

        score, alert = static_threshold(df, scale=static_tune["params"]["scale"])
        m = metrics(y_true, score[win - 1:], alert[win - 1:], labels_now, horizon, interval, faults)
        rows.append({"detector": "static_threshold", "model": "-", "series": seed, **m})

        score, alert = ewma_zscore(df, **ewma_tune["params"])
        m = metrics(y_true, score[win - 1:], alert[win - 1:], labels_now, horizon, interval, faults)
        rows.append({"detector": "ewma_zscore", "model": "-", "series": seed, **m})

        for i, (model, th) in enumerate(models):
            sc = model_scores(model, df, win, stats)
            m = metrics(y_true, sc, (sc >= th).astype(int), labels_now, horizon, interval, faults)
            rows.append({"detector": "lstm", "model": i, "series": seed, **m})
        print(f"series {seed}: scored {len(df)} steps")

    runs = pd.DataFrame(rows)
    runs.to_csv(outdir / "detection_runs.csv", index=False)

    # Report learned detectors as the mean over initialisations *per series*, so
    # the reported std reflects series variability rather than random seeds.
    per_series = runs.groupby(["detector", "series"], as_index=False).mean(numeric_only=True)
    metric_names = ["precision", "recall", "f1", "auroc", "fpr", "false_episodes_per_hour",
                    "incident_detection_rate", "mean_lead_s"]
    fault_names = sorted({c for c in runs.columns if c.startswith("det_")})
    summary = {}
    for det, grp in per_series.groupby("detector"):
        summary[det] = {"n_series": int(len(grp))}
        for m in metric_names + fault_names:
            if m in grp:
                summary[det][m] = [float(grp[m].mean()), float(grp[m].std(ddof=0))]

    params = count_parameters(LSTMPredictor())
    payload = {
        "protocol": {
            "train_steps": args.train_steps, "val_steps": args.val_steps,
            "test_steps": args.test_steps, "train_seed": args.train_seed,
            "val_seed": args.val_seed, "test_seeds": args.test_seeds,
            "win": win, "horizon": horizon, "epochs": args.epochs,
            "n_models": args.n_models, "step_seconds": interval,
            "far_budget_per_hour": args.far_budget,
            "fault_density_per_1000_steps": 6.0,
        },
        "tuned": {
            "static_threshold": static_tune["params"],
            "ewma_zscore": ewma_tune["params"],
            "budget_met": {"static_threshold": static_tune["budget_met"],
                           "ewma_zscore": ewma_tune["budget_met"]},
            "f1_optimal": {"static_threshold": static_tune["f1_optimal"],
                           "ewma_zscore": ewma_tune["f1_optimal"]},
        },
        "lstm_thresholds": [float(th) for _, th in models],
        "lstm_params": params,
        "lstm_size_kb_fp32": params * 4 / 1024,
        "summary": summary,
    }
    (outdir / "detection_summary.json").write_text(json.dumps(payload, indent=2, default=float))
    print(json.dumps({k: {m: round(v[m][0], 3) for m in ("f1", "auroc", "false_episodes_per_hour",
                                                          "mean_lead_s") if m in v}
                      for k, v in summary.items()}, indent=2))


if __name__ == "__main__":
    main()
