"""Compare inspection policies using exact arithmetic, one action per eligible history."""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NEW = ('minimax-m2.1', 'gpt-5.4')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def first_five():
    witnesses = defaultdict(list)
    for row in read(ROOT/'results/witnesses.csv'):
        witnesses[row['model'],row['task']].append(int(row['after'].removeprefix('Iter_')))
    for r in read(ROOT/'results/runs.csv'):
        hits = witnesses.pop((r['model'],r['task']), [])
        if r['zero']=='1':
            need(int(r['events']) == len(hits), 'Lost event')
            need(bool(hits) == bool(int(r['strict'])), 'Disagrees with paper')
        else:
            need(not hits and not r['events'] and not r['strict'], 'Unexpected assessment')
        yield dict(model=r['model'], task=r['task'], counts=r['counts'], missing=r['missing'],
                   positive_steps=' '.join(map(str,sorted(set(hits)))),
                   events=r['events'] if r['zero']=='1' else '')
    need(not witnesses, 'Extra witness')


def rate(counts, hits):
    gains = [b-a for a,b in pairwise(counts)]
    need(gains and min(gains)>=0, 'Noneligible history')
    steps = list(range(1,len(counts)))
    need(hits.issubset(steps), 'Unknown transition')
    tied = [i for i in steps if gains[i-1] == min(gains)]
    # Ties in min/max retain the first step. A uniform draw is a separate rule.
    result = dict(first=int(1 in hits), last=int(steps[-1] in hits),
                  smallest=int(tied[0] in hits),
                  largest=int(gains.index(max(gains))+1 in hits),
                  uniform=Fraction(len(hits),len(steps)),
                  uniform_min=Fraction(len(hits.intersection(tied)),len(tied)))
    return result


def load(rows):
    out = {}
    for r in rows:
        k = (r['model'],r['task'])
        need(k not in out,'Repeated history')
        counts = list(map(int,r['counts'].split()))
        need(2<=len(counts)<=21 and min(counts)>=0, 'Invalid length or count')
        need((counts==sorted(counts)) == (r['events']!=''), 'Eligibility')
        if r['events']=='':
            need(not r['positive_steps'],'Unassessed history has flags')
            out[k] = None
            continue
        hits = list(map(int,r['positive_steps'].split()))
        need(int(r['missing'])==0 and hits==sorted(set(hits)) and
             bool(hits)==bool(int(r['events'])) and len(hits)<=int(r['events']), 'Bad ledger')
        out[k] = (rate(counts,set(hits)), bool(hits), int(r['events']),len(hits))
    return out


def summary(d):
    rows = [x for x in d if x is not None]
    affected = sum(x[1] for x in rows)
    found = {k:sum(x[0][k] for x in rows) for k in rows[0][0]}
    need(all(0<=v<=affected for v in found.values()), 'Out of range')
    return dict(histories=len(d), inspections=len(rows), affected=affected,
                unaffected=len(rows)-affected, affected_steps=sum(x[3] for x in rows),
                events=sum(x[2] for x in rows), found={k:str(v) for k,v in found.items()})


def compute():
    old = load(first_five())
    new = load(read(HERE/'runs.csv'))
    tasks = {t for m,t in old}
    need(len(old)==500 and len(tasks)==100 and set(new)=={(m,t) for t in tasks for m in NEW},
         'Wrong task roster')
    all_data = {**old,**new}
    common = set.intersection(*[{t for (a,t),v in all_data.items() if a==m and v}
                                 for m in {k[0] for k in all_data}])
    both = {t for t in tasks if all(new[m,t] for m in NEW)}
    report = dict(first_five=summary(list(old.values())),holdout=summary(list(new.values())))
    for label,selected in [('all',tasks),('eligible_both',both),('eligible_all_seven',common)]:
        report[label]={m:summary([v for (a,t),v in all_data.items() if a==m and t in selected])
                       for m in sorted({k[0] for k in all_data}) if label!='eligible_both' or m in NEW}
    return report


def test():
    need(rate([7,9,9,9],{3})==dict(first=0,last=1,smallest=0,largest=0,
                                   uniform=Fraction(1,3),uniform_min=Fraction(1,2)), 'Tie rule')
    need(rate([7,8],{1})['smallest']==1 and not any(rate([0,0],set()).values()),'One step')
    for data in [([5,4],set()),([1,2],{0}),([1],set())]:
        try:
            rate(*data)
        except ValueError:
            continue
        raise ValueError('Accepted a malformed case')
    need(hashlib.sha256((HERE/'runs.csv').read_bytes()).hexdigest()=='7e730d90c659fd5368eb2048cbaaa05b4dad1216e5fdd313e7a6ac6f63c22317','Holdout digest')
    report = compute()
    if sys.argv[1:]==['--write']:
        (HERE/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    need(json.loads((HERE/'results.json').read_text())==report,'Published values changed')
    for k in ('first_five','holdout'):
        print(k,report[k])


if __name__=='__main__':
    test()
