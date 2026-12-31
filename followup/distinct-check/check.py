"""Sharp bounds over largest disjoint subsets of the published pairs, using Python 3.11."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import csv, io, sys
HERE=Path(__file__).resolve().parent

def need(truth,message):
    if not truth:raise ValueError(message)

def edges(rows,unit):
    for x in rows:
        tail=(x['id_sha256'],x['file_sha256']) if unit=='test' else ()
        a=(x['task'],x['model'],x['before'],*tail)
        b=(x['task'],x['control_model'],x['control_before'],*tail)
        yield a,b,int(x['loss_next']=='fail')-int(x['control_next']=='fail')

def blocks(rows):
    adj=defaultdict(set)
    for a,b,_ in rows:
        adj[a].add(b)
        adj[b].add(a)
    remaining=set(adj)
    while remaining:
        todo=[min(remaining)]
        component=set()
        while todo:
            node=todo.pop()
            if node not in component:
                component.add(node)
                todo.extend(adj[node]-component)
        remaining-=component
        yield [(a,b,d)for a,b,d in rows if a in component]

def solve(block):
    # For each control either skip it or use it once with any unoccupied loss.
    by_control=defaultdict(list)
    for a,b,d in block:by_control[b].append((a,d))
    controls=sorted(by_control)
    @lru_cache(None)
    def dp(i,used):
        if i==len(controls):return (0,0,0)
        candidates=[dp(i+1,used)]
        for a,d in by_control[controls[i]]:
            if a in used:continue
            n,lo,hi=dp(i+1,used|{a})
            candidates.append((n+1,lo+d,hi+d))
        size=max(t[0]for t in candidates)
        return size,min(t[1]for t in candidates if t[0]==size),max(t[2]for t in candidates if t[0]==size)
    return dp(0,frozenset())

def enumerate_subsets(block):
    # Independent edge-by-edge enumeration. Parallel edges with identical scores are equivalent.
    found=defaultdict(set)
    def visit(es,n,total):
        found[n].add(total)
        for i,(a,b,d) in enumerate(es):
            visit([(x,y,w)for x,y,w in es[i+1:] if a!=x and b!=y],n+1,total+d)
    visit(sorted(set(block)),0,0)
    n=max(found)
    return n,min(found[n]),max(found[n])

def check(rows,unit):
    e=list(edges(rows,unit))
    a={x for x,y,d in e};b={y for x,y,d in e}
    need(not a&b,'An edit served in both roles')
    totals=[0,0,0]
    for block in blocks(e):
        t=solve(block)
        need(t==enumerate_subsets(block),'Different bounds')
        totals=[x+y for x,y in zip(totals,t)]
    return (len(e),sum(d for x,y,d in e),len(a),len(b),*totals)

def rebuild():
    need(sha256((HERE/'plan.md').read_bytes()).hexdigest()=='ba9a81b1e2bc06c4169fb72b9bc2222a809308eb8de470cd5704da036d3dfc06','Plan differs')
    with (HERE.parent/'matched.csv').open()as f: rows=[r for r in csv.DictReader(f)if r['status']=='paired']
    need(all(x[k]in ('pass','fail')for x in rows for k in ('loss_next','control_next')),'Unknown next outcome')
    data=[[r for r in rows if (r['model']=='claude-sonnet-4.6')==sixth]for sixth in [False,True]]
    need([len(x)for x in data]==[207,26],'Pair inputs changed')
    need(solve([(0,2,-1),(0,3,1),(1,3,1)])==(2,0,0),'Size before score')
    need(solve([(0,2,1),(0,2,-1)])==(1,-1,1),'Parallel alternatives')
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow('archives omitted unit original_pairs original_net distinct_losses distinct_controls retained min_net max_net'.split())
    for name,group in zip(['first_five','sixth'],data):
        for drop in ['']+sorted({x['repository']for x in group}):
            sub=[x for x in group if x['repository']!=drop]
            for unit in ('test','edit'):
                w.writerow([name,drop,unit,*check(sub,unit)])
    return out.getvalue()

if __name__=='__main__':
    text=rebuild()
    dest=HERE/'bounds.csv'
    if sys.argv[1:]==['--write']:dest.write_bytes(text.encode())
    need(dest.read_bytes()==text.encode(),'Results differ')
    print('Verified every maximum size and both endpoints by enumeration.')
