"""Run the ReLiX predictor over a telemetry CSV.

Writes one row per window: the last observed step ``t``, the predicted risk
``score``, the horizon target ``label`` and the concurrent incident flag
``incident_now`` (so lead time and detection delay can both be derived).
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import apply_normaliser, load_frame, series_for_step  # noqa: E402
from model import LSTMPredictor  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model-path", default="data/model.pt")
    ap.add_argument("--stats-path", default=None, help="JSON bundle written by train_lstm.py")
    ap.add_argument("--out", default="data/traces/predictions.csv")
    ap.add_argument("--win", type=int, default=None, help="override the window length")
    ap.add_argument("--horizon", type=int, default=None, help="override the horizon")
    ap.add_argument("--threshold", type=float, default=None, help="override the alert threshold")
    args = ap.parse_args()

    bundle_path = Path(args.stats_path or Path(args.model_path).with_suffix(".json"))
    bundle = json.loads(bundle_path.read_text()) if bundle_path.exists() else {}
    win = args.win or int(bundle.get("win", 32))
    horizon = args.horizon if args.horizon is not None else int(bundle.get("horizon", 0))
    threshold = args.threshold if args.threshold is not None else float(bundle.get("threshold", 0.6))

    df = load_frame(args.data)
    stats = bundle.get("normaliser") or {
        "mean": df[["cpu", "mem", "io", "latency"]].mean().tolist(),
        "std": df[["cpu", "mem", "io", "latency"]].std().replace(0, 1).tolist(),
    }
    model = LSTMPredictor()
    model.load_state_dict(torch.load(args.model_path, map_location="cpu"))
    model.eval()

    x = apply_normaliser(df[["cpu", "mem", "io", "latency"]].to_numpy(), stats)
    idx = np.arange(win - 1, len(df))
    scores = np.zeros(len(idx), dtype="float32")
    batch = 512
    with torch.no_grad():
        for start in range(0, len(idx), batch):
            chunk = idx[start:start + batch]
            xb = torch.from_numpy(np.stack([x[i - win + 1:i + 1] for i in chunk]))
            scores[start:start + len(chunk)] = torch.sigmoid(model(xb)).numpy().ravel()

    out = series_for_step(df, win, horizon)
    out["score"] = scores
    out["alert"] = (scores >= threshold).astype(int)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(f"Wrote {args.out} ({len(out)} rows, win={win}, horizon={horizon}, threshold={threshold:.2f})")


if __name__ == "__main__":
    main()
