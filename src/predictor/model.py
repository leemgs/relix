"""Lightweight windowed LSTM predictor.

The network maps a sliding window of ``win`` multi-indicator samples to a
single score for the incident horizon.  The head returns **logits** so that
training can use ``BCEWithLogitsLoss`` (numerically stable); use
``predict_proba`` or ``torch.sigmoid`` at inference time.

With the default configuration the model has ~70k parameters (about 280 kB in
float32), which is small enough to run on a sidecar or on the node that already
hosts the checker.
"""

import torch
import torch.nn as nn


class LSTMPredictor(nn.Module):
    def __init__(self, input_dim=4, hidden=96, layers=1, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden, num_layers=layers, batch_first=True,
                            dropout=dropout if layers > 1 else 0.0)
        self.head = nn.Sequential(
            nn.Linear(hidden, hidden // 2),
            nn.ReLU(),
            nn.Linear(hidden // 2, 1),
        )

    def forward(self, x):
        """x: (B, T, D) -> logits of shape (B, 1)."""
        y, _ = self.lstm(x)
        return self.head(y[:, -1, :])

    @torch.no_grad()
    def predict_proba(self, x):
        return torch.sigmoid(self.forward(x))


def count_parameters(model) -> int:
    return int(sum(p.numel() for p in model.parameters() if p.requires_grad))
