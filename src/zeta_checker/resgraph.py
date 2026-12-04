from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable


def adjacency(edges: Iterable[tuple[str, str]]) -> dict[str, list[str]]:
    adj = defaultdict(list)
    for a, b in edges:
        if b not in adj[a]:
            adj[a].append(b)
    return adj


def sccs(nodes: list[str], edges: Iterable[tuple[str, str]]) -> list[list[str]]:
    adj = adjacency(edges)
    index, low, on, stack, out = {}, {}, set(), [], []
    for root in nodes:
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                index[v] = low[v] = len(index)
                stack.append(v)
                on.add(v)
            nbrs = adj.get(v, [])
            if i < len(nbrs):
                work.append((v, i + 1))
                w = nbrs[i]
                if w not in index:
                    work.append((w, 0))
                elif w in on:
                    low[v] = min(low[v], index[w])
                continue
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                out.append(comp)
    return out


def cycles(nodes: list[str], edges: Iterable[tuple[str, str]]) -> list[list[str]]:
    pos = {n: i for i, n in enumerate(nodes)}
    found = [sorted(c, key=pos.__getitem__) for c in sccs(nodes, edges) if len(c) > 1]
    return sorted(found, key=lambda c: pos[c[0]])


def forward(nodes: list[str], edges: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    pos = {n: i for i, n in enumerate(nodes)}
    return sorted(
        {(a, b) for a, b in edges if pos[a] < pos[b]}, key=lambda e: (pos[e[0]], pos[e[1]])
    )


def cone(root: str, edges: Iterable[tuple[str, str]]) -> set[str]:
    adj = adjacency(edges)
    seen, todo = {root}, [root]
    while todo:
        for w in adj.get(todo.pop(), []):
            if w not in seen:
                seen.add(w)
                todo.append(w)
    return seen


def depth(root: str, nodes: list[str], edges: Iterable[tuple[str, str]]) -> int:
    edges = list(edges)
    comp = {}
    for k, c in enumerate(sccs(nodes, edges)):
        for v in c:
            comp[v] = k
    dag = adjacency((comp[a], comp[b]) for a, b in edges if comp[a] != comp[b])
    start = comp[root]
    memo = {start: -1}
    stack = [(start, iter(dag.get(start, [])))]
    while stack:
        c, it = stack[-1]
        for d in it:
            if d not in memo:
                memo[d] = -1
                stack.append((d, iter(dag.get(d, []))))
                break
        else:
            stack.pop()
            memo[c] = max((memo[d] + 1 for d in dag.get(c, [])), default=0)
    return memo[start]
