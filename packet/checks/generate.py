"""Generate the open-neighbourhood UM certificate from the two seeds."""
import argparse
import gzip
import json
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from pathlib import Path


def combine(a, b):
    if a and (a + 1) // 2 == (b + 1) // 2:
        return 2 * ((a + 1) // 2)
    return max(a, b)


def single(color):
    return 2 * color - 1


@dataclass
class Piece:
    n: int
    edges: tuple
    edge: bool
    linked: bool
    cells: dict          # ordered colours -> all attainable signal pairs
    contexts: dict       # ordered colours -> bit set of external signal pairs


class Algebra:
    def __init__(self, k):
        self.k = k
        self.colors = range(1, k + 1)
        self.signals = range(2 * k + 1)
        self.pairs = list(product(self.colors, repeat=2))
        self.add = [[combine(a, b) for b in self.signals] for a in self.signals]

    @lru_cache(maxsize=None)
    def accept_mask(self, x, y):
        """x,y already include a direct edge, if present."""
        return sum(1 << (a * len(self.signals) + b)
                   for a, b in product(self.signals, repeat=2)
                   if self.add[x][a] % 2 and self.add[y][b] % 2)

    def piece(self, n, edges, edge, linked, cells):
        contexts = {}
        for (u, v), cell in cells.items():
            a, b = (single(v), single(u)) if edge else (0, 0)
            mask = 0
            for x, y in cell:
                mask |= self.accept_mask(self.add[a][x], self.add[b][y])
            contexts[u, v] = mask
        return Piece(n, edges, edge, linked, cells, contexts)

    def seed(self, edge):
        cells = dict.fromkeys(self.pairs, frozenset({(0, 0)}))
        return self.piece(2, ((0, 1),) if edge else (), edge, edge, cells)

    @lru_cache(maxsize=4096)
    def parallel_cell(self, left, right):
        return frozenset((self.add[a][c], self.add[b][d])
                         for a, b in left for c, d in right)

    @lru_cache(maxsize=8192)
    def series_cell(self, left, right, from_u, from_v, w):
        direct = self.add[from_u][from_v]
        to_u = single(w) if from_u else 0
        to_v = single(w) if from_v else 0
        return frozenset((self.add[a][to_u], self.add[d][to_v])
                         for a, b in left for c, d in right
                         if self.add[direct][self.add[b][c]] % 2)

    def join(self, op, left, right):
        cells = {}
        if op == "series":
            if not (left.linked or right.linked):
                raise ValueError("series would leave a component without a terminal")
            edge, linked = False, left.linked and right.linked
            p, q, start = [0, 2], [2, 1], 3
            for u, v in self.pairs:
                cell = set()
                for w in self.colors:
                    cell.update(self.series_cell(left.cells[u, w], right.cells[w, v],
                                                 single(u) if left.edge else 0,
                                                 single(v) if right.edge else 0, w))
                cells[u, v] = frozenset(cell)
        elif op == "parallel":
            edge, linked = left.edge or right.edge, left.linked or right.linked
            p, q, start = [0, 1], [0, 1], 2
            for pair in self.pairs:
                cells[pair] = self.parallel_cell(left.cells[pair], right.cells[pair])
        else:
            raise ValueError(op)
        middle = start + left.n - 2
        n = middle + right.n - 2
        p.extend(range(start, middle))
        q.extend(range(middle, n))
        edges = {tuple(sorted((mapping[a], mapping[b])))
                 for mapping, child in ((p, left), (q, right)) for a, b in child.edges}
        return self.piece(n, tuple(sorted(edges)), edge, linked, cells)


def stricter(left, right):
    return ((left.edge, left.linked) == (right.edge, right.linked)
            and all(mask & ~right.contexts[pair] == 0 for pair, mask in left.contexts.items()))


def operations(nodes, ids):
    for i, j in product(ids, repeat=2):
        yield "parallel", i, j
        if nodes[i].linked or nodes[j].linked:
            yield "series", i, j


def generate(out):
    algebra = Algebra(4)
    nodes = [algebra.seed(bool(e)) for e in range(2)]
    dag = [("seed", e) for e in range(2)]
    ids = list(range(len(nodes)))
    while True:
        active = ids.copy()
        begin = len(nodes)
        for op, i, j in operations(nodes, ids):
            piece = algebra.join(op, nodes[i], nodes[j])
            if any(stricter(nodes[t], piece) for t in active):
                continue
            active = [t for t in active if not stricter(piece, nodes[t])]
            active.append(len(nodes))
            nodes.append(piece)
            dag.append((op, i, j))
        ids = active
        print(f"round: DAG nodes {len(nodes)}, active {len(ids)}, added {len(nodes)-begin}")
        if len(nodes) == begin:
            break

    def cover(piece):
        return next(t for t in ids if stricter(nodes[t], piece))

    transitions = [["seed", e, cover(algebra.seed(bool(e)))] for e in range(2)]
    for op, i, j in operations(nodes, ids):
        transitions.append([op, i, j, cover(algebra.join(op, nodes[i], nodes[j]))])
    reps = []
    for i in ids:
        p = nodes[i]
        rows = [[u, v, a, b] for (u, v), cell in p.cells.items() for a, b in sorted(cell)]
        reps.append(dict(id=i, n=p.n, edges=p.edges, edge=p.edge, linked=p.linked, rows=rows))
    cert = dict(k=algebra.k, mode="open-um", representatives=reps, transitions=transitions)
    data = (json.dumps(cert, separators=(",", ":")) + "\n").encode("utf-8")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "closure.json.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
            gz.write(data)
    lines = [" ".join(map(str, (i, *operation))) for i, operation in enumerate(dag)]
    (out / "closure-dag.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
