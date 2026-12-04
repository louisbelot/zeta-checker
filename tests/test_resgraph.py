import random

import networkx as nx
import pytest

from zeta_checker import resgraph


def test_two_cycles_and_a_tail():
    nodes = list("abcdefg")
    edges = [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("e", "f"), ("f", "e"), ("g", "a")]
    assert resgraph.cycles(nodes, edges) == [["a", "b", "c"], ["e", "f"]]
    assert resgraph.forward(nodes, edges) == [("a", "b"), ("b", "c"), ("c", "d"), ("e", "f")]
    assert resgraph.cone("g", edges) == {"g", "a", "b", "c", "d"}
    assert resgraph.cone("d", edges) == {"d"}


def test_depth_counts_a_cycle_once():
    nodes = list("rabcx")
    edges = [("r", "a"), ("a", "b"), ("b", "a"), ("b", "c"), ("r", "x")]
    assert resgraph.depth("r", nodes, edges) == 2
    assert resgraph.depth("c", nodes, edges) == 0


def test_depth_needs_a_real_topological_order():
    nodes = list("rab")
    assert resgraph.depth("r", nodes, [("r", "a"), ("r", "b"), ("a", "b")]) == 2
    assert resgraph.depth("r", nodes, [("r", "b"), ("r", "a"), ("a", "b")]) == 2


@pytest.mark.parametrize("seed", range(30))
def test_against_networkx(seed):
    rng = random.Random(seed)
    n = rng.randint(1, 60)
    nodes = [f"v{i}" for i in range(n)]
    edges = [(rng.choice(nodes), rng.choice(nodes)) for _ in range(rng.randint(0, 3 * n))]
    edges = [(a, b) for a, b in edges if a != b]
    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_edges_from(edges)
    mine = sorted(sorted(c) for c in resgraph.sccs(nodes, edges))
    assert mine == sorted(sorted(c) for c in nx.strongly_connected_components(g))
    root = rng.choice(nodes)
    assert resgraph.cone(root, edges) == {root} | nx.descendants(g, root)
    c = nx.condensation(g)
    sub = c.subgraph({c.graph["mapping"][root]} | nx.descendants(c, c.graph["mapping"][root]))
    assert resgraph.depth(root, nodes, edges) == nx.dag_longest_path_length(sub)


def test_deep_chain_does_not_recurse():
    nodes = [str(i) for i in range(20000)]
    edges = list(zip(nodes, nodes[1:], strict=False)) + [(nodes[-1], nodes[0])]
    (big,) = resgraph.cycles(nodes, edges)
    assert len(big) == 20000
    assert resgraph.depth("0", nodes, edges[:-1]) == 19999
