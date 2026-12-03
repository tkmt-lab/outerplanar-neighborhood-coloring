"""Text expression DAG. Each id names its graph, independently of its line number."""
def load_dag(path, grammar='tw2'):
    nodes = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        node,op,*fields = line.split()
        i = int(node)
        args = tuple(map(int,fields))
        if i < 0 or i in nodes:
            raise ValueError(f'repeated/negative DAG id {i}')
        if op == 'seed':
            if args not in ((0,),(1,)):
                raise ValueError(f'bad seed {i}')
        elif (op not in ('parallel','series') and not (grammar=='outer' and op=='triangle')
              or len(args)!=2
              or grammar=='outer' and op=='parallel'):
            raise ValueError(f'invalid DAG node {i}')
        nodes[i] = (op,*args)
    ordered = {}
    pending = dict(nodes)
    while pending:
        ready = [i for i,(op,*args) in pending.items() if op == 'seed' or all(j in ordered for j in args)]
        if not ready:
            raise ValueError(f'cycle or unknown DAG reference at {next(iter(pending))}')
        for i in ready:
            ordered[i] = pending.pop(i)
    return ordered


def dump_dag(path,nodes):
    path.write_text(''.join(' '.join(map(str,(i,*expr)))+'\n' for i,expr in nodes.items()))
