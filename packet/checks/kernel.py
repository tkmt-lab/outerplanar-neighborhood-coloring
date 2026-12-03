"""Exact boundary relations. Bit i of row j represents an attainable ordered pair."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product


def indices(bits):
    while bits:
        one = bits & -bits
        yield one.bit_length() - 1
        bits ^= one


def multiply(left, right):
    out = []
    memo = {0: 0}
    for row in left:
        if row not in memo:
            result = 0
            for index in indices(row):
                result |= right[index]
            memo[row] = result
        out.append(memo[row])
    return tuple(out)


@dataclass(frozen=True)
class Part:
    raw: tuple
    edge: bool
    linked: bool


class Model:
    def __init__(self, mode, k):
        if mode not in ('open-um', 'closed-um', 'open-cf') or k < 1:
            raise ValueError('invalid model')
        self.mode, self.k = mode, k
        cf = mode == 'open-cf'
        self.s = 3**k if cf else 2*k + 1
        self.d = k*self.s
        self.colors = range(1, k+1)
        self.single = [0] + [3**i if cf else 2*i+1 for i in range(k)]
        self.add = []
        powers = [3**i for i in range(k)]
        for a in range(self.s):
            row = []
            for b in range(self.s):
                if cf:
                    z = sum(p*min(2, a//p%3 + b//p%3) for p in powers)
                elif a and b and (a+1)//2 == (b+1)//2:
                    z = 2*((a+1)//2)
                else:
                    z = max(a, b)
                row.append(z)
            self.add.append(row)
        self.valid = [any(x//p%3 == 1 for p in powers) if cf else bool(x%2)
                      for x in range(self.s)]
        self.join = tuple(sum(1 << self.index(c,b) for b in range(self.s)
                              if self.complete(c,self.add[a][b]))
                          for c in self.colors for a in range(self.s))

    def complete(self, c, signal):
        if self.mode == 'closed-um':
            signal = self.add[signal][self.single[c]]
        return self.valid[signal]

    def index(self, c, s):
        return (c-1)*self.s + s

    def matrix(self, rows):
        result = [0]*self.d
        for a,b,s,t in rows:
            result[self.index(a,s)] |= 1 << self.index(b,t)
        return tuple(result)

    def rows(self, raw):
        for left, bits in enumerate(raw):
            a,s = divmod(left,self.s)
            for right in indices(bits):
                b,t = divmod(right,self.s)
                yield (a+1,b+1,s,t)

    def seed(self, e):
        return Part(self.matrix((a,b,0,0) for a,b in product(self.colors,repeat=2)),
                    bool(e),bool(e))

    @lru_cache(maxsize=256)
    def introduce(self, part):
        if not part.edge:
            return part.raw
        return self.matrix((a,b,self.add[s][self.single[b]],self.add[t][self.single[a]])
                           for a,b,s,t in self.rows(part.raw))

    @lru_cache(maxsize=256)
    def forget(self, raw):
        return multiply(raw,self.join)

    def series(self, left, right):
        if not (left.linked or right.linked):
            raise ValueError('forgotten component')
        raw = multiply(self.forget(self.introduce(left)),self.introduce(right))
        return Part(raw,False,left.linked and right.linked)

    def parallel(self, left, right):
        groups = {}
        for a,b,s,t in self.rows(right.raw):
            groups.setdefault((a,b),[]).append((s,t))
        rows = ((a,b,self.add[s][u],self.add[t][v])
                for a,b,s,t in self.rows(left.raw) for u,v in groups.get((a,b),()))
        return Part(self.matrix(rows), left.edge or right.edge,left.linked or right.linked)

    def profile(self, part):
        return multiply(self.join,self.forget(self.introduce(part)))

    def terminal(self, profile):
        empty = sum(1 << self.index(c,0) for c in self.colors)
        return any(profile[self.index(c,0)] & empty for c in self.colors)


def covered(smaller, larger):
    return all((x & ~y) == 0 for x,y in zip(smaller,larger,strict=True))


def operations(parts, grammar):
    for e in (0,1):
        yield ('seed',e)
    for i,p in parts.items():
        for j,q in parts.items():
            if grammar == 'tw2':
                yield ('parallel',i,j)
            if p.linked or q.linked:
                yield ('series',i,j)
                if grammar == 'outer':
                    yield ('triangle',i,j)


def evaluate(model, key, parts):
    op,*args = key
    if op == 'seed':
        return model.seed(args[0])
    left,right = (parts[i] for i in args)
    if op == 'parallel':
        return model.parallel(left,right)
    result = model.series(left,right)
    if op == 'triangle':
        return Part(result.raw,True,True)
    if op != 'series':
        raise ValueError(f'unknown operation {op}')
    return result
