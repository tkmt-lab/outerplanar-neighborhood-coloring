"""Construct concrete certificates by searching for representatives with fewer accepted inputs."""
import argparse
import gzip
import json
from pathlib import Path

from kernel import Model, covered, operations, evaluate
from graphs import expand
from dag import dump_dag

def generate(model, grammar, output, limit):
    output.mkdir(parents=True,exist_ok=True)
    nodes = {0:('seed',0),1:('seed',1)}
    ids = list(nodes)
    parts = {}
    for i,key in nodes.items():
        parts[i] = evaluate(model,key,parts)
    active = {i:parts[i] for i in ids}
    profiles = {i:model.profile(p) for i,p in active.items()}
    def covers(p,x):
        return [i for i,q in active.items() if (p.edge,p.linked)==(q.edge,q.linked)
                and covered(profiles[i],x)]
    history = []
    while True:
        new = False
        transitions = []
        scanned = 0
        for key in operations(active.copy(),grammar):
            p = evaluate(model,key,parts)
            x = model.profile(p)
            matches = covers(p,x)
            scanned += 1
            if matches:
                transitions.append([*key,matches[0]])
                continue
            if len(nodes)>=limit:
                dump_dag(output/'frontier-dag.txt',nodes)
                info = dict(active=list(active),first_uncovered=key,
                            remaining=list(operations(active,grammar)),history=history)
                (output/'frontier.json').write_text(json.dumps(info)+'\n')
                raise ValueError(f'node limit, first uncovered {key}')
            i = max(nodes)+1
            nodes[i] = key
            parts[i] = p
            for j in list(active):
                q = active[j]
                if (p.edge,p.linked)==(q.edge,q.linked) and covered(x,profiles[j]):
                    del active[j]
            active[i],profiles[i] = p,x
            new = True
            if p.linked and not model.terminal(x):
                dump_dag(output/'obstruction-dag.txt',nodes)
                print(json.dumps(dict(obstruction=i,expression=key)),flush=True)
                return False
        history.append(dict(scanned=scanned,active=len(active),nodes=len(nodes)))
        print(json.dumps(history[-1]),flush=True)
        if not new:
            break
    graphs = {}
    for i,key in nodes.items():
        graphs[i] = expand(key,graphs)
    reps = [dict(id=i,n=graphs[i][0],edges=sorted(graphs[i][1]),edge=p.edge,
                 linked=p.linked,rows=sorted(model.rows(p.raw))) for i,p in active.items()]
    data = dict(mode=model.mode,k=model.k,representatives=reps,transitions=transitions)
    dump_dag(output/'closure-dag.txt',nodes)
    (output/'closure.json.gz').write_bytes(gzip.compress(
        json.dumps(data,separators=(',',':')).encode(),compresslevel=9,mtime=0))
    return True


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode',choices=['open-um','open-cf','closed-um'])
    cli.add_argument('k',type=int)
    cli.add_argument('grammar',choices=['outer','tw2'])
    cli.add_argument('output',type=Path)
    cli.add_argument('--limit',type=int,default=400)
    args = cli.parse_args()
    ok = generate(Model(args.mode,args.k),args.grammar,args.output,args.limit)
    raise SystemExit(0 if ok else 1)
