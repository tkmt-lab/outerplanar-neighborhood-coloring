"""Replay a four-colour certificate, enumerate representative colourings and verify the lower bound."""
import argparse
from collections import Counter
from functools import cache
import gzip
from itertools import combinations, product
import json
from pathlib import Path

from generate import Algebra, operations, stricter


def require(condition, message):
    if not condition:
        raise ValueError(message)


def profile(neighbors, planes, full, k):
    """Bit sets of assignments classified by the maximum and its multiplicity."""
    signals = [0] * (2 * k + 1)
    remaining = full
    for c in reversed(range(k)):
        seen = repeated = 0
        for v in neighbors:
            hits = planes[v][c]
            repeated |= seen & hits
            seen |= hits
        signals[2*c + 1] = remaining & seen & ~repeated
        signals[2*c + 2] = remaining & repeated
        remaining &= ~seen
    signals[0] = remaining
    return signals


def graph_class(n, edges):
    adj = [set() for _ in range(n)]
    for a, b in edges:
        require(0 <= a < b < n and b not in adj[a], "invalid simple edge")
        adj[a].add(b)
        adj[b].add(a)

    def reach(start):
        seen = {start}
        todo = [start]
        while todo:
            new = adj[todo.pop()] - seen
            seen.update(new)
            todo.extend(new)
        return seen

    left = reach(0)
    require(len(left | reach(1)) == n, "component without a terminal")
    return adj, 1 in adj[0], 1 in left


def direct(k, n, edges):
    """Bit i represents the base-k digits of one internal colouring, no DP on the DAG."""
    total = k ** (n - 2)
    full = (1 << total) - 1
    adj, edge, linked = graph_class(n, edges)
    planes = [None, None]
    for v in range(2, n):
        stride = k ** (v - 2)
        block = (1 << stride) - 1
        period = k * stride
        while period < total:
            block = sum(block << (i * period) for i in range(k))
            period *= k
        planes.append([block << (i * stride) for i in range(k)])
    signals = [profile(adj[v] - {0, 1}, planes, full, k) for v in (0, 1)]
    rows = []
    for u, v in product(range(1, k + 1), repeat=2):
        for t, c in enumerate((u, v)):
            planes[t] = [full if c == i else 0 for i in range(1, k+1)]
        valid = full
        for ns in adj[2:]:
            unique = profile(ns, planes, full, k)[1::2]
            valid &= sum(unique)   # disjoint by the winning colour
        for x, mask in enumerate(signals[0]):
            for y, other in enumerate(signals[1]):
                if valid & mask & other:
                    rows.append([u, v, x, y])
    return rows, edge, linked


def domain(table):
    require(table["k"] == 4 and table["mode"] == "open-um", "wrong palette or mode")
    for rep in table["representatives"]:
        for row in rep["rows"]:
            require(isinstance(row, list) and len(row) == 4
                    and all(type(value) is int for value in row),
                    f"invalid row at {rep.get('id', '?')}: expected four integers")
            u, v, x, y = row
            require(1 <= u <= 4 and 1 <= v <= 4, "terminal colour outside 1..4")
            require(0 <= x <= 8 and 0 <= y <= 8, "signal outside 0..8")


@cache
def endpoint_passes(signal, partner, external):
    values = [partner] if partner else []
    for s in (signal, external):
        if s:
            values.extend([(s + 1) // 2] * (1 if s % 2 else 2))
    return bool(values) and values.count(max(values)) == 1


@cache
def external_mask(k, x, y, partner_u, partner_v):
    size = 2 * k + 1
    return sum(1 << (a * size + b) for a, b in product(range(size), repeat=2)
               if endpoint_passes(x, partner_u, a) and endpoint_passes(y, partner_v, b))


def check_contexts(piece, k):
    for (u, v), cell in piece.cells.items():
        mask = 0
        for x, y in cell:
            mask |= external_mask(k, x, y, v if piece.edge else 0, u if piece.edge else 0)
        require(mask == piece.contexts[u, v], "external tests on raw rows")


def palette_controls(old):
    for k in (2, 3, 4):
        a = Algebra(k)
        require(list(a.colors) == list(range(1, k+1)), "colour axis")
        require(list(a.signals) == list(range(2*k+1)), "signal axis")
        require(len(a.pairs) == k*k and len(a.add) == 2*k+1
                and all(len(row) == 2*k+1 for row in a.add), "cell dimensions")
        edge = a.seed(True)
        require(set(edge.cells) == set(product(range(1, k+1), repeat=2)), "seed axis")
        check_contexts(edge, k)
        path = a.join("series", edge, edge)
        square = a.join("parallel", path, path)
        for piece in (path, square, a.join("parallel", edge, edge)):
            rows, _, _ = direct(k, piece.n, piece.edges)
            calculated = [[*c, *s] for c, cell in piece.cells.items() for s in sorted(cell)]
            require(rows == calculated, "composition colour/signal axis")
    # A five-colour body cannot be used with a replaced header.
    with gzip.open(old / "skeleton/closure.json.gz", "rt") as f:
        five = json.load(f)
    five.update(k=4, mode="open-um")
    for bad, error in ((five, "terminal colour"),
                       ({"k": 4, "mode": "open-um", "representatives":
                         [{"rows": [[4, 1, 0, 2*5]]}]}, "signal outside")):
        try:
            domain(bad)
        except ValueError as exc:
            require(error in str(exc), "unexpected negative-control failure")
        else:
            raise ValueError("five-colour control falsely accepted")
    # Even after clipping every visible index, a hidden vertex may have used 5.
    clipped = []
    for r in five["representatives"]:
        rows = [row for row in r["rows"]
                if all(c <= 4 for c in row[:2]) and all(s <= 8 for s in row[2:])]
        clipped.append({**r, "rows": rows})
    mutated = {**five, "representatives": clipped}
    domain(mutated)
    try:
        replay(old / "skeleton", mutated)
    except ValueError as exc:
        require(str(exc) == "feasible rows", "clipped control failed before full-row check")
    else:
        raise ValueError("clipped five-colour rows falsely accepted")
    print("palette controls passed for k=2,3,4; five-colour body, signal and clipped rows rejected")


def replay(out, table=None):
    if table is None:
        with gzip.open(out / "closure.json.gz", "rt", encoding="utf-8") as f:
            table = json.load(f)
    domain(table)
    a = Algebra(table["k"])
    nodes = []
    for line in (out / "closure-dag.txt").read_text().splitlines():
        index, op, *args = line.split()
        args = list(map(int, args))
        require(int(index) == len(nodes), "DAG numbering")
        if op == "seed":
            require(len(args) == 1 and args[0] in (0, 1), "DAG seed")
            node = a.seed(bool(args[0]))
        else:
            require(len(args) == 2 and all(0 <= i < len(nodes) for i in args), "DAG children")
            node = a.join(op, *(nodes[i] for i in args))
        check_contexts(node, a.k)
        nodes.append(node)

    ids = [r["id"] for r in table["representatives"]]
    require(len(set(ids)) == len(ids) and all(0 <= i < len(nodes) for i in ids), "rep ids")
    terminals = []
    assignments = row_count = 0
    for r in table["representatives"]:
        p = nodes[r["id"]]
        require((p.n, p.edges) == (r["n"], tuple(map(tuple, r["edges"]))), "realization")
        rows, edge, linked = direct(a.k, r["n"], r["edges"])
        dag_rows = [[*c, *s] for c, cell in p.cells.items() for s in sorted(cell)]
        require(rows == dag_rows == r["rows"], "feasible rows")
        require((edge, linked) == (p.edge, p.linked) == (r["edge"], r["linked"]), "class")
        assignments += a.k**p.n
        row_count += len(rows)
        if linked:
            pairs = {(u, v) for u, v, x, y in rows
                     if endpoint_passes(x, v if edge else 0, 0)
                     and endpoint_passes(y, u if edge else 0, 0)}
            require(pairs and pairs == {c for c, mask in p.contexts.items() if mask & 1},
                    "empty external context")
            terminals.append((r["id"], len(pairs)))

    transitions = {tuple(t[:-1]): t[-1] for t in table["transitions"]}
    expected = [("seed", 0), ("seed", 1), *operations(nodes, ids)]
    require(len(transitions) == len(table["transitions"]) and set(transitions) == set(expected),
            "transition population")
    for op, *args in expected:
        target = transitions[(op, *args)]
        piece = (a.seed(bool(args[0])) if op == "seed"
                 else a.join(op, *(nodes[i] for i in args)))
        check_contexts(piece, a.k)
        require(graph_class(piece.n, piece.edges)[1:] == (piece.edge, piece.linked),
                "transition graph class")
        require(target in ids and stricter(nodes[target], piece), "uncovered input")
    print(f"DAG {len(nodes)}, representatives {len(ids)}, rows {row_count}, "
          f"direct assignments {assignments}")
    print("transition populations", dict(Counter(t[0] for t in expected)), "unprocessed 0")
    print("accepted terminal colour-pair counts (id,count)", terminals, "unprocessed 0")


def anchor(old):
    lo, hi = (json.loads((old / f"outer/outer11_{name}.json").read_text())
              for name in ("lower", "upper"))
    require(all(lo[f] == hi[f] for f in ("n", "edges", "proper")), "anchor mismatch")
    require(not lo["proper"] and (lo["k"], hi["k"]) == (3,4), "anchor mode")
    n, edges = lo["n"], lo["edges"]
    adj = [[] for _ in range(n)]
    for u, v in edges:
        require(0 <= u < v < n and v not in adj[u], "anchor edge")
        adj[u].append(v)
        adj[v].append(u)
    require(all(adj), "isolated vertex")
    # Natural cyclic order puts all vertices on a circle; test alternating chords.
    for (a,b), (c,d) in combinations(edges, 2):
        require(not (a<c<b<d or c<a<d<b), "outer drawing crosses")
    def unique(colors, neighbors):
        values = [colors[i] for i in neighbors]
        return values.count(max(values)) == 1
    count = sum(all(unique(colors, ns) for ns in adj)
                for colors in product(range(1,lo["k"]+1), repeat=n))
    colors = hi["coloring"]
    require(len(colors) == n and all(1 <= c <= hi["k"] for c in colors), "anchor colours")
    passed = sum(unique(colors, ns) for ns in adj)
    require(count == 0 and passed == n, "anchor")
    print(f"outer anchor n={n}, m={len(edges)}, three-colour solutions "
          f"{count}/{lo['k']**n}, four-colour vertices {passed}/{n}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", type=Path)
    parser.add_argument("old", type=Path)
    args = parser.parse_args()
    replay(args.certificate)
    palette_controls(args.old)
    anchor(args.old)
