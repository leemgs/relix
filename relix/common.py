from pydantic import BaseModel
from typing import Dict, List, Optional
import time

class Metric(BaseModel):
    service: str
    node: str = "local"
    ts: float
    cpu: float
    mem_mb: float
    latency_ms: float
    ok: bool = True
    extra: Dict[str, float] = {}

class Alert(BaseModel):
    level: str  # INFO/WARN/ERROR
    service: str
    node: str
    ts: float
    reason: str
    details: Dict[str, float] = {}
