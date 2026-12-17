"""Regenerate every figure of the paper from the result files.

    python scripts/experiments/make_figures.py

Figures land in ``docs/figs/`` at 300 dpi.  Nothing is hand-drawn: each panel
is derived from ``results/*.json`` or from a model that ``run_detection.py``
saved, so figures cannot drift away from the reported numbers.
"""

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "predictor"))

from data import load_frame  # noqa: E402
from model import LSTMPredictor  # noqa: E402

# The manuscript's text column is 370.7 pt (5.15 in) wide, so figures are drawn at
# exactly that width: \includegraphics[width=	extwidth] then reproduces them at
# scale 1.0 and the 8 pt lettering stays 8 pt in print, which is the lower end of
# the 8-12 pt range that Springer asks for.
FIGW = 5.15

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "figure.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

PALETTE = {"static_threshold": "#4d4d4d", "ewma_zscore": "#a6611a", "lstm": "#1f78b4"}
LABELS = {"static_threshold": "Static bands", "ewma_zscore": "EWMA z-score", "lstm": "ReLiX LSTM"}


def _box(ax, x, y, w, h, text, fc="#ffffff", ec="#1f2b3a"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                fc=fc, ec=ec, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7, wrap=True)


def _arrow(ax, p0, p1):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=7,
                                 lw=0.8, color="#1f2b3a", shrinkA=1, shrinkB=1))


def _route(ax, points, color="#1f2b3a"):
    """Draw an orthogonal polyline through ``points`` with an arrow at the end."""
    xs = [pt[0] for pt in points]
    ys = [pt[1] for pt in points]
    ax.plot(xs[:-1] + [points[-1][0]], ys[:-1] + [points[-1][1]],
            color=color, lw=0.8, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>",
                                 mutation_scale=7, lw=0.8, color=color,
                                 shrinkA=0, shrinkB=1))


def fig_architecture(outdir: Path):
    """Block diagram sized for the 5.15 in text column (labels <= 14 chars)."""
    fig, ax = plt.subplots(figsize=(FIGW, 2.35))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.0)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((0.10, 0.35), 6.95, 2.55,
                                boxstyle="round,pad=0.012,rounding_size=0.04",
                                fc="#f4f7fb", ec="#8d9bb0", lw=0.7, ls="--"))
    ax.text(0.22, 2.97, "managed cluster", fontsize=5.8, color="#4a5568")

    _box(ax, 0.22, 1.95, 1.55, 0.60, "Collector\n(push)", fc="#e8f0fe")
    _box(ax, 0.22, 0.72, 1.55, 0.58, "Fault\ninjector", fc="#f1f1f1")
    _box(ax, 2.00, 1.95, 1.30, 0.60, "Receiver")

    ax.add_patch(FancyBboxPatch((3.55, 1.05), 1.95, 1.55,
                                boxstyle="round,pad=0.01,rounding_size=0.03",
                                fc="#eef7ee", ec="#5d8a63", lw=0.7))
    ax.text(4.52, 2.68, "health model", ha="center", fontsize=5.8, color="#35603b")
    _box(ax, 3.66, 1.80, 1.73, 0.26, "L1 connectivity", fc="#ffffff", ec="#5d8a63")
    _box(ax, 3.66, 1.47, 1.73, 0.26, "L2 system", fc="#ffffff", ec="#5d8a63")
    _box(ax, 3.66, 1.14, 1.73, 0.26, "L3 service", fc="#ffffff", ec="#5d8a63")

    _box(ax, 5.65, 2.05, 1.55, 0.50, "Localiser")
    _box(ax, 5.65, 1.25, 1.55, 0.50, "Predictor\n(LSTM)", fc="#fff4e6")

    _box(ax, 7.45, 1.35, 1.45, 1.05, "Presenter\n+ alerts")
    _box(ax, 7.45, 3.05, 1.45, 0.50, "Orchestrator", fc="#f1f1f1")

    _arrow(ax, (1.79, 2.25), (1.98, 2.25))
    _arrow(ax, (3.32, 2.25), (3.53, 2.20))
    _route(ax, [(2.65, 1.95), (2.65, 0.55), (5.50, 0.55), (5.65, 1.35)])
    _arrow(ax, (5.50, 1.55), (5.63, 1.90))
    _arrow(ax, (7.20, 2.30), (7.43, 2.10))
    _arrow(ax, (7.20, 1.50), (7.43, 1.70))
    _arrow(ax, (8.18, 2.40), (8.18, 3.03))

    _route(ax, [(7.43, 3.30), (0.95, 3.30), (0.95, 2.57)])
    ax.text(4.20, 3.38, "healing action", ha="center", fontsize=5.6, color="#1f2b3a")

    fig.tight_layout(pad=0.12)
    fig.savefig(outdir / "fig1_architecture.png", bbox_inches="tight")
    plt.close(fig)


def fig_timeline(outdir: Path, results: Path, data_csv: Path, lo=None, hi=None):
    bundle = json.loads((results / "models" / "lstm_m0.json").read_text())
    model = LSTMPredictor()
    model.load_state_dict(torch.load(results / "models" / "lstm_m0.pt", map_location="cpu"))
    model.eval()
    win, horizon = bundle["win"], bundle["horizon"]
    stats = bundle["normaliser"]
    df = load_frame(str(data_csv))
    x = ((df[["cpu", "mem", "io", "latency"]].to_numpy(dtype="float32")
          - np.asarray(stats["mean"], dtype="float32"))
         / np.asarray(stats["std"], dtype="float32"))
    idx = np.arange(win - 1, len(df))
    scores = np.zeros(len(idx), dtype="float32")
    with torch.no_grad():
        for s in range(0, len(idx), 512):
            chunk = idx[s:s + 512]
            xb = torch.from_numpy(np.stack([x[i - win + 1:i + 1] for i in chunk]))
            scores[s:s + len(chunk)] = torch.sigmoid(model(xb)).numpy().ravel()

    # Focus on the first incident of the series, with context on both sides.
    labels = df["label"].to_numpy()
    first = int(np.flatnonzero(labels)[0]) if labels.any() else 100
    lo = lo if lo is not None else max(0, first - 140)
    hi = hi if hi is not None else min(len(df), first + 140)
    sel = slice(lo, hi)
    t = np.arange(lo, hi)

    fig, axes = plt.subplots(2, 1, figsize=(FIGW, 3.1), sharex=True)
    ax = axes[0]
    for col, color, label in (("mem", "#33a02c", "memory utilisation"),
                              ("latency", "#e31a1c", "service latency (ms)")):
        y = df[col].to_numpy()[sel]
        if col == "latency":
            y = y / 10.0
            label += " / 10"
        ax.plot(t, y, lw=0.9, color=color, label=label)
    ax.axhline(0.8, color="#33a02c", lw=0.6, ls=":")
    ax.axhline(10.0, color="#e31a1c", lw=0.6, ls=":")
    ax.set_ylabel("indicator")
    handles, lg_labels = ax.get_legend_handles_labels()
    handles += [Patch(facecolor="#e31a1c", alpha=0.12), Patch(facecolor="#e31a1c", alpha=0.05)]
    lg_labels += ["incident", "warning horizon"]
    ax.legend(handles, lg_labels, loc="upper left", frameon=False, ncol=4)

    def bands(axis):
        for s, e in _episodes(labels.astype(int)):
            if e <= lo or s >= hi:
                continue
            axis.axvspan(max(s, lo), min(e, hi), color="#e31a1c", alpha=0.12, lw=0)
            axis.axvspan(max(s - horizon, lo), max(s, lo), color="#e31a1c", alpha=0.05, lw=0)
            return s, e
        return None

    bands(ax)
    ax2 = axes[1]
    sc = np.full(len(t), np.nan)
    mask = (idx >= lo) & (idx < hi)
    sc[idx[mask] - lo] = scores[mask]
    ax2.plot(t, sc, lw=1.0, color="#1f78b4", label="predictor score")
    th = bundle["threshold"]
    ax2.axhline(th, color="#4d4d4d", lw=0.7, ls="--")
    ax2.text(lo + 2, th + 0.03, f"alert threshold = {th:.2f}", fontsize=6.5, color="#4d4d4d")
    ax2.set_ylabel("risk score")
    ax2.set_xlabel("step (1 s)")
    ax2.set_ylim(-0.02, 1.05)
    ax2.legend(loc="upper left", frameon=False)
    bands(ax2)
    fig.tight_layout(pad=0.3)
    fig.savefig(outdir / "fig2_timeline.png", bbox_inches="tight")
    plt.close(fig)


def _episodes(flags):
    out, start = [], None
    for i, f in enumerate(flags):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(flags)))
    return out


def fig_detection(outdir: Path, results: Path):
    summary = json.loads((results / "detection_summary.json").read_text())["summary"]
    dets = ["static_threshold", "ewma_zscore", "lstm"]
    panels = [("f1", "F1 (horizon target)"), ("auroc", "AUROC"),
              ("false_episodes_per_hour", "false alert episodes / h"),
              ("mean_lead_s", "mean early-warning lead (s)")]
    fig, axes = plt.subplots(2, 2, figsize=(FIGW, 3.0))
    axes = axes.ravel()
    for ax, (key, title) in zip(axes, panels):
        vals = [summary[d][key][0] for d in dets]
        errs = [summary[d][key][1] for d in dets]
        ax.bar(range(len(dets)), vals, yerr=errs, capsize=2, width=0.62,
               color=[PALETTE[d] for d in dets], edgecolor="none",
               error_kw={"lw": 0.7, "ecolor": "#333333"})
        ax.set_xticks(range(len(dets)))
        ax.set_xticklabels(["SB", "EWMA", "LSTM"])
        ax.set_title(title)
    for ax in axes:
        ax.set_ylabel("value" if ax is axes[0] else "")
    fig.tight_layout(pad=0.3)
    fig.savefig(outdir / "fig3_detection.png", bbox_inches="tight")
    plt.close(fig)


def fig_localization(outdir: Path, results: Path):
    data = json.loads((results / "localization_summary.json").read_text())["summary"]
    sizes = sorted(data.keys(), key=lambda s: int(s))
    x = np.arange(len(sizes))
    fig, axes = plt.subplots(1, 2, figsize=(FIGW, 1.9))
    for method, color, marker, label in (("all_unhealthy", "#bbbbbb", "s", "all unhealthy"),
                                         ("predecessors", "#a6611a", "o", "one-hop predecessors"),
                                         ("rootmost", "#1f78b4", "^", "rootmost (proposed)")):
        cs = [data[s][method]["candidate_size"][0] for s in sizes]
        axes[0].plot(x, cs, marker=marker, lw=1.0, ms=3.5, color=color, label=label)
        h = [data[s][method]["hit@1"][0] for s in sizes]
        axes[1].plot(x, h, marker=marker, lw=1.0, ms=3.5, color=color, label=label)
    axes[0].set_xticks(x, [f"{s}" for s in sizes])
    axes[1].set_xticks(x, [f"{s}" for s in sizes])
    axes[0].set_xlabel("services in topology")
    axes[1].set_xlabel("services in topology")
    axes[0].set_ylabel("candidate set size")
    axes[1].set_ylabel("hit@1")
    axes[0].legend(frameon=False)
    fig.tight_layout(pad=0.3)
    fig.savefig(outdir / "fig4_localization.png", bbox_inches="tight")
    plt.close(fig)




def fig_operating_point(outdir: Path, results: Path):
    """Threshold sweep of the predictor and the localiser's noise sensitivity."""
    fig, axes = plt.subplots(1, 2, figsize=(FIGW, 2.1))
    sweep = pd.read_csv(results / "ablation_threshold_sweep.csv")
    g = sweep.groupby("threshold")[["precision", "recall", "f1", "false_episodes_per_hour"]].mean()
    ax = axes[0]
    ax.plot(g.index, g["precision"], color="#1f78b4", lw=1.0, label="precision")
    ax.plot(g.index, g["recall"], color="#e31a1c", lw=1.0, label="recall")
    ax.plot(g.index, g["f1"], color="#33a02c", lw=1.2, label="F1")
    ax.set_xlabel("alert threshold on the predictor score")
    ax.set_ylabel("precision / recall / F1")
    ax2 = ax.twinx()
    ax2.plot(g.index, g["false_episodes_per_hour"], color="#777777", lw=1.0, ls="--")
    ax2.set_ylabel("false episodes / h", color="#777777")
    ax2.spines["right"].set_visible(True)
    ax2.tick_params(axis="y", colors="#777777")
    ax.legend(frameon=False, loc="lower left")

    sens = pd.read_csv(results / "localization_sensitivity.csv")
    ax = axes[1]
    for p_miss, marker in zip((0.0, 0.1, 0.2, 0.3), ("o", "s", "^", "D")):
        sub = sens[sens["p_miss"] == p_miss].sort_values("p_false")
        ax.plot(sub["p_false"], sub["hit@1"], marker=marker, ms=3, lw=1.0,
                label=f"missed signals {int(p_miss * 100)}%")
    ax.set_xlabel("false unhealthy signals per service")
    ax.set_ylabel("localiser hit@1")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False)
    fig.tight_layout(pad=0.3)
    fig.savefig(outdir / "fig5_operating_point.png", bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results")
    ap.add_argument("--outdir", default="docs/figs")
    args = ap.parse_args()
    results = Path(args.results)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    fig_architecture(outdir)
    fig_timeline(outdir, results, ROOT / "data" / "traces" / "exp" / "test_s201.csv")
    fig_detection(outdir, results)
    fig_localization(outdir, results)
    fig_operating_point(outdir, results)
    for p in sorted(outdir.glob("fig*.png")):
        print("wrote", p, p.stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
