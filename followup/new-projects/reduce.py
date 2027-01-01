"""Convert private records to de-identified, replayable report cards. Never write a test name."""
from collections import Counter
from hashlib import sha256
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

from scan_v2 import load_cache, roster, check_freeze

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=True).encode()


def fingerprint(obj):
    return sha256(canonical(obj)).hexdigest()


def validate(rep):
    if not isinstance(rep,dict) or not isinstance(rep.get('tests'),list):
        raise ValueError('missing_report')
    if type(rep.get('exitcode')) is not int or rep['exitcode'] not in (0,1):
        raise ValueError('abnormal_exit')
    summary = rep.get('summary')
    if (not isinstance(summary,dict) or any(type(k) is not int or k < 0 for k in summary.values())):
        raise ValueError('invalid_summary')
    allowed = set('passed failed skipped error xfailed xpassed rerun retried unknown total collected deselected'.split())
    if set(summary) - allowed:
        raise ValueError('invalid_summary')
    by_name = {}
    counts = Counter()
    for name,status,setup,call,teardown in rep['tests']:
        if not isinstance(name,str) or not name.strip() or name in by_name:
            raise ValueError('invalid_id')
        if (not isinstance(status,str) or status not in
                ('passed','failed','skipped','error','xfailed','xpassed','rerun','retried','unknown')):
            raise ValueError('invalid_status')
        counts[status] += 1
        symbol = dict(passed='p',failed='f',skipped='s',error='e',xfailed='x',
                      xpassed='X',rerun='r',retried='t',unknown='?')[status]
        if setup==teardown=='passed' and call == status and status in ('passed','failed'):
            symbol = symbol.upper()
        by_name[name] = symbol
    n = len(by_name)
    if not n or summary.get('total') != n:
        raise ValueError('total_mismatch')
    if 'collected' in summary and summary['collected'] != n + summary.get('deselected',0):
        raise ValueError('collection_mismatch')
    outcomes = (set(summary) - {'collected','total','deselected'}) | counts.keys()
    if any(summary.get(k, 0) != counts[k] for k in outcomes):
        raise ValueError('summary_mismatch')
    return by_name


def valid_log(log):
    if not isinstance(log,list) or len(log)<2:
        return 'missing_log_or_edit'
    for r in log:
        if (not isinstance(r,dict) or type(r.get('gap')) is not int
                or not isinstance(r.get('pytest'),dict)
                or any(type(v) is not int or v<0 for v in r['pytest'].values())):
            return 'invalid_log'
    if any(r['gap']<0 for r in log):
        return 'negative_gap'
    return None


def reduce_history(mode,task,cohort,d):
    output = dict(mode=mode,task=task,cohort=cohort,log_sha256=d.get('log_sha256'))
    log = d.get('log')
    if isinstance(log,list):
        output['log_length'] = len(log)
        log = log[:21]
    why = valid_log(log)
    if why in ('missing_log_or_edit','invalid_log'):
        output['unavailable'] = why
        return output
    output['log'] = log
    stages = d['stages']
    labels = [f'Iter_{i:02d}' for i in range(len(log))] + ['target']
    output['report_sha256'] = [stages.get(s,{}).get('report_sha256') for s in labels]
    if why:
        output['unavailable'] = why
        return output
    if len(log)==output['log_length'] and set(stages)-set(labels):
        output['unavailable'] = 'extra_stage'
        return output
    reports,files = [],[]
    try:
        for label in labels:
            state = stages.get(label,{})
            report = state.get('report')
            rows = validate(report)
            i = len(reports)
            if label!='target' and log[i]['pytest']!=report['summary']:
                raise ValueError('log_mismatch')
            reports.append(rows)
            files.append(state['files'])
        target_passes = {n for n,s in reports[-1].items() if s in 'Pp'}
        for i,rows in enumerate(reports[:-1]):
            gap = sum(rows.get(n) not in ('p','P') for n in target_passes)
            if gap != log[i]['gap']:
                label = labels[i]
                raise ValueError('gap_mismatch')
    except ValueError as e:
        output['unavailable'] = str(e)
        output['at'] = label
        return output
    # Column order is common across a task. Hash only identities needed to inspect candidates.
    # The file vector always uses the same path per column, with separate hashes per stage.
    ids = sorted(set().union(*reports),key=lambda n:sha256(n.encode()).digest())
    names = [n.partition('::')[0] for n in ids]
    paths = {f:i for i,f in enumerate(sorted(set(names)))}
    glyphs = [''.join(r.get(n,'-') for n in ids) for r in reports]
    output.update(
        glyphs=glyphs,
        file_column=[paths[n] for n in names],
        files=[[f.get(k) for k in paths] for f in files],
        tree=[fingerprint({p:h for p,h in f.items() if p.startswith('tests/')}) for f in files],
        test_tree_size=[sum(p.startswith('tests/') for p in f) for f in files],
        target_summary=stages['target']['report']['summary'],
        exits=[stages[s]['report']['exitcode'] for s in labels])
    candidates = set()
    for i in range(1,len(log)):
        candidates.update(j for j,(a,b) in enumerate(zip(glyphs[i-1],glyphs[i])) if a=='P' and b=='F')
    for j,f in enumerate(output['file_column']):
        if (all(g[j]=='P' for g in glyphs) and output['files'][0][f] is not None
                and all(fl[f] == output['files'][0][f] for fl in output['files'])):
            candidates.add(j)
            break
    output['hashes'] = {str(j):sha256(ids[j].encode()).hexdigest() for j in sorted(candidates)}
    return output


def iter_cards(cache):
    cohorts = roster()
    for mode in ('TDD','RDD'):
        for task,raw in load_cache(cache/mode,mode):
            yield reduce_history(mode,task,cohorts[task],raw)


def write(dest, cache):
    check_freeze()
    with dest.open('xb') as out:
        with gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0,compresslevel=9) as compressed:
            for card in iter_cards(cache):
                compressed.write(canonical(card)+b'\n')


def compare(dest,cache):
    count = 0
    with gzip.open(dest,'rb') as source:
        for row,card in zip(source, iter_cards(cache),strict=True):
            if row != canonical(card)+b'\n':
                raise ValueError('Changed card '+card['mode']+' '+card['task'])
            count += 1
    print('Rebuilt and verified',count,'report cards.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('cards',type=Path)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    (write if args.write else compare)(args.cards,args.cache)
