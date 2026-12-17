"""Deterministic synthetic telemetry generator for ReLiX experiments.

The generator emits the four indicators consumed by the ReLiX predictor
(``cpu``, ``mem``, ``io``, ``latency``) together with a ground-truth incident
label.  Two properties make the stream usable as an *early-warning* benchmark
rather than a plain anomaly-detection toy:

* every incident is preceded by a **ramp phase** in which the faulty
  indicator degrades monotonically but the incident has not started yet, and
* the ``fault`` column records the injected fault type, so per-fault analysis
  is possible without guessing from the label.

Faults are placed by a seeded plan, so a run is reproducible from
``--seed`` alone.  ``--interval 0`` removes the wall-clock pacing used by the
``make demo`` quick start and lets experiments be generated as fast as the CPU
allows.

Usage
-----
    python src/collector/synthetic_stream.py --duration 12000 --seed 201 \
        --interval 0 --out data/traces/s201.csv
"""

import argparse
import csv
import math
import random
import time
from datetime import datetime, timezone

FEATURES = ("cpu", "mem", "io", "latency")
FAULT_TYPES = (
    "mem_pressure",
    "oom_restart",
    "latency_spike",
    "db_slowdown",
    "net_partition",
    "io_stress",
)

# Per-fault shape: (base effect weight on each feature, latency floor added at
# full intensity).  Values are dimensionless indicator units (0-1 for cpu,
# mem and io; milliseconds for latency).
_FAULT_PROFILE = {
    "mem_pressure": {"cpu": 0.06, "mem": 0.55, "io": 0.02, "latency": 30.0},
    "oom_restart": {"cpu": 0.20, "mem": 0.62, "io": 0.05, "latency": 120.0},
    "latency_spike": {"cpu": 0.03, "mem": 0.03, "io": 0.02, "latency": 380.0},
    "db_slowdown": {"cpu": 0.02, "mem": 0.04, "io": 0.30, "latency": 180.0},
    "net_partition": {"cpu": -0.30, "mem": 0.02, "io": 0.02, "latency": 700.0},
    "io_stress": {"cpu": 0.05, "mem": 0.02, "io": 0.60, "latency": 60.0},
}


def make_plan(duration, seed, faults_per_1000=6, ramp=60, active=45, cooldown=40,
              types=None, min_gap=60):
    """Return a list of non-overlapping fault windows for ``duration`` steps.

    Each entry is ``{type, ramp_start, start, end, cool_end}``; ``start`` and
    ``end`` delimit the labelled (incident) window, ``ramp_start`` the start of
    the pre-incident degradation and ``cool_end`` the end of the recovery tail.
    """
    rng = random.Random(seed)
    types = tuple(types) if types else FAULT_TYPES
    n_faults = max(1, int(round(duration / 1000.0 * faults_per_1000)))
    plan, cursor = [], ramp + 20
    for _ in range(n_faults):
        span = ramp + active + cooldown
        if cursor + span + min_gap >= duration:
            break
        start = cursor + rng.randint(0, min(120, max(0, duration - cursor - span - min_gap)))
        plan.append({
            "type": rng.choice(types),
            "ramp_start": start - ramp,
            "start": start,
            "end": start + active,
            "cool_end": start + active + cooldown,
        })
        cursor = start + active + cooldown + min_gap
    return plan


def _intensity(t, fault):
    """Smooth 0..1..0 weight of a fault at step ``t`` (0 outside its window)."""
    if t < fault["ramp_start"] or t >= fault["cool_end"]:
        return 0.0
    if t < fault["start"]:                     # pre-incident ramp
        p = (t - fault["ramp_start"]) / max(1, fault["start"] - fault["ramp_start"])
        return p * p                            # accelerating degradation
    if t < fault["end"]:                       # incident
        return 1.0
    p = (t - fault["end"]) / max(1, fault["cool_end"] - fault["end"])
    return 1.0 - p                             # recovery tail


def gen_row(t, rng, plan):
    """Return one synthetic sample ``(cpu, mem, io, latency, label, fault)``."""
    cpu = 0.40 + 0.20 * math.sin(t / 15.0) + rng.uniform(-0.02, 0.02)
    mem = 0.50 + 0.30 * math.sin(t / 25.0) + rng.uniform(-0.02, 0.02)
    io = 0.10 + 0.05 * math.sin(t / 8.0) + rng.uniform(-0.01, 0.01)
    latency = 10.0 + 3.0 * math.sin(t / 12.0) + rng.uniform(-0.5, 0.5)

    label, active_fault = 0, ""
    for fault in plan:
        w = _intensity(t, fault)
        if w <= 0.0:
            continue
        prof = _FAULT_PROFILE[fault["type"]]
        cpu += prof["cpu"] * w
        mem += prof["mem"] * w
        io += prof["io"] * w
        latency += prof["latency"] * w
        if fault["start"] <= t < fault["end"]:
            label, active_fault = 1, fault["type"]

    # Keep indicators inside their physical range.
    cpu = min(1.0, max(0.0, cpu))
    mem = min(1.0, max(0.0, mem))
    io = min(1.0, max(0.0, io))
    latency = max(0.0, latency)
    return cpu, mem, io, latency, label, active_fault


def generate(duration, seed=0, interval=0.0, plan=None, faults_per_1000=6,
             types=None, sink=None, t0=None):
    """Yield ``dict`` samples; ``sink`` receives each row when given.

    ``t0`` fixes the epoch of the first sample so that two runs with the same
    seed produce byte-identical CSV files; leave it ``None`` to stamp samples
    with the wall clock (the behaviour of the original demo).
    """
    rng = random.Random(seed)
    plan = plan if plan is not None else make_plan(
        duration, seed, faults_per_1000=faults_per_1000, types=types)
    for t in range(duration):
        cpu, mem, io, lat, label, fault = gen_row(t, rng, plan)
        stamp = (datetime.fromtimestamp(t0 + t, tz=timezone.utc).isoformat()
                 if t0 is not None else datetime.now(timezone.utc).isoformat())
        row = {
            "timestamp": stamp,
            "step": t,
            "cpu": round(cpu, 4),
            "mem": round(mem, 4),
            "io": round(io, 4),
            "latency": round(lat, 3),
            "label": label,
            "fault": fault,
        }
        if sink is not None:
            sink(row)
        yield row
        if interval:
            time.sleep(interval)


def write_csv(path, duration, seed=0, interval=0.0, faults_per_1000=6, types=None, t0=None):
    """Generate a stream of ``duration`` steps and write it to ``path``."""
    import os
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["timestamp", "step", "cpu", "mem", "io", "latency", "label", "fault"])
        writer.writeheader()
        for row in generate(duration, seed=seed, interval=interval,
                            faults_per_1000=faults_per_1000, types=types, t0=t0):
            writer.writerow(row)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--duration", type=int, default=60, help="number of steps")
    ap.add_argument("--out", type=str, required=True)
    ap.add_argument("--seed", type=int, default=0, help="RNG seed (reproducibility)")
    ap.add_argument("--interval", type=float, default=1.0,
                    help="seconds between samples; 0 disables pacing (experiments)")
    ap.add_argument("--faults-per-1000", type=float, default=6.0,
                    help="fault density (incidents per 1000 steps)")
    ap.add_argument("--types", type=str, default=",".join(FAULT_TYPES),
                    help="comma separated subset of fault types")
    ap.add_argument("--t0", type=float, default=1766000000.0,
                    help="epoch of the first sample; makes timestamps reproducible")
    args = ap.parse_args()

    types = [t.strip() for t in args.types.split(",") if t.strip()]
    write_csv(args.out, args.duration, seed=args.seed, interval=args.interval,
              faults_per_1000=args.faults_per_1000, types=types, t0=args.t0)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
