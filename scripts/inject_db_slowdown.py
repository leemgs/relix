# Simulate DB slowdown by pushing high latency metrics
import time, requests, argparse, socket
ap = argparse.ArgumentParser()
ap.add_argument("--receiver", default="http://localhost:9001")
ap.add_argument("--service", default="db")
ap.add_argument("--duration", type=int, default=10)
args = ap.parse_args()
node = socket.gethostname()
end = time.time() + args.duration
while time.time() < end:
    payload = {"service": args.service, "node": node, "ts": time.time(),
               "cpu": 10.0, "mem_mb": 256.0, "latency_ms": 500.0, "ok": False, "extra": {"scenario":"db_slow"}}
    requests.post(f"{args.receiver}/ingest", json=payload, timeout=2)
    time.sleep(0.5)
print("Injected db slowdown metrics")
