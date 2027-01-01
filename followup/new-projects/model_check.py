"""Build masked prompts or score raw, isolated model replies against the frozen edit rules."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import json
from math import comb
from pathlib import Path

from analyze import MODES, ROOT, decisions, fraction, policy, validate
from scan_v2 import check_freeze

MODEL_FREEZE = 'ae61ff8c89ba92fbb0df88487450048f1d07f8f664f271ab8b22a17d4bd0ec77'


def check_design():
    check_freeze()
    raw=(ROOT/'model-freeze.sha256').read_bytes()
    validate(sha256(raw).hexdigest()==MODEL_FREEZE,'Changed model design manifest')
    for line in raw.decode().splitlines():
        digest,name=line.split('  ')
        validate(sha256((ROOT/name).read_bytes()).hexdigest()==digest,'Changed '+name)


def prompt_template():
    return next(s[2:] for s in (ROOT/'model-plan.md').read_text().splitlines() if s.startswith('> '))


def build(rows, mode):
    seq=defaultdict(list)
    seen=set()
    for row in rows:
        identity=(row['mode'],row['task'])
        validate(identity not in seen,'Repeated history')
        seen.add(identity)
        validate(row['status'] in ('eligible','fall','unavailable'),'Unknown eligibility')
        if row['status']!='eligible':
            validate(row['affected']==row['events']==row['positive_steps']=='','Excluded history carries a label')
            continue
        validate(row['affected'] in ('0','1') and row['events'].isdigit(),'Missing test outcome')
        pos=list(map(int,row['positive_steps'].split()))
        validate(pos==sorted(set(pos)) and all(1<=i<=int(row['attempts']) for i in pos),'Invalid step list')
        validate(bool(int(row['affected']))==bool(pos)==bool(int(row['events']))
                 and len(pos)<=int(row['events']), 'Inconsistent outcome')
        validate(int(row['missing'])==0,'Incomplete history')
        if (row['mode']==mode and row['cohort']=='new' and row['status']=='eligible'
                and int(row['attempts'])>=2):
            counts=list(map(int,row['counts'].split()))
            validate(len(counts)-1==int(row['attempts']) and counts==sorted(counts),'Bad sequence')
            seq[row['counts']].append(row)
    public, key = {},{}
    for i,counts in enumerate(sorted(seq,key=lambda x: sha256(x.encode()).digest()),1):
        code=f'C{i:03}'
        public[code]=list(map(int,counts.split()))
        key[code]=seq[counts]
    contents=(prompt_template()+'\n'+json.dumps(public,separators=(',',':'))+'\n').encode()
    return contents,dict(mode=mode,sha256=sha256(contents).hexdigest(),cases=key)


class ObjectPairs(list):
    """Preserve duplicate keys. A JSON array is not an answer object."""


def refuse_constant(_):
    raise ValueError('Invalid JSON number')


def parse(data):
    try:
        rows=json.loads(data.decode('utf-8'),object_pairs_hook=ObjectPairs,parse_constant=refuse_constant)
    except (ValueError,RecursionError):
        return None
    if not isinstance(rows,ObjectPairs):
        return None
    answers=defaultdict(list)
    for case,value in rows:
        answers[case].append(value)
    return answers


def binomial_p(a,b):
    n=a+b
    return min(1., 2*sum(comb(n,j) for j in range(min(a,b)+1))/2**n)


def grade(key,reply):
    answers=parse(reply)
    malformed=answers is None
    answers=answers or {}
    invalid={}
    scored=[]
    all_rows=[]
    cases=key['cases']
    for code,rows in cases.items():
        supplied=answers.get(code,[])
        if malformed:
            invalid[code]='malformed'
        elif not supplied:
            invalid[code]='missing'
        elif len(supplied)!=1:
            invalid[code]='duplicate'
        elif type(supplied[0]) is not int:
            invalid[code]='noninteger'
        elif not 1<=supplied[0]<=int(rows[0]['attempts']):
            invalid[code]='out_of_range'
        choice=None if code in invalid else supplied[0]
        for row in rows:
            all_rows.append(row)
            positive=set(map(int,row['positive_steps'].split()))
            scored.append(dict(case=code,task=row['task'],choice=choice,affected=bool(positive),
                               model=choice in positive,first=1 in positive))
    n=len(scored)
    x=sum(r['model'] for r in scored)
    affected=sum(r['affected'] for r in scored)
    a=sum(r['model'] and not r['first'] for r in scored)
    b=sum(r['first'] and not r['model'] for r in scored)
    return dict(mode=key['mode'],prompt_sha256=key['sha256'],reply_sha256=sha256(reply).hexdigest(),
                malformed=malformed,extra_choices=sum(len(v) for k,v in answers.items() if k not in cases),
                invalid_cases=invalid,cases=len(cases),projects=n,affected=affected,model_hits=x,
                hits_per_project=fraction(x,n),hits_per_affected=fraction(x,affected),
                model_only=a,first_only=b,both=x-a,neither=n-x-b,
                exact_two_sided_p=binomial_p(a,b) if n and len(cases)==n else None,
                controls=policy(all_rows),scored=scored)


def pretty(obj):
    return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()


def packets(rows_path,destination):
    with rows_path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    destination.mkdir(mode=0o700)
    (destination/'questions').mkdir()
    (destination/'keys').mkdir(mode=0o700)
    for mode in MODES:
        prompt,key=build(rows,mode)
        (destination/'questions'/f'{mode}.txt').write_bytes(prompt)
        (destination/'keys'/f'{mode}.json').write_bytes(pretty(key))
        print(mode,len(key['cases']),'arrays',len(prompt),'bytes',key['sha256'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='action',required=True)
    prepare=subs.add_parser('prepare')
    prepare.add_argument('destination',type=Path)
    prepare.add_argument('--runs',type=Path,default=ROOT/'results/runs.csv')
    score=subs.add_parser('score')
    score.add_argument('key',type=Path)
    score.add_argument('reply',type=Path)
    score.add_argument('--runs',type=Path,default=ROOT/'results/runs.csv')
    args=parser.parse_args()
    check_design()
    if args.action=='prepare':
        packets(args.runs,args.destination)
    else:
        key=json.loads(args.key.read_bytes())
        validate(key['mode'] in MODES,'Bad mode')
        with args.runs.open(newline='') as f:
            expected=build(list(csv.DictReader(f)),key['mode'])[1]
        validate(key==expected,'Key does not match the fixed task ledger')
        print(pretty(grade(key,args.reply.read_bytes())).decode(),end='')


if __name__=='__main__':
    main()
