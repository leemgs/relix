"""Measure the runtime cost of the ReLiX components.

Numbers produced here are the ones quoted in the paper's overhead table:
per-sample collection cost, stream generation throughput, single-window
inference latency on CPU, batched inference throughput and the memory footprint
of the trained predictor.
"""

import argparse
import json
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


def timeit(fn, repeats):
    t0 = time.perf_counter()
    for _ in range(repeats):
        fn()
    return (time.perf_counter() - t0) / repeats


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

    collector_us = timeit(read_proc_meminfo, 2000) * 1e6

    import synthetic_stream
    t0 = time.perf_counter()
    n = len(list(synthetic_stream.generate(5000, seed=999, interval=0.0)))
    gen_rate = n / (time.perf_counter() - t0)

    x = torch.from_numpy(np.random.randn(1, win, 4).astype("float32"))
    with torch.no_grad():
        model(x)                                    # warm-up
        latency_ms = timeit(lambda: model(x), args.repeats) * 1e3

    batch = torch.from_numpy(np.random.randn(512, win, 4).astype("float32"))
    def run_batch():
        with torch.no_grad():
            model(batch)
    batch_threadput = 512 / timeit(run_batch, 5)

    params = count_parameters(model)
    payload = {
        "collector_sample_us": collector_us,
        "generator_samples_per_s": gen_rate,
        "inference_ms_single_window": latency_ms,
        "inference_windows_per_s_batch512": batch_threadput,
        "model_params": params,
        "model_size_kb_fp32": params * 4 / 1024,
        "torch_version": torch.__version__,
        "threads": torch.get_num_threads(),
        "window": win,
    }
    (outdir / "overhead.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
