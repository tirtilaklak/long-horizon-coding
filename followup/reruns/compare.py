"""Preregistered locally, exploratory comparison. The next step can change the code."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
from statistics import median
from snapshots import clean,stage
from stream import HERE,check_cache,compact,eligible,sha,sources

BAKE='ebodshojaei__bake'
ORIGINAL='ba125205dffb13c5f2def653638af70a424541c68d78641f0bc8bf03300108d3'
SEED=20261230


def validate(r):
    calls=r['tests']
    summary=r['summary']
    counts=Counter({'P':'passed','F':'failed'}.get(v,v) for v in calls.values())
    reported=Counter({k:v for k,v in summary.items() if k not in ('total','collected','deselected')})
    if (not calls or any(not n.strip() for n in calls) or
        any(type(v)!=int or v<0 for v in summary.values()) or
        r['exitcode'] not in (0,1) or type(r['exitcode'])!=int or
        counts!=reported or counts!=r['counts'] or summary['total']!=len(calls) or
        summary.get('collected',len(calls))!=len(calls)+summary.get('deselected',0)):
        raise ValueError('Invalid report')
    return {n for n,v in calls.items() if v in ('P','passed')}


def steps(task,model,d,stats):
    stats['histories']+=1
    if not eligible(d['log']):
        stats['missing' if any(r['gap']<0 for r in d['log']) else 'falling']+=1
        return []
    stats['eligible']+=1
    t=d['target']
    target=validate(t)
    reports=[d[stage(i)] for i in range(len(d['log']))]
    for log,r in zip(d['log'],reports):
        if log['pytest']!=r['summary'] or log['gap']!=len(target-validate(r)):
            raise ValueError('Log/report mismatch')
        stats['iteration_reports']+=1
        stats['nonempty_environment']+=int(r['environment'])
        stats['other_entries_present']+=int(bool(r['other']))
        stats['missing_or_inconsistent_command']+=int(
            not r.get('command') or r.get('status')!=r['exitcode'])
    out=[]
    for i,(a,b) in enumerate(zip(reports,reports[1:])):
        x,y=a['tests'],b['tests']
        stats['transitions']+=1
        roster=x.keys()==y.keys()
        prior={}
        if roster:
            for n,status in x.items():
                path=n.split('::',1)[0]
                h=a['files'].get(path)
                if (status=='P' and t['tests'].get(n)=='P' and h and
                    h==b['files'].get(path)==t['files'].get(path)):
                    if path.endswith('.py'):
                        prior[n]=h
                    elif y[n]=='F':
                        stats['additional_nonpython_losses']+=1
        lost={n:h for n,h in prior.items() if y[n]=='F'}
        control=clean(x,y)
        stats['clean']+=control
        stats['loss_edits']+=int(bool(lost))
        stats['lost_tests']+=len(lost)
        out.append(dict(task=task,model=model,i=i,a=a,b=b,lost=lost,prior=prior,
                        clean=control,next=reports[i+2] if i+2<len(reports) else None))
    stats['affected']+=int(any(s['lost'] for s in out))
    return out


def call(r,n,h):
    if not r or r['files'].get(n.split('::',1)[0])!=h:
        return '?'
    status=r['tests'].get(n)
    return status if status in ('P','F') else '?'


def any_failure(s):
    statuses={call(s['next'],n,h) for n,h in s['prior'].items()}
    return 'F' if 'F' in statuses else ('P' if statuses=={'P'} else '?')


def options(a,n,h,items):
    if a['next'] is None:
        return []
    return [b for b in items if b['clean'] and b['next'] is not None and
            b['prior'].get(n)==h and
            (a['model']!=b['model'] or abs(a['i']-b['i'])>=3)]


def compare_states(a,b):
    return bool(a['nfiles'] and b['nfiles'] and a['tree']==b['tree'] and
                a.get('command') and a['command']==b.get('command') and
                a['exitcode']==a.get('status') and b['exitcode']==b.get('status') and
                a['report']!=b['report'])


def repeated(task,items):
    for a in items:
        if not a['lost']:
            continue
        for n,h in sorted(a['lost'].items()):
            for b in items:
                if a is b:
                    continue
                before=compare_states(a['a'],b['a'])
                after=compare_states(a['b'],b['b'])
                if before or after:
                    yield dict(task=task,model=a['model'],i=a['i'],test=sha(n.encode()),
                               other_model=b['model'],other_i=b['i'],
                               before=call(b['a'],n,h) if before else '-',
                               after=call(b['b'],n,h) if after else '-',
                               distinct_four=int(len({s[k]['report'] for s in (a,b)
                                                     for k in ('a','b')})==4))


def collect(cache,specs,original):
    stats=Counter()
    witnesses=[]
    rows=[]
    repeats=[]
    models=[s['name'].removesuffix('.tar.zst') for s in specs]
    for spec in specs:
        check_cache(spec,cache)
    tasks=sorted(p.name.removesuffix('.json.gz') for p in (cache/models[0]).glob('*.json.gz'))
    for task in tasks:
        items=[]
        for model in models:
            with gzip.open(cache/model/(task+'.json.gz')) as f:
                items.extend(steps(task,model,json.load(f),stats))
        repeats.extend(repeated(task,items))
        for a in items:
            if not a['lost']:
                continue
            usable=False
            for n,h in sorted(a['lost'].items()):
                digest=sha(n.encode())
                witnesses.append([task,a['model'],stage(a['i']),stage(a['i']+1),digest,h])
                controls=options(a,n,h,items)
                if not controls:
                    stats['no_later_step' if a['next'] is None else 'no_match']+=1
                else:
                    stats['matchable_tests']+=1
                    usable=True
                for b in controls:
                    rows.append(dict(task=task,model=a['model'],i=a['i'],test=digest,file=h,
                                     control_model=b['model'],control_i=b['i'],
                                     test_loss=call(a['next'],n,h),test_clean=call(b['next'],n,h),
                                     any_loss=any_failure(a),any_clean=any_failure(b)))
            stats['matchable_edits']+=int(usable)
    witness_hash=sha(compact(sorted(witnesses)))
    if original and witness_hash!=ORIGINAL:
        raise ValueError('Original loss ledger differs')
    stats['eligible_combinations']=len(rows)
    stats['witness_sha256']=witness_hash
    stats['repeated_before']=sum(r['before']!='-' for r in repeats)
    stats['repeated_after']=sum(r['after']!='-' for r in repeats)
    stats['repeated_both']=sum(r['before']!='-' and r['after']!='-' and
                               r['distinct_four'] for r in repeats)
    stats['other_after_outcomes']=dict(Counter(r['after'] for r in repeats if r['after']!='-'))
    return rows,repeats,dict(stats)


def group(rows):
    groups={}
    for r in rows:
        repo='__'.join(r['task'].split('__')[:2])
        edit=(r['task'],r['model'],r['i'])
        control=(r['control_model'],r['control_i'])
        tests=groups.setdefault(repo,{}).setdefault(edit,{})
        eligible_controls=tests.setdefault(r['test'],{})
        if control in eligible_controls:
            raise ValueError('Repeated pair')
        eligible_controls[control]=r
    return groups


def draw(groups,seed):
    out=[]
    for repo,edits in sorted(groups.items()):
        def pick(mapping,*ids):
            return min(mapping,key=lambda k:sha(compact([seed,repo,*ids,k])))
        edit=pick(edits)
        tests=edits[edit]
        test=pick(tests,edit)
        controls=tests[test]
        control=pick(controls,edit,test)
        out.append(controls[control])
    return out


def stats(rows,prefix):
    x=prefix+'_loss'
    y=prefix+'_clean'
    n=len(rows)
    pairs=Counter(r[x]+r[y] for r in rows)
    fail=sum(r[x]=='F' for r in rows)
    clean_fail=sum(r[y]=='F' for r in rows)
    lo=fail-clean_fail-sum(r[y]=='?' for r in rows)
    hi=fail-clean_fail+sum(r[x]=='?' for r in rows)
    return dict(n=n,flagged_failures=fail,control_failures=clean_fail,
                outcomes=dict(pairs),difference_lo=lo,difference_hi=hi,
                percentage_point_range=[round(100*k/n,2) for k in (lo,hi)] if n else [])


def summarize(rows):
    groups=group(rows)
    out={}
    first=draw(groups,SEED)
    for scope,current in [('all',groups),('without_bake',{k:v for k,v in groups.items()
                                                           if k!=BAKE})]:
        sample=[draw(current,seed) for seed in range(SEED,SEED+1000)]
        out[scope]={}
        for key in ('test','any'):
            sets=[stats(draws,key) for draws in sample]
            summary=sets[0]
            for column in ('difference_lo','difference_hi','flagged_failures','control_failures'):
                values=[s[column] for s in sets]
                summary[column+'_min_median_max']=[min(values),median(values),max(values)]
            summary['draws_definitely_positive']=sum(s['difference_lo']>0 for s in sets)
            summary['draws_definitely_negative']=sum(s['difference_hi']<0 for s in sets)
            out[scope][key]=summary
    return first,out


def csv_bytes(rows):
    f=io.StringIO(newline='')
    if rows:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return f.getvalue().encode()


def json_bytes(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()


def main(cache,write):
    selected=[]
    results={}
    for pool,specs in [('original',sources()[:5]),('deepseek',sources()[5:])]:
        rows,repeats,summary=collect(cache,specs,pool=='original')
        first,sensitivity=summarize(rows)
        selected.extend(dict(pool=pool,**r) for r in first)
        results[pool]=dict(summary=summary,sampling=sensitivity,
                           candidate_table_sha256=sha(csv_bytes(rows)),
                           repeated_states_sha256=sha(csv_bytes(repeats)))
    for file,data in [('archive.json',json_bytes(results)),('draw.csv',csv_bytes(selected))]:
        if write:
            (HERE/file).write_bytes(data)
        elif (HERE/file).read_bytes()!=data:
            raise ValueError('Changed output '+file)
    print('Checked',len(selected),'selected pairs')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    main(args.cache,args.write)
