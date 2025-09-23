import argparse, time, csv, math, random
from datetime import datetime, timezone

def gen_row(t):
    # Synthetic multivariate metrics with occasional anomalies
    cpu = 0.4 + 0.2*math.sin(t/15.0) + random.uniform(-0.02,0.02)
    mem = 0.5 + 0.3*math.sin(t/25.0) + random.uniform(-0.02,0.02)
    io  = 0.1 + 0.05*math.sin(t/8.0) + random.uniform(-0.01,0.01)
    latency = 10 + 3*math.sin(t/12.0) + random.uniform(-0.5,0.5)
    # Inject anomaly every ~40s window
    label = 1 if (t // 40) % 2 == 1 and (t % 40) > 25 else 0
    if label:
        mem += 0.3
        latency += 6
    return cpu, mem, io, latency, label

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=int, default=60)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp","cpu","mem","io","latency","label"])
        for t in range(args.duration):
            cpu, mem, io, lat, label = gen_row(t)
            w.writerow([datetime.now(timezone.utc).isoformat(), f"{cpu:.3f}", f"{mem:.3f}", f"{io:.3f}", f"{lat:.3f}", label])
            time.sleep(1)
    print(f"Wrote {args.out}")

if __name__ == "__main__":
    main()
