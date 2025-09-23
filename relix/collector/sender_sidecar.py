#!/usr/bin/env python3
import time, argparse, socket, random, requests, psutil

def collect_metrics():
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory().used / (1024*1024)
    # simulate service latency
    latency = random.uniform(5, 40)
    return cpu, mem, latency

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--service", required=True)
    ap.add_argument("--receiver", default="http://localhost:9001")
    ap.add_argument("--interval", type=float, default=1.0)
    args = ap.parse_args()
    node = socket.gethostname()
    while True:
        cpu, mem, lat = collect_metrics()
        payload = {
            "service": args.service,
            "node": node,
            "ts": time.time(),
            "cpu": cpu,
            "mem_mb": mem,
            "latency_ms": lat,
            "ok": True,
            "extra": {}
        }
        try:
            requests.post(f"{args.receiver}/ingest", json=payload, timeout=2)
        except Exception as e:
            # best-effort
            pass
        time.sleep(args.interval)

if __name__ == "__main__":
    main()
