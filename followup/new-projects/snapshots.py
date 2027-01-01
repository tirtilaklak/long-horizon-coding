"""Exploratory controls for repeated Python snapshots at endpoints and adjacent edits."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

from scan_v2 import ROOT,load_cache,roster
from reduce import validate as raw_outcomes, fingerprint
from analyze import COHORTS, MODES, as_csv, validate, valid_digest

ENDPOINTS=('Iter_00','target')
FIELDS=('task cohort stage status TDD_report RDD_report TDD_python RDD_python TDD_nfiles RDD_nfiles '
        'roster_size both_pass both_fail TDD_pass_RDD_fail TDD_fail_RDD_pass other '
        'first_disagreement_sha256').split()
ADJ_FIELDS=('mode task cohort edit python_before python_after py_files_before py_files_after '
            'matching strict').split()
PLAN_HASH='0f6cb1b5131b3b91679a7d66702b9b3b03fdfb384f42ad7458844eda142665c3'


def check_plan():
    data=(ROOT/'snapshot-freeze.sha256').read_bytes()
    validate(sha256(data).hexdigest()==PLAN_HASH,'Snapshot protocol fingerprint')
    for line in data.decode().splitlines():
        digest,name=line.split('  ')
        validate(sha256((ROOT/name).read_bytes()).hexdigest()==digest,'Changed '+name)


def compare_state(task,cohort,stage,left,right):
    row=dict(task=task,cohort=cohort,stage=stage,status='invalid')
    for mode,src in zip(MODES,[left,right]):
        row[mode+'_report']=src.get('report_sha256','')
        row[mode+'_python']=fingerprint(src.get('files',{}))
        row[mode+'_nfiles']=len(src.get('files',{}))
    try:
        a=raw_outcomes(left.get('report'))
        b=raw_outcomes(right.get('report'))
    except ValueError:
        return row
    if not left['files'] or left['files']!=right['files']:
        row['status']='files'
    elif a.keys()!=b.keys():
        row['status']='roster'
    else:
        row['status']='same_report' if row['TDD_report']==row['RDD_report'] else 'distinct'
        counts=Counter((a[n],b[n]) for n in a)
        pp,ff,pf,fp=(counts[k] for k in [('P','P'),('F','F'),('P','F'),('F','P')])
        row.update(roster_size=len(a),both_pass=pp,both_fail=ff,TDD_pass_RDD_fail=pf,TDD_fail_RDD_pass=fp,
                   other=len(a)-pp-ff-pf-fp)
        if pf+fp:
            row['first_disagreement_sha256']=min(sha256(n.encode()).hexdigest() for n in a
                                                 if {a[n],b[n]}=={'P','F'})
    return row


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def source(cache,results):
    scheduled=roster()
    modes=[load_cache(cache/m,m) for m in MODES]
    ledger={(s['mode'],s['task'],int(s['edit'])):int(s['strict']) for s in read_csv(results/'steps.csv')}
    ends,adjacent=[],[]
    for ((task,tdd),(other,rdd)) in zip(*modes,strict=True):
        validate(task==other,'Different task order')
        cohort=scheduled[task]
        for label in ENDPOINTS:
            ends.append(compare_state(task,cohort,label,tdd['stages'].get(label,{}),rdd['stages'].get(label,{})))
        for mode,data in zip(MODES,(tdd,rdd)):
            for i in range(1,21):
                k=(mode,task,i)
                if k not in ledger:
                    continue
                a=data['stages'][f'Iter_{i-1:02}']['files']
                b=data['stages'][f'Iter_{i:02}']['files']
                adjacent.append(dict(mode=mode,task=task,cohort=cohort,edit=i,python_before=fingerprint(a),
                                     python_after=fingerprint(b),py_files_before=len(a),py_files_after=len(b),
                                     matching=int(bool(a) and a==b),strict=ledger.pop(k)))
    validate(not ledger,'Missing steps')
    return as_csv(ends,FIELDS),as_csv(adjacent,ADJ_FIELDS)


def summarize_endpoints(rows):
    totals=Counter()
    for r in rows:
        status=r['status']
        validate(status in {'invalid','roster','files','same_report','distinct'},'Bad endpoint status')
        totals[status]+=1
        if status in {'invalid','roster','files'}:
            continue
        validate(all(valid_digest(r[m+'_'+k]) for m in MODES for k in ('report','python')),'Bad control hash')
        validate(r['TDD_python']==r['RDD_python'] and int(r['TDD_nfiles'])==int(r['RDD_nfiles'])>0,'Bad files')
        validate((r['TDD_report']==r['RDD_report'])==(status=='same_report'),'Bad report match')
        a,b,c,d,other=(int(r[k]) for k in ('both_pass','both_fail','TDD_pass_RDD_fail','TDD_fail_RDD_pass','other'))
        validate(min(a,b,c,d,other)>=0 and a+b+c+d+other==int(r['roster_size']),'Bad row partition')
        validate(valid_digest(r['first_disagreement_sha256'])==bool(c+d),'Missing or unexpected disagreement')
        if status=='same_report':
            validate(c+d==0,'One report cannot disagree with itself')
            continue
        totals['pairs_with_disagreement']+=int(c+d>0)
        totals['comparable_calls']+=a+b+c+d
        totals['other']+=other
        totals['TDD_pass_RDD_fail']+=c
        totals['TDD_fail_RDD_pass']+=d
    return {k:totals[k] for k in ('invalid','files','roster','same_report','distinct','pairs_with_disagreement',
            'comparable_calls','other','TDD_pass_RDD_fail','TDD_fail_RDD_pass')}


def summarize_edits(rows):
    result=dict(eligible=len({r['task'] for r in rows}),steps=len(rows))
    for k,v in [('same',1),('different',0)]:
        sub=[r for r in rows if int(r['matching'])==v]
        positive=[r for r in sub if int(r['strict'])>0]
        result[k]=dict(projects=len({r['task'] for r in sub}),steps=len(sub),
                       affected=len({r['task'] for r in positive}),positive_steps=len(positive),
                       events=sum(int(r['strict']) for r in positive))
    return result


def verify(results):
    scheduled=roster()
    ends=read_csv(results/'endpoints.csv')
    edits=read_csv(results/'python_edits.csv')
    steps=read_csv(results/'steps.csv')
    validate(len(ends)==2*len(scheduled) and
             {(r['task'],r['cohort'],r['stage']) for r in ends}==
             {(t,c,s) for t,c in scheduled.items() for s in ENDPOINTS},'Incomplete endpoint roster')
    def sig(r):
        return r['mode'],r['cohort'],r['task'],r['edit'],r['strict']
    validate(sorted(map(sig,edits))==sorted(map(sig,steps)),'Step mismatch')
    for r in edits:
        validate(min(int(r['py_files_before']),int(r['py_files_after']))>0,'Missing snapshot')
        validate(valid_digest(r['python_before']) and valid_digest(r['python_after']),'Bad snapshot digest')
        validate(int(r['matching'])==int(r['python_before']==r['python_after']),'Wrong snapshot comparison')
    summary={}
    for group in COHORTS:
        summary[group]={s:summarize_endpoints([r for r in ends if r['cohort']==group and r['stage']==s])
                        for s in ENDPOINTS}
        summary[group].update({m:summarize_edits([r for r in edits if r['cohort']==group and r['mode']==m])
                               for m in MODES})
    return (json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path,help='reconstruct from a private scanner cache')
    p.add_argument('--results',type=Path,default=ROOT/'results')
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    check_plan()
    def save(name,data):
        dest=args.results/name
        if args.write:
            with dest.open('xb') as f:
                f.write(data)
        else:
            validate(data==dest.read_bytes(),'Different '+name)
    if args.cache:
        ends,edits=source(args.cache,args.results)
        save('endpoints.csv',ends)
        save('python_edits.csv',edits)
    summary=verify(args.results)
    save('snapshots.json',summary)
    print('Verified snapshot comparisons for both project groups.')


if __name__=='__main__':
    main()
