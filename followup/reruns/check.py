"""Check published rows offline, or independently derive them from private receipts."""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import re
import tempfile
import isolate
import runner
from compare import csv_bytes,json_bytes
from snapshots import CASES,read_cases
from stream import HERE,sha,compact


def require(condition,description):
    if not condition:
        raise ValueError(description)


def schedules(cases):
    return {'rerun':runner.schedule(cases),'diagnostic':isolate.schedule()}


def collect(work,primary):
    cases=read_cases(work/'cache')
    plans=schedules(cases)
    rows=[]
    runtimes={}
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        alternatives=isolate.build(cases,work,Path(tmp))
        for phase,folder in [('rerun',work/primary),('diagnostic',work/'isolate')]:
            jobs=plans[phase]
            require(json.loads((folder/'jobs.json').read_bytes())==jobs,'Changed schedule')
            meta=json.loads((folder/'runtime.json').read_bytes())
            runtimes[phase]=meta
            require(len(list(folder.glob('[0-9]*.json')))==len(jobs),'Wrong job count')
            for i,job in enumerate(jobs,1):
                base=folder/f'{i:02}'
                raw=base.with_suffix('.json').read_bytes()
                r=json.loads(raw)
                stdout=base.with_suffix('.out').read_bytes()
                stderr=base.with_suffix('.err').read_bytes()
                require(r['stdout']==sha(stdout) and r['stderr']==sha(stderr),
                        'Report stream changed')
                require(r['record']==json.loads(stdout) and r['exitcode']==0,'Guest output')
                require(all(r[k]==v for k,v in job.items()),'Mislabeled job')
                require(r['runtime']==sha(compact(meta)),'Runtime mismatch')
                task=r['task']
                state=(cases[task]['states'][r['stage']] if phase=='rerun' else
                       alternatives[task,r['mask']])
                require(r['source']==state['tree'],'Wrong source tree')
                rec=r['record']
                require(rec['tests']==1 and rec['method']==CASES[task][1],'Wrong test')
                require((rec['result'],rec['phase']) in
                        [('pass','complete'),('fail','body')],'Incomplete test')
                rows.append(dict(experiment=phase,slot=i,task=task,arm=r.get('arm',''),
                    role=r.get('role',''),stage=r.get('stage',''),mask=r.get('mask',''),
                    repetition=r['repetition'],result=rec['result'],error=rec['error'],
                    source=r['source'],instance=r['instance'],receipt_sha256=sha(raw),
                    report_sha256=sha(stdout),runtime_sha256=r['runtime']))
    return cases,runtimes,rows


def verify(cases,meta,rows):
    require(set(cases)==set(CASES),'Task list')
    for task,case in cases.items():
        ranks=case['control_ranks']
        if ranks:
            chosen=min(ranks,key=ranks.get)
            require(all(sha(f'20261230|{task}|{s}'.encode())==h for s,h in ranks.items()),
                    'Random ranks')
            require(chosen==f"Iter_{case['picks']['control']:02}",'Control selection')
        else:
            require('control' not in case['picks'],'Unexpected control')
        require(case['picks']['flagged']==CASES[task][0],'Flagged edit')
    plans=schedules(cases)
    seen=set()
    receipts=set()
    groups=defaultdict(Counter)
    variants={}
    require(len(rows)==sum(map(len,plans.values())),'Missing or extra executions')
    for phase,plan in plans.items():
        runtime=meta[phase]
        required=dict(guest_script=sha((HERE/'guest.py').read_bytes()),
                      runner=sha((HERE/'runner.py').read_bytes()),engine=runner.ENGINE,
                      wasm=runner.WASM,library_archive=runner.PY_ARCHIVE,probe='passed',
                      options=runner.OPTIONS,profile=runner.PROFILE)
        if phase=='diagnostic':
            required['isolation_script']=sha((HERE/'isolate.py').read_bytes())
        require(all(runtime[k]==v for k,v in required.items()),'Runtime change')
        trials=[r for r in rows if r['experiment']==phase]
        require(len(trials)==len(plan),'Schedule size')
        for i,(r,job) in enumerate(zip(trials,plan),1):
            require(int(r['slot'])==i and all(str(r[k])==str(v)
                    for k,v in job.items() if k!='order'),'Unexpected job order')
            require(r['runtime_sha256']==sha(compact(runtime)),'Different runtime')
            for k in ('source','receipt_sha256','report_sha256'):
                require(re.fullmatch('[0-9a-f]{64}',r[k]),'Digest format')
            require(re.fullmatch('[0-9a-f]{32}',r['instance']) and
                    r['instance'] not in seen and r['receipt_sha256'] not in receipts,
                    'Repeated run or receipt')
            seen.add(r['instance'])
            receipts.add(r['receipt_sha256'])
            task=r['task']
            c=cases[task]
            method=CASES[task][1]
            require((r['result'],r['error']) in (('pass',''),('fail','AssertionError'),
                    ('fail','ParseError')),'Unexpected test outcome')
            if phase=='rerun':
                require(r['source']==c['states'][r['stage']]['tree'],'Unexpected tree')
                key='/'.join((method,r['arm'],r['role']))
            else:
                mask=r['mask']
                if set(mask) in ({'0'},{'1'}):
                    stage=f"Iter_{CASES[task][0]+int(mask[0]):02}"
                    require(r['source']==c['states'][stage]['tree'],'Diagnostic endpoint')
                key=method+'/'+mask
                require(variants.setdefault(key,r['source'])==r['source'],'Variant changed')
            groups[key][r['error'] or 'pass']+=1
    require(all(sum(counts.values())==5 for counts in groups.values()),'Repetition count')
    require(len(variants)==len(set(variants.values()))==12,'Missing variant')
    return {k:dict(v) for k,v in sorted(groups.items())}


def offline():
    cases=json.loads((HERE/'cases.json').read_bytes())
    runtime=json.loads((HERE/'runtime.json').read_bytes())
    with (HERE/'runs.csv').open() as f:
        rows=list(csv.DictReader(f))
    result=verify(cases,runtime,rows)
    require(json.loads((HERE/'outcomes.json').read_bytes())==result,'Result mismatch')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path)
    p.add_argument('--primary',default='reruns')
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    if args.work:
        cases,meta,rows=collect(args.work,args.primary)
        outcomes=verify(cases,meta,rows)
        if args.write:
            for name,data in [('cases.json',json_bytes(cases)),('runtime.json',json_bytes(meta)),
                              ('runs.csv',csv_bytes(rows)),('outcomes.json',json_bytes(outcomes))]:
                (HERE/name).write_bytes(data)
        require(cases==json.loads((HERE/'cases.json').read_bytes()),'Selection differs')
        require(outcomes==offline(),'Rerun outcomes differ from this release')
    else:
        offline()
    print('Verified 45 scheduled rerun results and 60 diagnostic results')
