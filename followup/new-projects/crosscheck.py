"""Second implementation over the private cache using full IDs and set operations.

No use of the anonymous cards, reducer, analyzer, or original paper's checker.
The scanner and bytes are shared. This is a software cross-check by the same author.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path

from scan_v2 import load_cache, roster, ROOT


def require(condition):
    if not condition:
        raise ValueError('Comparison failed')


class State:
    def __init__(self, state):
        self.files=state['files']
        self.tree={k:v for k,v in self.files.items() if k.startswith('tests/')}
        r=state['report']
        require(type(r['exitcode']) is int and r['exitcode'] in [0,1])
        self.summary=r['summary']
        allowed = set("passed failed skipped error xfailed xpassed rerun retried unknown total collected deselected".split())
        require(isinstance(self.summary, dict) and set(self.summary) <= allowed)
        require(all(type(v) is int and v>=0 for v in self.summary.values()))
        require(len(r['tests'])==self.summary['total']>0)
        if 'collected' in self.summary:
            require(self.summary['collected']-self.summary.get('deselected',0)==len(r['tests']))
        counts=Counter(row[1] for row in r['tests'])
        for name in (counts.keys() | self.summary.keys())-{'collected','deselected','total'}:
            require(counts[name]==self.summary.get(name,0))
        self.ids={row[0] for row in r['tests']}
        require(len(self.ids)==len(r['tests']) and all(n.strip() for n in self.ids))
        self.raw={n for n,status,*_ in r['tests'] if status=='passed'}
        self.p={n for n,*phases in r['tests'] if phases==['passed','passed','passed','passed']}
        self.f={n for n,*phases in r['tests'] if phases==['failed','passed','failed','passed']}

    def source(self,name):
        return self.files.get(name.split('::',1)[0])


def classify(data):
    log=data['log'][:21]
    require(len(log)>=2)
    for row in log:
        require(type(row['gap']) is int and row['gap']>=0)
    stages=data['stages']
    reference=State(stages['target'])
    names=['Iter_%02d'%i for i in range(len(log))]
    if len(log)==len(data['log']):
        require(set(stages)=={'target',*names})
    states=[State(stages[n]) for n in names]
    for r,s in zip(log,states,strict=True):
        require(r['pytest']==s.summary)
        require(r['gap']==len(reference.raw-s.raw))
    base=len(states[0].raw)
    cap=base+len(reference.raw-states[0].raw)
    counts=[min(cap,len(s.raw)) for s in states]
    return counts,states,reference


def ref_events(states,ref):
    found=set()
    for i in range(1,len(states)):
        old=states[i-1]
        new=states[i]
        if old.ids!=new.ids:
            continue
        candidates=(old.p & new.f) & ref.p
        for name in candidates:
            source=ref.source(name)
            if source and old.source(name)==source and new.source(name)==source:
                found.add((i,sha256(name.encode()).hexdigest(),source))
    return found


def compare(cache,runs,events):
    counts=Counter()
    groups=roster()
    expected={(mode,t) for mode in ('TDD','RDD') for t in groups}
    require(len(runs)==len(expected))
    index={(r['mode'],r['task']):r for r in runs}
    require(set(index)==expected)
    observed=set()
    for mode in ('TDD','RDD'):
        for task,data in load_cache(cache/mode,mode):
            row=index[mode,task]
            require(row['cohort']==groups[task])
            try:
                passes,states,ref=classify(data)
            except (KeyError,ValueError,AttributeError,TypeError):
                require(row['status']=='unavailable' and row['affected']=='')
                counts['unavailable']+=1
                continue
            require(list(map(int,row['counts'].split()))==passes)
            if passes!=sorted(passes):
                require(row['status']=='fall' and row['affected']=='')
                counts['fall']+=1
                continue
            counts['eligible']+=1
            found=ref_events(states,ref)
            require(row['status']=='eligible' and int(row['events'])==len(found))
            require(int(row['affected'])==int(bool(found)))
            require(set(map(int,row['positive_steps'].split()))=={e[0] for e in found})
            require(int(row['reference_path'])==int(all(
                s.ids==ref.ids and s.tree==ref.tree for s in states)))
            raw=[len(s.raw) for s in states]
            require(int(row['raw_rising'])==int(raw==sorted(set(raw))))
            observed.update((mode,task,*e) for e in found)
    reported={(e['mode'],e['task'],int(e['edit']),e['id_sha256'],e['file_sha256']) for e in events}
    require(len(reported)==len(events) and reported==observed)
    counts['events']=len(observed)
    return dict(counts)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('cache',type=Path)
    args.add_argument('--results',type=Path,default=ROOT/'results')
    options=args.parse_args()
    with (options.results/'runs.csv').open() as r,(options.results/'events.csv').open() as e:
        print(compare(options.cache,list(csv.DictReader(r)),list(csv.DictReader(e))))
