"""Replay four isolated decisions from the saved numeric replies. No model call."""
import argparse
import csv
import json
from pathlib import Path

from analyze import ROOT,MODES,validate
from model_check import build,check_design,grade,pretty


def exercise(directory,runs_path):
    check_design()
    with runs_path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    results={}
    for mode in MODES:
        prompt,key=build(rows,mode)
        validate(prompt==(directory/(mode+'.txt')).read_bytes(),'Different masked input')
        scores={}
        for model in ('sol','terra'):
            reply=(directory/(mode+'-'+model+'.txt')).read_bytes()
            result=grade(key,reply)
            # Check the hit totals with direct one-based lookups and the raw task roster.
            by_task={r['task']:r for r in rows if r['mode']==mode and r['cohort']=='new'
                     and r['status']=='eligible' and int(r['attempts'])>=2}
            validate(len(result['scored'])==len(by_task),'Unexpected project total')
            found,first,either,affected=0,0,0,0
            for row in result['scored']:
                raw=by_task.pop(row['task'])
                positions=raw['positive_steps'].split()
                pick=str(row['choice'])
                found+=int(pick in positions)
                first+=int('1' in positions)
                either+=int('1' in positions or pick in positions)
                affected+=int(bool(positions))
            validate(not by_task and found==result['model_hits'] and first==result['controls']['first'],
                     'Decision count mismatch')
            validate(affected==result['affected']==result['projects']-result['controls']['nothing_to_find'],
                     'Wrong denominator')
            validate(either-first==result['model_only'] and either-found==result['first_only'],
                     'Mismatched discordant decisions')
            scores[model]=result
        results[mode]=scores
    return results


def replay(base=ROOT,write=False):
    results=exercise(base/'exercise',base/'results/runs.csv')
    expected=pretty(results)
    path=base/'results/review.json'
    if write:
        with path.open('xb') as f:
            f.write(expected)
    else:
        validate(path.read_bytes()==expected,'Different model score table')
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for mode,comparison in replay(write=args.write).items():
        for model,row in comparison.items():
            print(mode,model,row['model_hits'],'hits among',row['affected'],'affected projects in',
                  row['projects'],'histories. First edit found',row['controls']['first'])
