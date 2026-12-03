"""Replay a gzip JSON certificate against its graph DAG. Default contract: four-color open UM."""
import argparse
from collections import Counter
import gzip
import json
from itertools import product
from pathlib import Path

from dag import load_dag
from graphs import expand, flags, sweep, isomorphic, brute_rows
from kernel import Model, evaluate, covered, indices


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for k,v in pairs:
        need(k not in result,f'duplicate JSON key {k}')
        result[k] = v
    return result


def numbers(items):
    return isinstance(items,list) and all(type(x) is int for x in items)


def verify(table, dag, k=4, mode='open-um', grammar='tw2'):
    with gzip.open(table,'rt',encoding='utf-8') as stream:
        doc = json.load(stream,object_pairs_hook=unique_object)
    need(type(doc['k']) is int and doc['k']==k and doc['mode']==mode,'wrong k or mode')
    for rep in doc['representatives']:
        for row in rep['rows']:
            need(numbers(row) and len(row) == 4, f"invalid row at {rep['id']}")
    model = Model(mode,k)
    nodes = load_dag(dag, grammar)
    graphs,states = {},{}
    for i,key in nodes.items():
        graphs[i] = expand(key,graphs)
        states[i] = evaluate(model,key,states)
    parts,profiles = {},{}
    rows_total = 0
    brute_ids = []
    for r in doc['representatives']:
        i,n = r['id'],r['n']
        need(type(i) is int and i in states and i not in parts,f'invalid representative {i}')
        need(type(n) is int and n==graphs[i][0],f'order at {i}')
        edges = set()
        for e in r['edges']:
            need(numbers(e) and len(e)==2 and all(0<=v<n for v in e) and e[0]!=e[1],
                 f'bad edge at {i}')
            edge = tuple(sorted(e))
            need(edge not in edges,f'repeated edge at {i}')
            edges.add(edge)
        graph = n,frozenset(edges)
        need(isomorphic(graph,graphs[i]),f'graph differs from DAG at {i}')
        p = states[i]
        for name in ('edge','linked'):
            need(type(r[name]) in (int,bool) and r[name] in (0,1),f'bad flag {name}')
        need(flags(graph)==(p.edge,p.linked)==(r['edge'],r['linked']),f'flags at {i}')
        raw = sweep(model,graph)
        need(raw==p.raw,f'vertex sweep differs from composed DAG at {i}')
        if n <= 6:
            need(brute_rows(model,graph)==raw,f'direct coloring differs at {i}')
            brute_ids.append(i)
        expect = set(model.rows(raw))
        stored = set()
        for row in r['rows']:
            item = tuple(row)
            need(item not in stored,f'duplicate row at {i}: {row}')
            stored.add(item)
        need(expect==stored,f'rows at {i}: missing {min(expect-stored,default=None)}, '
             f'extra {min(stored-expect,default=None)}')
        rows_total += len(expect)
        parts[i],profiles[i] = p,model.profile(p)

    targets = {}
    for tr in doc['transitions']:
        need(isinstance(tr,list) and len(tr) in (3,4) and isinstance(tr[0],str)
             and numbers(tr[1:]),f'transition format {tr}')
        key = tuple(tr[:-1])
        need(key not in targets,f'duplicate transition {key}')
        targets[key] = tr[-1]
    keys = {('seed',0),('seed',1)}
    for i,j in product(parts,repeat=2):
        if grammar=='tw2':
            keys.add(('parallel',i,j))
        if parts[i].linked or parts[j].linked:
            keys.add(('series',i,j))
            if grammar=='outer':
                keys.add(('triangle',i,j))
    extra = sorted(targets.keys()-keys)
    missing = sorted(keys-targets.keys())
    holes = []
    bad = []
    match_counts = Counter()
    candidate_rows = 0
    for key in sorted(keys):
        p = evaluate(model,key,parts)
        candidate_rows += sum(row.bit_count() for row in p.raw)
        x = model.profile(p)
        same = [j for j,q in parts.items() if (q.edge,q.linked)==(p.edge,p.linked)]
        dest = [j for j in same if covered(profiles[j],x)]
        match_counts[len(dest)] += 1
        if not dest or key in targets and targets[key] not in dest:
            witnesses = {}
            for j in same:
                for a,(small,large) in enumerate(zip(profiles[j],x)):
                    lost = small & ~large
                    if lost:
                        b = next(indices(lost))
                        witnesses[j] = [a//model.s+1,b//model.s+1,a%model.s,b%model.s]
                        break
            error = dict(key=key,supplied=targets.get(key),valid=dest,
                         wrong_class=targets.get(key) not in same,first_excluded=witnesses)
            bad.append(error)
            if not dest:
                holes.append(error)
    if holes:
        raise ValueError(f'no covering representative: {holes[0]} ({len(holes)} uncovered keys)')
    need(not (extra or missing),f'missing keys {missing[:3]} ({len(missing)}), extra {extra[:3]} ({len(extra)})')
    need(not bad,f'wrong target or uncovered: {bad[:1]} ({len(bad)} failures)')
    finals = [i for i,p in parts.items() if p.linked]
    rejected = [i for i in finals if not model.terminal(profiles[i])]
    need(not rejected,f'connected terminals fail at {rejected}')
    return dict(k=k,mode=mode,grammar=grammar,dag_nodes=len(nodes),representatives=len(parts),
                graph_sweeps=len(parts),brute_ids=brute_ids,rows=rows_total,
                candidate_rows=candidate_rows,inputs_per_profile=model.d**2,
                transition_profiles=len(keys),operations=dict(Counter(key[0] for key in keys)),
                cover_count_histogram=dict(match_counts),connected=finals,accepted=len(finals))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('table',type=Path)
    cli.add_argument('dag',type=Path)
    cli.add_argument('--mode', choices=['open-um','open-cf','closed-um'],default='open-um')
    cli.add_argument('--k',type=int,default=4)
    cli.add_argument('--grammar',choices=['tw2','outer'],default='tw2')
    args = cli.parse_args()
    try:
        print(json.dumps(verify(args.table,args.dag,args.k,args.mode,args.grammar),sort_keys=True))
    except (ValueError,KeyError,IndexError,TypeError,OSError,EOFError) as exc:
        cli.exit(1,f'REJECT: {exc}\n')
