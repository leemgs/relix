import argparse, pandas as pd, numpy as np, torch
from pathlib import Path
from model import LSTMPredictor

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--model-path", default="data/model.pt")
    ap.add_argument("--out", default="data/traces/predictions.csv")
    ap.add_argument("--win", type=int, default=16)
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    X = df[['cpu','mem','io','latency']].values.astype('float32')
    y = df['label'].values.astype('float32')
    model = LSTMPredictor()
    model.load_state_dict(torch.load(args.model_path, map_location='cpu'))
    model.eval()

    scores = []
    for i in range(len(df)-args.win):
        xin = torch.from_numpy(X[i:i+args.win][None, ...])
        with torch.no_grad():
            s = model(xin).item()
        scores.append(s)
    out = pd.DataFrame({
        't': list(range(args.win, args.win+len(scores))),
        'score': scores,
        'label': y[args.win:args.win+len(scores)]
    })
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(f"Wrote {args.out} ({len(out)} rows)")

if __name__ == "__main__":
    main()
