#!/usr/bin/env python3
"""Run N latency-detection trials and save results to CSV.

Prereqs: ReLiX services running locally (ports 9001, 9003).
Usage:
  python scripts/bench_latency.py --trials 20 --outfile benchmarks/latency_trials.csv
"""
import argparse, time, requests, csv, uuid, sys

def trial(receiver, presenter, service, latency_ms, timeout_s):
    run_id = str(uuid.uuid4())[:8]
    t_inject = time.time()
    payload = {
        "service": service,
        "node": "local",
        "ts": t_inject,
        "cpu": 5.0,
        "mem_mb": 128.0,
        "latency_ms": latency_ms,
        "ok": False,
        "extra": {"bench":"latency", "run_id": run_id}
    }
    try:
        requests.post(f"{receiver}/ingest", json=payload, timeout=2)
    except Exception as e:
        return {"run_id": run_id, "error": f"inject_failed: {e}"}

    # poll presenter for alert with matching run_id
    t0 = time.time()
    detected_ts = None
    while time.time() - t0 < timeout_s:
        try:
            arr = requests.get(f"{presenter}/alerts", timeout=2).json()
        except Exception as e:
            arr = []
        for a in arr[::-1]:
            details = str(a.get("details",""))
            if run_id in details:
                detected_ts = a.get("ts", None)
                break
        if detected_ts is not None:
            break
        time.sleep(0.25)

    result = {
        "run_id": run_id,
        "inject_ts": t_inject,
        "detected_ts": detected_ts if detected_ts is not None else "",
        "detection_latency_s": (detected_ts - t_inject) if detected_ts else "",
        "timeout_s": timeout_s
    }
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--receiver", default="http://localhost:9001")
    ap.add_argument("--presenter", default="http://localhost:9003")
    ap.add_argument("--service", default="api")
    ap.add_argument("--latency-ms", type=float, default=400.0)
    ap.add_argument("--trials", type=int, default=10)
    ap.add_argument("--timeout-s", type=float, default=15.0)
    ap.add_argument("--outfile", default="benchmarks/latency_trials.csv")
    args = ap.parse_args()

    rows = []
    for i in range(args.trials):
        r = trial(args.receiver, args.presenter, args.service, args.latency_ms, args.timeout_s)
        rows.append(r)
        print(f"[{i+1}/{args.trials}] run_id={r['run_id']} -> latency={r.get('detection_latency_s','')}")

    # write CSV
    import os
    os.makedirs(os.path.dirname(args.outfile), exist_ok=True)
    with open(args.outfile, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["run_id","inject_ts","detected_ts","detection_latency_s","timeout_s"])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {args.outfile}")

if __name__ == "__main__":
    main()
