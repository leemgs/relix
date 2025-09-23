import torch
import torch.nn as nn

class LSTMPredictor(nn.Module):
    def __init__(self, input_dim=4, hidden=128, layers=1, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden, num_layers=layers, batch_first=True, dropout=dropout if layers>1 else 0.0)
        self.head = nn.Sequential(
            nn.Linear(hidden, hidden//2),
            nn.ReLU(),
            nn.Linear(hidden//2, 1),
            nn.Sigmoid()
        )
    def forward(self, x):
        # x: (B, T, D)
        y, _ = self.lstm(x)
        y = y[:, -1, :]  # last step
        return self.head(y)  # (B,1)
