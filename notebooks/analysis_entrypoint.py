import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

tr = Path('data/traces/predictions.csv')
if not tr.exists():
    raise SystemExit("Missing data/traces/predictions.csv. Run `make demo` first.")

df = pd.read_csv(tr)
print("Head:")
print(df.head())

# Simple evaluation: precision/recall on synthetic labels
from sklearn.metrics import precision_recall_fscore_support
y_true = df['label'].values
y_pred = (df['score'] > 0.6).astype(int)
p, r, f1, _ = precision_recall_fscore_support(y_true, y_pred, average='binary', zero_division=0)
print(f"Precision={p:.3f}, Recall={r:.3f}, F1={f1:.3f}")

# Save a basic plot
fig = plt.figure()
plt.plot(df['t'], df['score'])
plt.xlabel("t (s)")
plt.ylabel("anomaly score")
Path('docs/figs').mkdir(parents=True, exist_ok=True)
fig.savefig('docs/figs/prediction_scores.png', bbox_inches='tight')
print("Saved docs/figs/prediction_scores.png")
