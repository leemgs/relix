import argparse, pandas as pd, numpy as np, torch, torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from pathlib import Path
from model import LSTMPredictor

class SeqDS(Dataset):
    def __init__(self, df, win=16):
        X = df[['cpu','mem','io','latency']].values.astype('float32')
        y = df['label'].values.astype('float32')
        self.X, self.y = [], []
        for i in range(len(df)-win):
            self.X.append(X[i:i+win])
            self.y.append(y[i+win])
        self.X, self.y = np.stack(self.X), np.array(self.y)
    def __len__(self): return len(self.X)
    def __getitem__(self, i):
        return self.X[i], self.y[i]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--model-path", default="data/model.pt")
    ap.add_argument("--win", type=int, default=16)
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    ds = SeqDS(df, win=args.win)
    dl = DataLoader(ds, batch_size=64, shuffle=True)
    model = LSTMPredictor()
    opt = optim.Adam(model.parameters(), lr=3e-4)
    lossf = torch.nn.BCELoss()

    for epoch in range(5):
        model.train()
        tot = 0
        for X, y in dl:
            X = X.float()
            y = y.float().unsqueeze(1)
            opt.zero_grad()
            out = model(X)
            loss = lossf(out, y)
            loss.backward()
            opt.step()
            tot += loss.item()*len(X)
        print(f"epoch {epoch}: loss={tot/len(ds):.4f}")

    Path(args.model_path).parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), args.model_path)
    print(f"Saved model -> {args.model_path}")

if __name__ == "__main__":
    main()
