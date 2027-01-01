"""Replay the stopping comparison and exact random-policy calculation without any model calls."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256

from analyze import ROOT, MODES, validate, decisions
from model_check import grade, pretty
from stop_packets import check_plan, packets, name, ARMS, FORMS, MODELS

FREEZE = 'd783685b74024844a795cc99aa0cf87a84c176567817e0ade130961508ad8013'


def random_tail(probabilities, threshold):
    """Probability of at least threshold hits, conditional on the fixed histories."""
    dist = [Fraction(1)]
    for p in probabilities:
        validate(0 <= p <= 1, 'Invalid hit probability')
        dist = [no * (1-p) + yes * p for no, yes in zip(dist+[0], [0]+dist)]
    validate(sum(dist) == 1 and 0 <= threshold < len(dist), 'Invalid distribution or threshold')
    return sum(dist[threshold:], Fraction(0))


def controls(eligible):
    result = {}
    for key in ('zero_final_gap', 'positive_final_gap'):
        subset = [r for r in eligible if (int(r['gaps'].split()[-1]) == 0) == (key == 'zero_final_gap')]
        checks = [decisions(r) for r in subset]
        result[key] = dict(eligible=len(subset), affected=sum(x['all_hits'] for x in checks),
                           last_hits=sum(x['last'] for x in checks))
    validate(result['zero_final_gap']['last_hits'] == 0, 'Impossible final loss at zero gap')
    multi = [r for r in eligible if int(r['attempts']) >= 2]
    first = sum(decisions(r)['first'] for r in multi)
    target = []
    for r in multi:
        n = int(r['attempts'])
        hits = set(map(int, r['positive_steps'].split()))
        target.append(Fraction(len(hits-{n}), n-1))
    result['at_least_two'] = dict(projects=len(multi), affected=sum(int(r['affected']) for r in multi),
                                  first=first, last=sum(decisions(r)['last'] for r in multi),
                                  uniform=str(sum((decisions(r)['uniform'] for r in multi), Fraction(0))),
                                  uniform_nonfinal=str(sum(target, Fraction(0))),
                                  probability_at_least_first=str(random_tail(target, first)))
    return result


def choices(key, reply):
    result = grade(key, reply)
    indexed = {r['task']: r for r in result['scored']}
    validate(len(indexed) == len(key['cases']), 'Incomplete or duplicate history')
    last = {rows[0]['task']: int(rows[0]['attempts']) for rows in key['cases'].values()}
    counts = {k: result[k] for k in ('prompt_sha256', 'reply_sha256', 'malformed', 'extra_choices',
                                    'invalid_cases', 'projects', 'affected')}
    counts.update(hits=result['model_hits'], first_choices=sum(r['choice'] == 1 for r in indexed.values()),
                  last_choices=sum(r['choice'] == last[t] for t, r in indexed.items()))
    return counts, indexed


def compare(a, b):
    validate(a.keys() == b.keys(), 'Mismatched projects')
    validate(all(a[t]['affected'] == b[t]['affected'] for t in a), 'Mismatched labels')
    wins_a = {t for t in a if a[t]['model']}
    wins_b = {t for t in b if b[t]['model']}
    valid = [t for t in a if a[t]['choice'] is not None and b[t]['choice'] is not None]
    return dict(projects=len(a), valid_both=len(valid),
                identical_valid_choices=sum(a[t]['choice'] == b[t]['choice'] for t in valid),
                hits_both=len(wins_a & wins_b), hits_neither=len(a)-len(wins_a | wins_b),
                hits_left_only=len(wins_a - wins_b), hits_right_only=len(wins_b - wins_a))


def compute(directory):
    validate(sha256((ROOT/'stop-freeze.sha256').read_bytes()).hexdigest() == FREEZE, 'Changed freeze')
    check_plan()
    with (ROOT/'results/runs.csv').open() as src:
        rows = list(csv.DictReader(src))
    keys = {}
    for stem, (text, key) in packets():
        validate((directory/f'{stem}.txt').read_bytes() == text, 'Changed prompt ' + stem)
        keys[stem] = key
    result = {}
    for mode in MODES:
        subset = [r for r in rows if r['mode'] == mode and r['cohort'] == 'new' and r['status'] == 'eligible']
        result[mode] = {'controls': controls(subset)}
        for model in MODELS:
            indexed, forms, stability = {}, {}, {}
            for form in FORMS:
                forms[form] = {}
                for arm in ARMS:
                    stem = name(mode, arm, form)
                    reply = (directory/f'{stem}-{model}.txt').read_bytes()
                    scores, indexed[form, arm] = choices(keys[stem], reply)
                    forms[form][arm] = scores
                pair = compare(indexed[form, 'blind'], indexed[form, 'informed'])
                pair['change_hits'] = pair['hits_right_only'] - pair['hits_left_only']
                pair['change_last_choices'] = forms[form]['informed']['last_choices'] - forms[form]['blind']['last_choices']
                forms[form]['blind_vs_informed'] = pair
            for arm in ARMS:
                stability[arm] = compare(indexed['a', arm], indexed['b', arm])
            result[mode][model] = dict(forms=forms, A_vs_B=stability)
    return result


def replay(write=False):
    stats = compute(ROOT/'stopping')
    path = ROOT/'results/stopping.json'
    if write:
        with path.open('xb') as dst:
            dst.write(pretty(stats))
    else:
        validate(path.read_bytes() == pretty(stats), 'Different stopping analysis')
    return stats


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write', action='store_true', help='create the result file without overwriting')
    for archive, result in replay(p.parse_args().write).items():
        print(archive, result['controls'])
        for model in MODELS:
            for form, details in result[model]['forms'].items():
                print(archive, model, form, 'hits before and after information',
                      details['blind']['hits'], details['informed']['hits'])
