#!/usr/bin/env python3
"""Generate a summary report (Markdown + PNG charts) from latency_trials.csv.

Usage:
  python scripts/generate_report.py --in benchmarks/latency_trials.csv --outdir reports/
Outputs:
  - reports/summary.md
  - reports/latency_hist.png
  - reports/latency_box.png
"""
import argparse, csv, statistics, os
from typing import List
import matplotlib.pyplot as plt

def load_latencies(csv_path) -> List[float]:
    vals = []
    with open(csv_path) as f:
        r = csv.DictReader(f)
        for row in r:
            try:
                v = float(row["detection_latency_s"])
                vals.append(v)
            except:
                pass
    return vals

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", default="benchmarks/latency_trials.csv")
    ap.add_argument("--outdir", default="reports")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    vals = load_latencies(args.infile)
    if not vals:
        print("No latency values found. Run bench_latency.py first.")
        return

    vals_sorted = sorted(vals)
    mean = statistics.mean(vals)
    median = statistics.median(vals)
    p95 = vals_sorted[int(0.95*len(vals_sorted))-1]
    p99 = vals_sorted[int(0.99*len(vals_sorted))-1] if len(vals_sorted) >= 100 else vals_sorted[-1]

    # Histogram
    plt.figure()
    plt.hist(vals, bins=10)
    plt.xlabel("Detection latency (s)")
    plt.ylabel("Count")
    plt.title("ReLiX detection latency histogram")
    hist_path = os.path.join(args.outdir, "latency_hist.png")
    plt.savefig(hist_path, bbox_inches="tight")
    plt.close()

    # Boxplot
    plt.figure()
    plt.boxplot(vals, vert=True, labels=["ReLiX"])
    plt.ylabel("Detection latency (s)")
    plt.title("ReLiX detection latency boxplot")
    box_path = os.path.join(args.outdir, "latency_box.png")
    plt.savefig(box_path, bbox_inches="tight")
    plt.close()

    # Markdown report
    md = f"""# ReLiX Experiment Report

**Input:** `{args.infile}`

## Detection Latency (seconds)
- Mean: {mean:.3f}
- Median: {median:.3f}
- P95: {p95:.3f}
- P99: {p99:.3f}
- N: {len(vals)}

## Figures
- Histogram: `latency_hist.png`
- Boxplot: `latency_box.png`

## Notes
- The benchmark injects high-latency metrics and measures time to first corresponding alert observed via the Presenter API.
- For fair comparison with other systems (e.g., Prometheus), replicate the same injection timestamps and compute alert firing timestamps from their APIs, then place side-by-side in the same CSV schema.
"""
    md_path = os.path.join(args.outdir, "summary.md")
    with open(md_path, "w") as f:
        f.write(md)
    print(f"Wrote {md_path}\nWrote {hist_path}\nWrote {box_path}")

if __name__ == "__main__":
    main()
