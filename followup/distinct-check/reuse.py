"""Vary the maximum number of times a recorded test control may count."""
import csv
import io
import sys
from collections import defaultdict
from pathlib import Path
from hashlib import sha256

HERE = Path(__file__).resolve().parent
PAIRS = '85ba28618a062c2328b3b57a5b035eb206c30900ee6a11210ff2f5c8d66ab8ab'
SIXTH = 'claude-sonnet-4.6'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def partition(rows):
    groups = defaultdict(list)
    controls = {}
    losses = set()
    for x in rows:
        identity = (x['task'], x['id_sha256'], x['file_sha256'])
        loss = identity + (x['model'], x['before'])
        control = identity + (x['control_model'], x['control_before'])
        need(loss not in losses, 'Repeated loss observation')
        need((x['model'] == SIXTH) == (x['control_model'] == SIXTH), 'Mixed archives')
        need(all(x[k] in ('pass', 'fail') for k in ('loss_next', 'control_next')),
             'Missing or unknown next outcome')
        need(controls.setdefault(control, x['control_next']) == x['control_next'],
             'Inconsistent outcomes on a reused control')
        losses.add(loss)
        groups[control].append(int(x['loss_next'] == 'fail') - int(x['control_next'] == 'fail'))
    need(not losses.intersection(groups), 'One observation in both roles')
    return groups


def limits(scores, cap):
    """Select as many pairs as possible. Cross-check by including or skipping each pair."""
    size = min(cap, len(scores))
    ranked = sorted(scores)
    low, high = sum(ranked[:size]), sum(ranked[-size:])
    totals = [{0}] + [set() for _ in range(size)]
    for value in scores:
        for n in range(size, 0, -1):
            totals[n].update(k + value for k in totals[n - 1])
    need((low, high) == (min(totals[size]), max(totals[size])), 'Subset sums differ')
    return size, low, high


def generate():
    raw = (HERE.parent / 'matched.csv').read_bytes()
    need(sha256(raw).hexdigest() == PAIRS, 'Matched observations changed')
    paired = [r for r in csv.DictReader(io.StringIO(raw.decode())) if r['status'] == 'paired']
    early = [r for r in paired if r['model'] != SIXTH]
    groups = [('first_five', early), ('without_bake', [r for r in early
               if r['repository'] != 'ebodshojaei__bake']),
              ('sixth', [r for r in paired if r['model'] == SIXTH])]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['archives', 'max_uses', 'retained', 'min_net', 'max_net'])
    for name, rows in groups:
        by_control = partition(rows)
        results = {}
        for cap in range(1, max(map(len, by_control.values())) + 1):
            stats = tuple(map(sum, zip(*(limits(v, cap) for v in by_control.values()))))
            writer.writerow([name, cap, *stats])
            results[cap] = stats
        all_scores = sum(map(sum, by_control.values()))
        need(results[cap] == (len(rows), all_scores, all_scores), 'Uncapped totals differ')
        if name == 'first_five':
            # At these caps a single group changes size. One failure is counted repeatedly.
            repeated = {k: v for k, v in by_control.items() if len(v) >= 13}
            need(sorted(map(len, repeated.values())) == [13, 20], 'Unexpected large groups')
            need(len({(k[0], k[3:]) for k in repeated}) == 1 and
                 all(k[0].startswith('ebodshojaei__bake__') and set(v) == {-1}
                     for k, v in repeated.items()), 'Bake failure pattern changed')
            losses = sum(x['loss_next'] == 'fail' for x in rows)
            controls = sum(x['control_next'] == 'fail' for x in rows)
            need((losses, controls) == (28, 34), 'Original failure totals changed')
            for limit in (13, 14, 15):
                expected = losses - (controls - (20 - limit))
                need(results[limit] == (187 + limit, expected, expected), 'Crossover differs')
            need(results[1] == (150, 16, 21) and results[20] == (207, -6, -6), 'Endpoint mismatch')
            need(all(lo > 0 if k < 14 else hi < 0 if k > 14 else lo == hi == 0
                     for k, (_, lo, hi) in results.items()), 'Unexpected sign change')
        else:
            need(all(lo > 0 for _, lo, _ in results.values()), 'Unexpected reversal')
    # A duplicate loss or contradictory next call would invalidate independent groups.
    for bad in [[early[0], early[0]], [early[0], dict(early[0], model='synthetic',
                control_next='pass' if early[0]['control_next'] == 'fail' else 'fail')]]:
        try:
            partition(bad)
        except ValueError:
            continue
        raise ValueError('Invalid observation accepted')
    return out.getvalue().encode()


if __name__ == '__main__':
    result = generate()
    path = HERE / 'reuse.csv'
    if sys.argv[1:] == ['--write']:
        path.write_bytes(result)
    need(result == path.read_bytes(), 'Control-use table differs')
    print('Verified all control-use caps by sorting and subset sums.')
