"""Dependency-aware fault localisation.

Given the set of services that currently breach a health check and the service
dependency graph, the localiser returns a *candidate set* of root causes.  Two
strategies are provided:

``predecessors``
    The behaviour of the original scaffold: report the direct predecessors of
    the failing service (one hop, no propagation reasoning).

``rootmost``
    Proposed strategy: keep only unhealthy services that have no unhealthy
    ancestor.  Because a fault propagates *down* the dependency DAG, the
    rootmost unhealthy services are the only ones whose own health cannot be
    explained by an upstream failure, which prunes the candidate set to the
    frontier of the unhealthy region.

Both functions are deterministic and run in O(V + E) per query.
"""

from typing import Dict, Iterable, List, Set

import networkx as nx


def build_graph(edges: Iterable[tuple], nodes: Iterable[str] = ()) -> nx.DiGraph:
    """Build the service dependency DAG (``a -> b`` means *a depends on b*)."""
    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_edges_from(edges)
    if not nx.is_directed_acyclic_graph(g):
        raise ValueError("service dependency graph must be a DAG")
    return g


def predecessors(g: nx.DiGraph, failing: str) -> List[str]:
    """Naive one-hop localisation (original scaffold behaviour)."""
    if failing not in g:
        return [failing]
    preds = list(g.predecessors(failing))
    return preds or [failing]


def rootmost(g: nx.DiGraph, unhealthy: Iterable[str], severity: Dict[str, int] = None) -> List[str]:
    """Return the rootmost unhealthy services, deepest-first on ties.

    ``severity`` (optional) breaks ties so that a critical service is reported
    before a warning-only one at the same depth.
    """
    unhealthy: Set[str] = {u for u in unhealthy if u in g}
    if not unhealthy:
        return []
    severity = severity or {}
    candidates = [u for u in unhealthy if not (nx.ancestors(g, u) & unhealthy)]
    depth = _depth_map(g)
    candidates.sort(key=lambda u: (-severity.get(u, 0), -depth.get(u, 0), u))
    return candidates


def _depth_map(g: nx.DiGraph) -> Dict[str, int]:
    """Height of every node: longest path to a sink (0 for sinks).

    Computed once in reverse topological order, so the whole ranking is O(V+E).
    """
    depth: Dict[str, int] = {}
    for node in reversed(list(nx.topological_sort(g))):
        succ = list(g.successors(node))
        depth[node] = 0 if not succ else 1 + max(depth[s] for s in succ)
    return depth


def localise(g: nx.DiGraph, unhealthy: Iterable[str], method: str = "rootmost",
             severity: Dict[str, int] = None) -> List[str]:
    """Dispatch to a localisation strategy."""
    if method == "rootmost":
        return rootmost(g, unhealthy, severity=severity)
    if method == "predecessors":
        out: List[str] = []
        for svc in unhealthy:
            for p in predecessors(g, svc):
                if p not in out:
                    out.append(p)
        return out
    raise ValueError(f"unknown localisation method: {method}")
