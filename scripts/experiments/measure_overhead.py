"""Measure the runtime cost of the ReLiX components.

Numbers produced here are the ones quoted in the paper's overhead table:
per-sample collection cost, stream generation throughput, single-window
inference latency on CPU, batched inference throughput and the memory footprint
of the trained predictor.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "collector"))
sys.path.insert(0, str(ROOT / "src" / "predictor"))

from proc_reader import read_proc_meminfo  # noqa: E402
from data import apply_normaliser, fit_normaliser, load_frame  # noqa: E402
from model import LSTMPredictor, count_parameters  # noqa: E402


def timeit(fn, repeats, trials=7):
    """Median over ``trials`` timed blocks of ``repeats`` calls each.

    A single block is sensitive to whatever else the machine is doing (an
    earlier version of this script reported a latency 40x higher because a
    training run was still winding down).  The median over independent blocks,
    with a warm-up block discarded, is what the paper quotes.
    """
    fn()                                    # warm-up, discarded
    samples = []
    for _ in range(trials):
        t0 = time.perf_counter()
        for _ in range(repeats):
            fn()
        samples.append((time.perf_counter() - t0) / repeats)
    samples.sort()
    return samples[len(samples) // 2], samples[0], samples[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="results/models/lstm_m0.pt")
    ap.add_argument("--bundle", default="results/models/lstm_m0.json")
    ap.add_argument("--data", default="data/traces/exp/test_s201.csv")
    ap.add_argument("--repeats", type=int, default=30)
    ap.add_argument("--outdir", type=str, default="results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    model = LSTMPredictor()
    bundle = {}
    if Path(args.model).exists():
        model.load_state_dict(torch.load(args.model, map_location="cpu"))
        bundle = json.loads(Path(args.bundle).read_text())
    model.eval()
    win = int(bundle.get("win", 32))
    stats = bundle.get("normaliser", {"mean": [0.4, 0.5, 0.1, 10.0], "std": [0.2, 0.3, 0.05, 3.0]})

    collector_us, collector_lo, collector_hi = (v * 1e6 for v in timeit(read_proc_meminfo, 2000))

    import synthetic_stream
    t0 = time.perf_counter()
    n = len(list(synthetic_stream.generate(5000, seed=999, interval=0.0)))
    gen_rate = n / (time.perf_counter() - t0)

    x = torch.from_numpy(np.random.randn(1, win, 4).astype("float32"))

    def single_call():
        with torch.no_grad():
            model(x)

    lat_med, lat_lo, lat_hi = (v * 1e3 for v in timeit(single_call, args.repeats))

    batch = torch.from_numpy(np.random.randn(512, win, 4).astype("float32"))

    def run_batch():
        with torch.no_grad():
            model(batch)

    b_med, b_lo, b_hi = timeit(run_batch, 5)
    batch_throughput = 512 / b_med
    batch_throughput_lo, batch_throughput_hi = 512 / b_hi, 512 / b_lo

    params = count_parameters(model)
    payload = {
        "collector_sample_us": collector_us,
        "collector_sample_us_min": collector_lo,
        "collector_sample_us_max": collector_hi,
        "generator_samples_per_s": gen_rate,
        "inference_ms_single_window": lat_med,
        "inference_ms_single_window_min": lat_lo,
        "inference_ms_single_window_max": lat_hi,
        "inference_windows_per_s_batch512": batch_throughput,
        "inference_windows_per_s_batch512_min": batch_throughput_lo,
        "inference_windows_per_s_batch512_max": batch_throughput_hi,
        "model_params": params,
        "model_size_kb_fp32": params * 4 / 1024,
        "torch_version": torch.__version__,
        "threads": torch.get_num_threads(),
        "omp_num_threads_env": os.environ.get("OMP_NUM_THREADS", "unset"),
        "trials": 7,
        "window": win,
    }
    (outdir / "overhead.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
