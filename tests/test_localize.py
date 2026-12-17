"""Unit tests for dependency-aware localisation."""

import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "health"))

import localize  # noqa: E402


def chain(n=5):
    # 0 -> 1 -> 2 -> ...
    return localize.build_graph([(i, i + 1) for i in range(n - 1)], nodes=range(n))


def test_build_graph_requires_a_dag():
    with pytest.raises(ValueError):
        localize.build_graph([("a", "b"), ("b", "a")])


def test_rootmost_returns_the_origin_of_a_propagated_fault():
    g = chain(6)
    assert localize.rootmost(g, {3, 4, 5}) == [3]


def test_rootmost_returns_nothing_when_everything_is_healthy():
    assert localize.rootmost(chain(4), set()) == []


def test_rootmost_keeps_independent_faults():
    g = localize.build_graph([(0, 1), (0, 2), (1, 3), (2, 3)], nodes=range(4))
    got = set(localize.rootmost(g, {1, 2, 3}))
    assert got == {1, 2}


def test_depth_tiebreak_prefers_the_deeper_service():
    g = localize.build_graph([(0, 1), (0, 2), (1, 3)], nodes=range(4))
    ranked = localize.rootmost(g, {1, 2})
    assert set(ranked) == {1, 2}
    assert ranked[0] == "1" or ranked[0] == 1     # node 1 is one hop further from the sink


def test_severity_breaks_ties():
    g = localize.build_graph([(0, 1), (0, 2)], nodes=range(3))
    ranked = localize.rootmost(g, {1, 2}, severity={1: 1, 2: 2})
    assert ranked[0] == 2


def test_one_hop_predecessors_reproduce_the_legacy_behaviour():
    g = localize.build_graph([(0, 1), (0, 2), (1, 3)], nodes=range(4))
    assert localize.predecessors(g, 3) == [1]
    assert localize.predecessors(g, 0) == [0]      # a root has no predecessor: fall back to itself
    assert localize.localise(g, {3}, method="predecessors") == [1]


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError):
        localize.localise(chain(3), {1}, method="magic")


def test_unknown_service_is_ignored_by_rootmost():
    g = chain(3)
    assert localize.rootmost(g, {"not-a-service", 2}) == [2]


def test_depth_map_is_computed_for_large_graphs():
    g = nx.balanced_tree(2, 4, create_using=nx.DiGraph)
    depth = localize._depth_map(g)
    assert depth[0] == 4 == nx.dag_longest_path_length(g)
    leaves = [n for n in g.nodes if g.out_degree(n) == 0]
    assert all(depth[n] == 0 for n in leaves)
    assert all(depth[n] >= 1 for n in g.nodes if n not in leaves)
