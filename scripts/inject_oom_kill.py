# Simulate OOM by reporting rising memory and then a failure
import time, requests, argparse, socket, random
ap = argparse.ArgumentParser()
ap.add_argument("--receiver", default="http://localhost:9001")
ap.add_argument("--service", default="auth")
ap.add_argument("--steps", type=int, default=20)
args = ap.parse_args()
node = socket.gethostname()
for i in range(args.steps):
    mem = 200 + i*50
    payload = {"service": args.service, "node": node, "ts": time.time(),
               "cpu": random.uniform(10,80), "mem_mb": mem, "latency_ms": 30.0, "ok": True, "extra": {"phase":"grow"}}
    requests.post(f"{args.receiver}/ingest", json=payload, timeout=2)
    time.sleep(0.3)
# final fail
payload = {"service": args.service, "node": node, "ts": time.time(),
           "cpu": 0.0, "mem_mb": 0.0, "latency_ms": 0.0, "ok": False, "extra": {"event":"oom_kill"}}
requests.post(f"{args.receiver}/ingest", json=payload, timeout=2)
print("Injected OOM pattern")
