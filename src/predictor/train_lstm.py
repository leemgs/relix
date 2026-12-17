"""Train the ReLiX windowed LSTM predictor.

The original trainer fitted and evaluated on the same synthetic file.  This
version adds the three things a reviewer asks for: a chronological validation
split (no leakage), a configurable early-warning horizon, and a saved
normaliser + metadata bundle so that inference on a held-out series is exact.

Example
-------
    python src/predictor/train_lstm.py --data data/traces/train.csv \
        --val-data data/traces/val.csv --horizon 30 --seed 7 \
        --model-path data/model.pt --stats-path data/model.json
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import fit_normaliser, load_frame, make_windows  # noqa: E402
from model import LSTMPredictor, count_parameters  # noqa: E402


def evaluate(model, windows, targets, batch_size=512):
    """Return (loss, auroc, best-F1 threshold) on the given arrays."""
    model.eval()
    probs = []
    with torch.no_grad():
        for i in range(0, len(windows), batch_size):
            xb = torch.from_numpy(windows[i:i + batch_size])
            probs.append(torch.sigmoid(model(xb)).cpu().numpy().ravel())
    probs = np.concatenate(probs) if probs else np.array([])
    loss = float(np.mean(-(targets * np.log(probs + 1e-7) +
                          (1 - targets) * np.log(1 - probs + 1e-7)))) if len(probs) else float("nan")
    auroc = _auroc(targets, probs)
    return loss, auroc, probs


def _auroc(y_true, y_score):
    """Rank-based AUROC (no sklearn dependency at training time)."""
    y_true = np.asarray(y_true).astype(int)
    y_score = np.asarray(y_score, dtype="float64")
    if y_true.size == 0 or y_true.min() == y_true.max():
        return float("nan")
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype="float64")
    ranks[order] = np.arange(1, y_true.size + 1)
    pos = y_true == 1
    n_pos, n_neg = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def best_threshold(y_true, probs, grid=None):
    """Threshold maximising F1 on the validation split."""
    grid = np.linspace(0.05, 0.95, 19) if grid is None else grid
    best_f1, best_th = -1.0, 0.5
    for th in grid:
        pred = (probs >= th).astype(int)
        tp = int(((pred == 1) & (y_true == 1)).sum())
        fp = int(((pred == 1) & (y_true == 0)).sum())
        fn = int(((pred == 0) & (y_true == 1)).sum())
        if tp == 0:
            continue
        prec, rec = tp / (tp + fp), tp / (tp + fn)
        f1 = 2 * prec * rec / (prec + rec)
        if f1 > best_f1:
            best_f1, best_th = f1, float(th)
    return best_th, best_f1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="training CSV")
    ap.add_argument("--val-data", default=None, help="validation CSV (recommended)")
    ap.add_argument("--model-path", default="data/model.pt")
    ap.add_argument("--stats-path", default=None, help="JSON bundle (default: <model>.json)")
    ap.add_argument("--win", type=int, default=32, help="window length in steps")
    ap.add_argument("--horizon", type=int, default=0,
                    help="predict incidents up to this many steps ahead (0 = concurrent)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=3e-4)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.use_deterministic_algorithms(False)  # LSTM kernels have no deterministic CPU path

    df = load_frame(args.data)
    stats = fit_normaliser(df)
    train_x, train_y = make_windows(df, args.win, args.horizon, stats)
    if len(train_x) == 0:
        raise SystemExit(f"{args.data}: series shorter than the window ({args.win})")

    val_x = val_y = None
    if args.val_data:
        vdf = load_frame(args.val_data)
        val_x, val_y = make_windows(vdf, args.win, args.horizon, stats)

    ds = TensorDataset(torch.from_numpy(train_x), torch.from_numpy(train_y).unsqueeze(1))
    dl = DataLoader(ds, batch_size=args.batch_size, shuffle=True,
                    generator=torch.Generator().manual_seed(args.seed))
    model = LSTMPredictor()
    opt = optim.Adam(model.parameters(), lr=args.lr)
    lossf = torch.nn.BCEWithLogitsLoss()

    for epoch in range(args.epochs):
        model.train()
        total = 0.0
        for xb, yb in dl:
            opt.zero_grad()
            loss = lossf(model(xb), yb)
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
        line = f"epoch {epoch}: train_loss={total / len(ds):.4f}"
        if val_x is not None and len(val_x):
            vloss, vauroc, vprobs = evaluate(model, val_x, val_y)
            line += f" val_loss={vloss:.4f} val_auroc={vauroc:.4f}"
        print(line)

    threshold, val_f1 = (0.5, float("nan"))
    if val_x is not None and len(val_x):
        _, vauroc, vprobs = evaluate(model, val_x, val_y)
        threshold, val_f1 = best_threshold(val_y, vprobs)

    Path(args.model_path).parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), args.model_path)
    bundle = {
        "win": args.win,
        "horizon": args.horizon,
        "seed": args.seed,
        "features": ["cpu", "mem", "io", "latency"],
        "normaliser": stats,
        "threshold": threshold,
        "val_f1": val_f1,
        "params": count_parameters(model),
        "train_rows": int(len(df)),
        "data": str(args.data),
        "val_data": str(args.val_data) if args.val_data else None,
    }
    stats_path = args.stats_path or (str(Path(args.model_path).with_suffix(".json")))
    Path(stats_path).write_text(json.dumps(bundle, indent=2))
    print(f"Saved model -> {args.model_path} (threshold={threshold:.2f})")
    print(f"Saved bundle -> {stats_path}")


if __name__ == "__main__":
    main()
