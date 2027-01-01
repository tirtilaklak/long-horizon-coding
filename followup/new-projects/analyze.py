"""Rebuild every table offline from per-project, anonymous test status vectors."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import gzip
from hashlib import sha256
from itertools import pairwise
import io
import json
from math import sqrt
from pathlib import Path
import re

from scan_v2 import check_freeze, roster, ROOT

MODES = ('TDD','RDD')
COHORTS = ('new','overlap')
RUN_FIELDS = ('mode task cohort status reason at log_sha256 attempts missing cap raw_counts gaps counts '
              'raw_rising resolved stable_pairs fixed_roster reference_path events affected positive_steps '
              'stable_pass_sha256').split()
STEP_FIELDS = ('mode task cohort edit raw_before raw_after capped_before capped_after stable_roster '
               'before_tests after_tests passes_retained passes_lost passes_gained old_normal_passes '
               'retained_normal failed_normal other_or_missing strict file_or_target_excluded '
               'roster_excluded before_report_sha256 after_report_sha256').split()
EVENT_FIELDS = ('mode task cohort edit id_sha256 file_sha256 target_report_sha256 raw_before raw_after '
                'capped_before capped_after initial next final').split()
OMIT_FIELDS = 'mode cohort omitted eligible affected'.split()
SUMMARY_COLUMNS = set('passed failed skipped error xfailed xpassed rerun retried unknown total collected deselected'.split())
CODES = dict(zip('pPfFsexXrt?', 'passed passed failed failed skipped error xfailed xpassed rerun retried unknown'.split()))


def validate(condition,message):
    if not condition:
        raise ValueError(message)


def valid_digest(s):
    return isinstance(s,str) and bool(re.fullmatch('[a-f0-9]{64}',s))


def packs(seq):
    return ' '.join(map(str,seq))


def read_cards(filename):
    seen = set()
    meta = roster()
    with gzip.open(filename, 'rt', encoding='utf-8') as src:
        for row in src:
            obj = json.loads(row)
            index = (obj['mode'],obj['task'])
            validate(index not in seen and obj['mode'] in MODES and obj['cohort']==meta[obj['task']], 'Bad identity')
            seen.add(index)
            yield obj
    validate(seen=={(m,t) for m in MODES for t in meta},'Incomplete inventory')


def check_summary(summary,g):
    validate(set(summary) <= SUMMARY_COLUMNS and
             all(type(v) is int and v>=0 for v in summary.values()),'Bad summary')
    cnt = Counter(CODES[c] for c in g if c!='-')
    total = sum(cnt.values())
    validate(total>0 and summary['total']==total,'Row count')
    validate('collected' not in summary or summary['collected']==total+summary.get('deselected',0),'Collection')
    for k in set(CODES.values()):
        validate(summary.get(k,0)==cnt[k], 'Summary count')


def validate_vectors(o):
    n = len(o['log'])+1
    for key in ('glyphs','files','tree','exits','report_sha256','test_tree_size'):
        validate(len(o[key])==n,'Wrong sequence length')
    for val in o['tree']+o['report_sha256']+[o['log_sha256']]:
        validate(valid_digest(val), 'Invalid hash')
    columns = o['file_column']
    nf = len(o['files'][0])
    validate(all(type(i) is int for i in columns) and set(columns)==set(range(nf)), 'File columns')
    for i,g in enumerate(o['glyphs']):
        validate(len(g)==len(columns) and len(o['files'][i])==nf,'Wrong number of columns')
        validate(all(h is None or valid_digest(h) for h in o['files'][i]),'Bad file digest')
        validate(type(o['exits'][i]) is int and o['exits'][i] in (0,1), 'Invalid exit')
        check_summary(o['log'][i]['pytest'] if i<n-1 else o['target_summary'],g)
        if i<n-1:
            gap = sum(t in 'Pp' and s not in 'Pp' for t,s in zip(o['glyphs'][-1],g,strict=True))
            validate(gap==o['log'][i]['gap'], 'Recorded gap mismatch')
    hashes = o['hashes']
    ids = sorted(int(j) for j in hashes)
    digests = [hashes[str(i)] for i in ids]
    validate(all(0<=i<len(columns) for i in ids),'Bad ID')
    validate(all(valid_digest(x) for x in digests) and digests==sorted(set(digests)), 'ID order')


def same_roster(a,b):
    return all((s=='-')==(t=='-') for s,t in zip(a,b,strict=True))


def track(o,i,j,digest):
    if i==len(o['log']):
        return 'no_next'
    if o['files'][i][o['file_column'][j]] != digest:
        return 'different_or_missing_file'
    return {'P':'passed','F':'failed'}.get(o['glyphs'][i][j],'unobserved')


def inspect(o):
    key = dict(mode=o['mode'],task=o['task'],cohort=o['cohort'])
    run = dict(**key,status='unavailable',log_sha256=o.get('log_sha256',''),
               reason=o.get('unavailable',''),at=o.get('at',''))
    steps, events = [], []
    if 'log' in o:
        gaps = [row['gap'] for row in o['log']]
        raw = [row['pytest'].get('passed',0) for row in o['log']]
        validate(2<=len(raw)<=21 and len(raw)==min(o['log_length'],21),'Invalid log length')
        validate(all(type(v) is int and v>=0 for v in raw) and all(type(v) is int for v in gaps),'Invalid log')
        run.update(attempts=len(raw)-1,raw_counts=packs(raw),gaps=packs(gaps),missing=sum(v<0 for v in gaps))
        if gaps[0]>=0:
            cap = raw[0]+gaps[0]
            counts = [raw[0]]+[min(cap,v) for v in raw[1:]]
            run.update(cap=cap,counts=packs(counts))
    if run['reason']:
        validate('glyphs' not in o,'Cannot combine exclusions and valid reports')
        validate((run['reason'] == 'negative_gap') == ('log' in o and min(gaps) < 0),
                 'Exclusion reason disagrees with logged gaps')
        return run, steps, events
    validate('log' in o and min(gaps)>=0,'Unexpected gap')
    validate_vectors(o)
    if any(b<a for a,b in pairwise(counts)):
        run['status'] = 'fall'
        return run,steps,events
    run.update(status='eligible', raw_rising=int(all(a<b for a,b in pairwise(raw))),
               resolved=int(max(counts)==cap))
    vectors = o['glyphs']
    files = o['files']
    target = vectors[-1]
    stable = 0
    for i,(a,b) in enumerate(pairwise(vectors[:-1]),1):
        match = same_roster(a,b)
        stable += int(match)
        retained = sum(s in 'Pp' and t in 'Pp' for s,t in zip(a,b))
        old = a.count('P')
        keep = sum(s=='P' and t=='P' for s,t in zip(a,b))
        candidates = [j for j,(s,t) in enumerate(zip(a,b)) if s=='P' and t=='F']
        hit = 0
        transition = dict(**key,edit=i,raw_before=raw[i-1],raw_after=raw[i],
                          capped_before=counts[i-1],capped_after=counts[i])
        for j in candidates:
            col = o['file_column'][j]
            digest = files[i][col]
            if not (match and target[j]=='P' and digest and digest==files[i-1][col]==files[-1][col]):
                continue
            events.append(dict(**transition,id_sha256=o['hashes'][str(j)],file_sha256=digest,
                               target_report_sha256=o['report_sha256'][-1],initial=track(o,0,j,digest),
                               next=track(o,i+1,j,digest),final=track(o,len(raw)-1,j,digest)))
            hit += 1
        steps.append(dict(**transition,stable_roster=int(match),before_tests=len(a)-a.count('-'),
                          after_tests=len(b)-b.count('-'),passes_retained=retained,passes_lost=raw[i-1]-retained,
                          passes_gained=raw[i]-retained,old_normal_passes=old,retained_normal=keep,
                          failed_normal=len(candidates),other_or_missing=old-keep-len(candidates),
                          strict=hit,file_or_target_excluded=(len(candidates)-hit if match else 0),
                          roster_excluded=(0 if match else len(candidates)),before_report_sha256=o['report_sha256'][i-1],
                          after_report_sha256=o['report_sha256'][i]))
    fixed = int(stable == len(steps))
    reference = int(fixed and same_roster(vectors[0],target) and len(set(o['tree']))==1)
    positive = [s['edit'] for s in steps if s['strict']]
    run.update(stable_pairs=stable,fixed_roster=fixed,reference_path=reference,events=len(events),
               affected=int(bool(events)),positive_steps=packs(positive))
    if not events:
        for j,col in enumerate(o['file_column']):
            if (all(g[j]=='P' for g in vectors) and files[0][col] and
                    all(f[col]==files[0][col] for f in files)):
                run['stable_pass_sha256'] = o['hashes'][str(j)]
                break
    return run,steps,events


def interval(x,n):
    if not n:
        return None
    z = 1.959963984540054
    center = (x + z*z/2)/(n+z*z)
    step = z*sqrt(x*(n-x)/n+z*z/4)/(n+z*z)
    return [max(0.,round(center-step,7)),min(1.,round(center+step,7))]


def fraction(x,n):
    return round(x/n,7) if n else None


def rate(rows):
    n = len(rows)
    x = sum(r['affected'] for r in rows)
    return dict(eligible=n, affected=x, fraction=fraction(x,n),wilson_95=interval(x,n))


def decisions(r):
    counts = [int(x) for x in r['counts'].split()]
    gains = {i:b-a for i,(a,b) in enumerate(pairwise(counts),1)}
    hits = {int(k) for k in r['positive_steps'].split()}
    ties = {i for i,d in gains.items() if d==min(gains.values())}
    flat = {i for i,d in gains.items() if d==0}
    validate(min(gains.values())>=0 and hits<=set(gains),'Invalid policy input')
    return dict(first=int(1 in hits),last=int(len(gains) in hits),smallest=int(min(ties) in hits),
                largest=int(max(gains,key=gains.get) in hits),uniform=Fraction(len(hits),len(gains)),
                uniform_minimum=Fraction(len(hits&ties),len(ties)),
                flat_hits=int(bool(hits&flat)),flat_inspections=len(flat),
                all_hits=int(bool(hits)),all_inspections=len(gains))


def policy(rows):
    outcomes = [decisions(r) for r in rows]
    results = dict(inspections=len(rows),nothing_to_find=sum(not int(r['affected']) for r in rows))
    for k in ('first','last','smallest','largest','uniform','uniform_minimum',
              'flat_hits','flat_inspections','all_hits','all_inspections'):
        value = sum(d[k] for d in outcomes)
        results[k] = str(value) if k.startswith('uniform') else value
    return results


def summarize(group,steps,events):
    eligible = [r for r in group if r['status']=='eligible']
    n = len(eligible)
    x = sum(r['affected'] for r in eligible)
    missing = Counter(r['reason'] for r in group if r['status']=='unavailable')
    u = sum(missing.values())
    omit = [dict(mode=r['mode'],cohort=r['cohort'],omitted=r['task'],eligible=n-1,
                 affected=x-r['affected']) for r in eligible]
    jack = [r['affected']/(n-1) for r in omit] if n>1 else []
    multistep = [r for r in eligible if r['attempts']>=2]
    result = dict(projects=len(group),unavailable=u,unavailable_reasons=dict(missing),fall=len(group)-u-n,
                  primary=rate(eligible),raw_rising=rate([r for r in eligible if r['raw_rising']]),
                  reference_path=rate([r for r in eligible if r['reference_path']]),
                  reference_rising=rate([r for r in eligible if r['reference_path'] and r['raw_rising']]),
                  fixed_roster=rate([r for r in eligible if r['fixed_roster']]),
                  missing_extremes=[fraction(x,n+u),fraction(x+u,n+u)],
                  leave_one_out=[round(min(jack),7),round(max(jack),7)] if jack else None,
                  all_rules=policy(eligible),at_least_two=policy(multistep),
                  witness_steps=sum(bool(s['strict']) for s in steps),events=len(events),
                  unique_task_tests=len({(r['task'],r['id_sha256']) for r in events}),
                  coverage={k:sum(s[k] for s in steps) for k in
                            ('stable_roster','failed_normal','file_or_target_excluded','roster_excluded',
                             'old_normal_passes','retained_normal','other_or_missing')},
                  next=dict(Counter(e['next'] for e in events)),
                  final=dict(Counter(e['final'] for e in events)))
    result['witness'] = next(iter(events),None)
    result['negative'] = next((r for r in eligible if not r['affected']),None)
    return result,omit


def compare_modes(rows):
    pairs = {m:{r['task']:r for r in rows if r['mode']==m and r['status']=='eligible'} for m in MODES}
    tasks = set(pairs['TDD']) & set(pairs['RDD'])
    patterns = Counter(''.join(str(pairs[m][t]['affected']) for m in MODES) for t in tasks)
    return dict(eligible_both=len(tasks),both=patterns['11'],TDD_only_loss=patterns['10'],
                RDD_only_loss=patterns['01'],neither=patterns['00'])


def as_csv(rows,columns):
    data=io.StringIO(newline='')
    w=csv.DictWriter(data,fieldnames=columns,lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return data.getvalue().encode('utf-8')


def compile_results(cards):
    all_runs,all_steps,all_events,omit = [],[],[],[]
    for o in cards:
        run,steps,events = inspect(o)
        all_runs.append(run)
        all_steps.extend(steps)
        all_events.extend(events)
    summaries = {}
    for cohort in COHORTS:
        summaries[cohort]={}
        for mode in MODES:
            def keep(rows):
                return [r for r in rows if r['mode']==mode and r['cohort']==cohort]
            result,loo = summarize(keep(all_runs),keep(all_steps),keep(all_events))
            summaries[cohort][mode] = result
            omit.extend(loo)
        summaries[cohort]['joint'] = compare_modes([r for r in all_runs if r['cohort']==cohort])
    return {'runs.csv':as_csv(all_runs,RUN_FIELDS),'steps.csv':as_csv(all_steps,STEP_FIELDS),
            'events.csv':as_csv(all_events,EVENT_FIELDS),'omit.csv':as_csv(omit,OMIT_FIELDS),
            'summary.json':(json.dumps(summaries,indent=2,sort_keys=True)+'\n').encode()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cards',type=Path,default=ROOT/'cards.jsonl.gz')
    parser.add_argument('--out',type=Path,help='new directory to write instead of checking')
    args=parser.parse_args()
    check_freeze()
    result=compile_results(read_cards(args.cards))
    if args.out:
        args.out.mkdir()
        for k,v in result.items():
            (args.out/k).write_bytes(v)
    else:
        for k,v in result.items():
            validate(v==(ROOT/'results'/k).read_bytes(),'Different table '+k)
    for cohort,details in json.loads(result['summary.json']).items():
        for mode in MODES:
            print(cohort,mode,details[mode]['primary'])


if __name__=='__main__':
    main()
