from fastapi import FastAPI
from typing import List
from relix.common import Metric
from collections import deque
import time

app = FastAPI(title="ReLiX Receiver")
BUFFER = deque(maxlen=10000)

@app.post("/ingest")
def ingest(m: Metric):
    BUFFER.append(m.model_dump())
    return {"status": "ok"}

@app.get("/metrics/recent")
def recent(limit: int = 100):
    return list(BUFFER)[-limit:]

@app.get("/metrics/since")
def since(ts: float):
    return [m for m in BUFFER if m["ts"] >= ts]

@app.get("/health")
def health():
    return {"ok": True, "now": time.time(), "buffer_len": len(BUFFER)}
