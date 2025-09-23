from fastapi import FastAPI
from pydantic import BaseModel
import time, os, requests
from relix.checker.connectivity import check_connectivity
from relix.checker.system_metrics import snapshot
from relix.checker.service_probe import probe_db
from relix.checker.dependency_graph import DepGraph

RECEIVER_URL = os.getenv("RECEIVER_URL","http://localhost:9001")
PRESENTER_URL = os.getenv("PRESENTER_URL","http://localhost:9003")

app = FastAPI(title="ReLiX Health Checker")
deps = DepGraph()
deps.add_edge("api","db")
deps.add_edge("auth","db")

class Thresholds(BaseModel):
    cpu_warn: float = 85.0
    latency_warn_ms: float = 100.0

TH = Thresholds()

def notify(level, service, reason, details):
    try:
        requests.post(f"{PRESENTER_URL}/notify", json={
            "level": level, "service": service, "node": "checker",
            "ts": time.time(), "reason": reason, "details": details
        }, timeout=2)
    except Exception:
        pass

@app.get("/tick")
def tick():
    # connectivity to receiver
    try:
        conn_ms = check_connectivity(f"{RECEIVER_URL}/health")
    except Exception as e:
        notify("ERROR","receiver","connectivity-failure",{"err": str(e)})
        conn_ms = -1

    # system snapshot
    sys = snapshot()
    if sys["cpu"] > TH.cpu_warn:
        notify("WARN","host","high-cpu",sys)

    # recent metrics
    try:
        recent = requests.get(f"{RECEIVER_URL}/metrics/recent?limit=50", timeout=1).json()
    except Exception as e:
        recent = []

    # naive service checks: if any latency > threshold -> alert with dependency context
    for m in recent:
        if m["latency_ms"] > TH.latency_warn_ms:
            roots = deps.root_cause(m["service"])
            notify("WARN", m["service"], "high-latency", {"latency_ms": m["latency_ms"], "roots": roots})

    return {"conn_ms": conn_ms, "sys": sys, "checked": len(recent)}

@app.get("/config")
def config():
    return TH.model_dump()
