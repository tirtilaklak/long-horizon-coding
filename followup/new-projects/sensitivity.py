"""Exploratory sensitivity after reviewing the baseline disagreements."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from analyze import ROOT, MODES, validate, valid_digest, as_csv
from scan_v2 import load_cache, roster
from snapshots import read_csv
from reduce import validate as raw_outcomes


def disagreement_ids(cache):
    out=[]
    groups=roster()
    for (task,d),(other,e) in zip(load_cache(cache/'TDD','TDD'),load_cache(cache/'RDD','RDD'),strict=True):
        validate(task==other,'Different task order')
        if groups[task]!='new':
            continue
        for stage in ('Iter_00','target'):
            l=d['stages'].get(stage,{})
            r=e['stages'].get(stage,{})
            if not l.get('files') or l['files']!=r.get('files'):
                continue
            try:
                a,b=raw_outcomes(l.get('report')),raw_outcomes(r.get('report'))
            except ValueError:
                continue
            if a.keys()!=b.keys():
                continue
            names=[n for n in a if {a[n],b[n]}=={'P','F'}]
            for n in sorted(names,key=lambda n:sha256(n.encode()).digest()):
                out.append(dict(task=task,stage=stage,id_sha256=sha256(n.encode()).hexdigest(),TDD=a[n],RDD=b[n]))
    return as_csv(out,['task','stage','id_sha256','TDD','RDD'])


def sensitivity(results):
    pairs=[q for q in read_csv(results/'endpoints.csv') if q['cohort']=='new']
    ids=read_csv(results/'discordant_ids.csv')
    selected=set()
    for row in ids:
        key=(row['task'],row['stage'],row['id_sha256'])
        validate(key not in selected and valid_digest(key[-1]) and {row['TDD'],row['RDD']}=={'P','F'},
                 'Incorrect disagreement ID')
        selected.add(key)
    good={k:set() for k in ('Iter_00','target')}
    for r in pairs:
        diffs=[x for x in ids if x['task']==r['task'] and x['stage']==r['stage']]
        validate(r['first_disagreement_sha256']==min((x['id_sha256'] for x in diffs),default=''),
                 'First disagreement mismatch')
        validate(sum(x['TDD']=='P' for x in diffs)==int(r['TDD_pass_RDD_fail'] or 0)
                 and sum(x['TDD']=='F' for x in diffs)==int(r['TDD_fail_RDD_pass'] or 0),
                 'Different disagreement counts')
        if r['status']=='distinct' and not diffs:
            good[r['stage']].add(r['task'])
    validate(all(any(r['task']==x['task'] and r['stage']==x['stage'] for r in pairs) for x in ids),
             'Out-of-cohort disagreement')
    stable=good['Iter_00']&good['target']
    runs=read_csv(results/'runs.csv')
    events=read_csv(results/'events.csv')
    out={'comparable_both_without_disagreement':len(stable)}
    for mode in MODES:
        projects=[r for r in runs if r['cohort']=='new' and r['mode']==mode and r['status']=='eligible']
        subset=[r for r in projects if r['task'] in stable]
        hits=[r for r in events if r['cohort']=='new' and r['mode']==mode]
        removed=[r for r in hits if (r['task'],'Iter_00',r['id_sha256']) in selected]
        out[mode]=dict(eligible=len(projects),stable_eligible=len(subset),
                       stable_affected=sum(int(r['affected']) for r in subset),
                       baseline_discordant_events=len(removed),
                       baseline_discordant_ids=len({(e['task'],e['id_sha256']) for e in removed}),
                       other_events=len(hits)-len(removed),
                       other_affected=len({e['task'] for e in hits if e not in removed}))
    return out


def replay(results,cache=None,write=False):
    def check(name,data):
        if write:
            with (results/name).open('xb') as dst:
                dst.write(data)
        else:
            validate(data==(results/name).read_bytes(),'Different '+name)
    if cache:
        check('discordant_ids.csv',disagreement_ids(cache))
    result=sensitivity(results)
    check('sensitivity.json',(json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--results',type=Path,default=ROOT/'results')
    parser.add_argument('--cache',type=Path)
    args=parser.parse_args()
    print(replay(args.results,args.cache,args.write))
