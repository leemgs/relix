"""Dependency-aware fault localisation experiment.

Setup
-----
* A random *service dependency DAG* of ``--n`` nodes is generated (layered DAG:
  every non-sink node depends on at least one node of the next layer).
* One node is chosen as the fault origin.  The fault propagates to its
  descendants only, which is the assumption behind dependency-aware
  localisation.
* The observation model is imperfect, because that is what makes the problem
  non-trivial: each descendant is reported unhealthy with probability
  ``1 - p_miss`` (masking, retries, sampling delay) and each unaffected service
  is reported unhealthy with probability ``p_false`` (independent alarms).

Methods
-------
``predecessors``  direct predecessors of every unhealthy service (the original
                  scaffold behaviour).
``rootmost``      unhealthy services without an unhealthy ancestor (proposed).

Reported metrics
----------------
``hit@1``       the origin is the first ranked candidate
``hit@set``     the origin is anywhere in the candidate set
``|C|``         mean candidate-set size, and ``pruning`` = 1 - |C| / |U|
"""

import argparse
import json
import random
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "health"))

from localize import build_graph, localise, rootmost  # noqa: E402


def layered_dag(n, p_edge, seed):
    """Random layered DAG with ``n`` nodes (edges point to lower layers)."""
    rng = random.Random(seed)
    n_layers = max(2, int(round(np.log2(max(n, 4)))))
    layers, i = [], 0
    while i < n:
        size = max(1, int(round(n / n_layers)))
        layers.append(list(range(i, min(n, i + size))))
        i += size
    g = nx.DiGraph()
    g.add_nodes_from(range(n))
    for a, b in zip(layers, layers[1:]):
        for u in a:
            targets = [v for v in b if rng.random() < p_edge]
            if not targets:
                targets = [rng.choice(b)]        # keep the graph connected
            for v in targets:
                g.add_edge(u, v)
    # de-duplicate multi-edges introduced above
    return nx.DiGraph(g)


def observe(g, origin, p_miss, p_false, rng):
    """Return the set of services reported unhealthy."""
    unhealthy = set()
    for node in nx.descendants(g, origin) | {origin}:
        if rng.random() >= p_miss:
            unhealthy.add(node)
    for node in g.nodes:
        if node != origin and node not in nx.descendants(g, origin):
            if rng.random() < p_false:
                unhealthy.add(node)
    return unhealthy


def evaluate(g, method, trials, p_miss, p_false, rng):
    hits1, hitset, sizes, pruning, usizes = 0, 0, [], [], []
    for _ in range(trials):
        origin = rng.choice(list(g.nodes))
        unhealthy = observe(g, origin, p_miss, p_false, rng)
        if not unhealthy:
            continue
        ranked = localise(g, unhealthy, method=method)
        sizes.append(len(ranked))
        usizes.append(len(unhealthy))
        hitset += int(origin in ranked)
        hits1 += int(bool(ranked) and ranked[0] == origin)
        pruning.append(1 - len(ranked) / len(unhealthy))
    n = max(1, len(sizes))
    return {
        "hit@1": hits1 / n, "hit@set": hitset / n,
        "candidate_size": float(np.mean(sizes)) if sizes else float("nan"),
        "pruning": float(np.mean(pruning)) if pruning else float("nan"),
        "unhealthy_size": float(np.mean(usizes)) if usizes else float("nan"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sizes", type=int, nargs="+", default=[10, 30, 50])
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--p-edge", type=float, default=0.35)
    ap.add_argument("--p-miss", type=float, default=0.10)
    ap.add_argument("--p-false", type=float, default=0.02)
    ap.add_argument("--graph-seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--outdir", type=str, default="results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in args.sizes:
        for seed in args.graph_seeds:
            g = layered_dag(n, args.p_edge, seed)
            if not nx.is_directed_acyclic_graph(g):
                continue
            rng = random.Random(10_000 * seed + n)
            for method in ("predecessors", "rootmost"):
                m = evaluate(g, method, args.trials, args.p_miss, args.p_false, rng)
                rows.append({"n_services": n, "graph_seed": seed, "method": method,
                             "edges": g.number_of_edges(),
                             "depth": nx.dag_longest_path_length(g), **m})
            # Reference: the classifier-free upper bound of the candidate set,
            # i.e. the whole unhealthy neighbourhood.
            rows.append({"n_services": n, "graph_seed": seed, "method": "all_unhealthy",
                         "edges": g.number_of_edges(), "depth": nx.dag_longest_path_length(g),
                         "hit@1": float("nan"), "hit@set": 1.0,
                         "candidate_size": rows[-1]["unhealthy_size"],
                         "pruning": 0.0,
                         "unhealthy_size": rows[-1]["unhealthy_size"]})
            print(f"n={n} seed={seed} depth={nx.dag_longest_path_length(g)} done")

    df = pd.DataFrame(rows)
    df.to_csv(outdir / "localization_runs.csv", index=False)
    summary = {}
    for (n, method), grp in df.groupby(["n_services", "method"]):
        summary.setdefault(str(n), {})[method] = {
            "hit@1": [float(grp["hit@1"].mean()), float(grp["hit@1"].std(ddof=0))],
            "hit@set": [float(grp["hit@set"].mean()), float(grp["hit@set"].std(ddof=0))],
            "candidate_size": [float(grp["candidate_size"].mean()),
                               float(grp["candidate_size"].std(ddof=0))],
            "pruning": [float(grp["pruning"].mean()), float(grp["pruning"].std(ddof=0))],
            "unhealthy_size": [float(grp["unhealthy_size"].mean()),
                               float(grp["unhealthy_size"].std(ddof=0))],
        }
    payload = {"protocol": {"sizes": args.sizes, "trials": args.trials,
                            "p_edge": args.p_edge, "p_miss": args.p_miss,
                            "p_false": args.p_false, "graph_seeds": args.graph_seeds},
               "summary": summary}
    (outdir / "localization_summary.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps({n: {m: {k: round(v[0], 3) for k, v in vals.items()}
                          for m, vals in d.items()} for n, d in summary.items()}, indent=2))


if __name__ == "__main__":
    main()
