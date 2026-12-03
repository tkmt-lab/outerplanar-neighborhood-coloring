"""Labeled simple graphs and an exact vertex sweep independent of the parse tree."""
from itertools import product


def pair(a,b):
    return (a,b) if a < b else (b,a)


def expand(key, graphs):
    op,*args = key
    if op == 'seed':
        return 2, frozenset([(0,1)] if args[0] else [])
    (n,left),(m,right) = (graphs[i] for i in args)
    if op == 'parallel':
        lmap = list(range(n))
        rmap = [0,1,*range(n,n+m-2)]
        size = n+m-2
    else:
        lmap = [0,2,*range(3,n+1)]
        rmap = [2,1,*range(n+1,n+m-1)]
        size = n+m-1
    edges = {pair(lmap[a],lmap[b]) for a,b in left}
    edges.update(pair(rmap[a],rmap[b]) for a,b in right)
    if op == 'triangle':
        edges.add((0,1))
    return size,frozenset(edges)


def adjacency(graph):
    n,edges = graph
    adj = [set() for _ in range(n)]
    for a,b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def flags(graph):
    adj = adjacency(graph)
    stack,seen = [0],{0}
    while stack:
        for v in adj[stack.pop()] - seen:
            stack.append(v)
            seen.add(v)
    return 1 in adj[0], 1 in seen


def isomorphic(left,right):
    if left == right:
        return True
    if left[0] != right[0] or len(left[1]) != len(right[1]):
        return False
    a,b = adjacency(left),adjacency(right)
    mapping = {0:0,1:1}
    if (1 in a[0]) != (1 in b[0]):
        return False

    def match():
        if len(mapping) == len(a):
            return True
        choices = []
        for u in range(len(a)):
            if u in mapping:
                continue
            available = [v for v in range(len(b)) if v not in mapping.values()
                         and len(b[v]) == len(a[u]) and all(
                             (p in a[u]) == (q in b[v]) for p,q in mapping.items())]
            if not available:
                return False
            choices.append((len(available),u,available))
        _,u,available = min(choices)
        for v in available:
            mapping[u] = v
            if match():
                return True
            del mapping[u]
        return False
    return match()


def sweep(model,graph):
    adj = adjacency(graph)
    adj[0].discard(1)
    adj[1].discard(0)
    unseen = set(range(len(adj)))
    active = []
    states = {()}
    while unseen:
        def retained(u):
            return [v for v in [*active,u] if v < 2 or adj[v] & (unseen-{u})]
        u = min(unseen,key=lambda v:(len(retained(v)),-len(adj[v]-unseen),v))
        new_active = retained(u)
        old = [*active,u]
        neighbors = [i for i,v in enumerate(active) if v in adj[u]]
        kept = [old.index(v) for v in new_active]
        done = [i for i,v in enumerate(old) if v not in new_active]
        next_states = set()
        for state in states:
            incoming = 0
            for i in neighbors:
                incoming = model.add[incoming][model.single[state[i][0]]]
            for color in model.colors:
                values = [*state,(color,incoming)]
                for i in neighbors:
                    c,s = state[i]
                    values[i] = c,model.add[s][model.single[color]]
                if all(model.complete(*values[i]) for i in done):
                    next_states.add(tuple(values[i] for i in kept))
        unseen.remove(u)
        active,states = new_active,next_states
    a,b = active.index(0),active.index(1)
    return model.matrix((r[a][0],r[b][0],r[a][1],r[b][1]) for r in states)


def predicate(mode, colors):
    if mode == 'open-cf':
        return any(colors.count(c) == 1 for c in set(colors))
    return bool(colors) and colors.count(max(colors)) == 1


def accepted(mode, coloring, adj, vertices):
    for v in vertices:
        seen = [coloring[w] for w in adj[v]]
        if mode == 'closed-um':
            seen.append(coloring[v])
        if not predicate(mode,seen):
            return False
    return True


def brute_rows(model,graph):
    adj = adjacency(graph)
    def signal(values):
        if model.mode == 'open-cf':
            return sum(min(2,values.count(c))*3**(c-1) for c in model.colors)
        if not values:
            return 0
        highest = max(values)
        return 2*(highest-1)+min(2,values.count(highest))
    rows = set()
    for colors in product(model.colors,repeat=len(adj)):
        if accepted(model.mode,colors,adj,range(2,len(adj))):
            s,t = (signal([colors[w] for w in adj[v] if w >= 2]) for v in (0,1))
            rows.add((colors[0],colors[1],s,t))
    return model.matrix(rows)
