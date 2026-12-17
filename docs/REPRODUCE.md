# Reproducing the paper

Every number in the paper is produced by the code in this repository, on
synthetic telemetry, with a fixed seed. Nothing is typed in by hand: the tables
and figures are read from the JSON/CSV files that the experiment drivers write.

## 1. Environment

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # CPU-only torch is enough
python -m pytest tests -q                # 35 tests, ~5 s
```

Reference run reported in the paper: Python 3.12.16, torch 2.16.0+cpu,
2 CPU threads (`OMP_NUM_THREADS=2`), Linux x86-64, 4 GB RAM.

## 2. Quick start (≤ 1 minute)

```bash
make demo        # synthetic stream -> train -> infer -> dashboard
make eval        # precision/recall/F1 on the demo predictions + one figure
```

## 3. Full experiment set

```bash
make experiments        # detection, localisation, ablations, sensitivity, overhead, figures
```

or step by step, which is what the paper's subsections map to:

| Paper artifact | Command | Runtime (2 threads) | Output |
|---|---|---|---|
| Table 3, 4; Fig. 3 | `python scripts/experiments/run_detection.py` | ~3 min | `results/detection_runs.csv`, `results/detection_summary.json`, `results/models/` |
| Table 5; Fig. 4 | `python scripts/experiments/run_localization.py` | ~1 min | `results/localization_runs.csv`, `results/localization_summary.json` |
| Tables 6-8 | `python scripts/experiments/run_ablation.py --parts horizon window norm logreg threshold` | ~6 min | `results/ablation.json`, `results/ablation_threshold_sweep.csv` |
| Table 9; Fig. 5 | `python scripts/experiments/run_sensitivity.py` | ~1 min | `results/localization_sensitivity.csv`, `results/error_analysis.json` |
| Table 10 | `python scripts/experiments/measure_overhead.py` | ~10 s | `results/overhead.json` |
| Figs. 1-5 | `python scripts/experiments/make_figures.py` | ~10 s | `docs/figs/fig*.png` |

`run_ablation.py` may be split across sessions (`--parts horizon`, `--parts
window norm`, ...): parts are merged into `results/ablation.json`, so running a
subset never destroys the results of another part.

## 4. Protocol (what makes the numbers comparable)

* One **training** series (`--train-seed 101`, 12 000 steps), one
  **validation** series (`--val-seed 102`, 4 000 steps), five **held-out test**
  series (`--test-seeds 201 … 205`, 4 000 steps each). Test series use
  different seeds, so fault schedule and noise realisation are unseen.
* Predictor: window 32 steps, horizon 30 steps, 5 epochs, Adam (lr 3e-3),
  3 initialisations; results are averaged per series over initialisations.
* All detectors choose their operating point on the **validation** series under
  a common false-alarm budget of 1 episode/hour.
* `--step-seconds 1.0` maps one step to one second, which is how lead times and
  false-alarm rates per hour are computed.

## 5. Determinism

* Telemetry is generated from `random.Random(seed)` only; regenerating the
  training series reproduces it sample by sample
  (`results/error_analysis.json → reproduction`).
* `--t0` fixes the timestamp column, which makes two generated CSV files
  byte-identical.
* Neural initialisation is seeded, but CPU LSTM kernels are not bit-exact
  across library versions; expect third-decimal differences, not different
  conclusions.

## 6. Fault-injection scripts

`make faults` runs the guarded scripts under `scripts/faults/` (OOM in a
memory-capped container, DB latency, network partition, mesh-crash no-op). They
are safe by construction: nothing is executed against a live cluster unless the
caller asks for it.

## 7. Paper build

```bash
make paper              # needs pdflatex + bibtex (TinyTeX works)
make references         # re-verify every reference against Crossref
```

The Springer Nature class file (`paper/sn-jnl.cls`) and bibliography style
(`paper/sn-mathphys-num.bst`) are vendored so the PDF builds without a TeX
installation of the publisher's template package.
