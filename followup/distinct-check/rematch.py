"""Reassign distinct controls from the published pool without using the next outcomes."""
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PLAN = '60e2c3d9f38082c662a25ebf5a962e45a6f5cd36a3bc699889b21c6d18f9697a'
ALTERNATE = 'fbe13340ebf156d9bf0cf2093d20bf45f3e75df59e370d58b62c7ef9d5717f26'
SOURCE = '85ba28618a062c2328b3b57a5b035eb206c30900ee6a11210ff2f5c8d66ab8ab'
SIXTH = 'claude-sonnet-4.6'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def key(x, side=''):
    return (x['task'], x[side+'model'], int(x[side+'before'][5:]),
            x['id_sha256'], x['file_sha256'])


def graph(rows, reverse):
    loss, controls = {}, {}
    for row in rows:
        for side, target in [('', loss), ('control_', controls)]:
            k = key(row, side)
            values = tuple(int(row[side+c]) for c in ('flat', 'gain', 'start'))
            need(target.setdefault(k, values) == values, 'Contradictory covariates')
    need(len(loss) == len(rows) and not set(loss).intersection(controls), 'Invalid identities')

    def eligible(a, b):
        return (a[0] == b[0] and a[3:] == b[3:] and
                (a[1] != b[1] or abs(a[2]-b[2]) >= 3))

    def rank(a, b):
        x, y = loss[a], controls[b]
        return (x[0] != y[0], a[1] != b[1], abs(x[1]-y[1]), abs(x[2]-y[2]),
                abs(a[2]-b[2]), b[1], b[2])

    edges = {a: sorted((b for b in controls if eligible(a, b)), key=lambda b: rank(a, b), reverse=reverse)
             for a in loss}
    return edges


def assign(rows, reverse):
    edges = graph(rows, reverse)
    owners = {}

    def augment(a, seen):
        for b in edges[a]:
            if b in seen:
                continue
            seen.add(b)
            if b not in owners or augment(owners[b], seen):
                owners[b] = a
                return True
        return False

    for a in sorted(edges):
        augment(a, set())
    pairs = sorted((a, b) for b, a in owners.items())
    need(len(set(owners.values())) == len(pairs), 'Reused a loss')
    # Every control has an owner. No larger matching can exist on this pool.
    need(set(owners) == {key(row, 'control_') for row in rows}, 'Unmatched control')
    return pairs


def assess(rows, reverse):
    # Both next-call fields and the status column are withheld until after assignment.
    blind = [{k: v for k, v in x.items() if k not in ('control_next', 'loss_next', 'status')}
             for x in rows]
    pairs = assign(blind, reverse)
    need(pairs == assign(blind[::-1], reverse), 'Order affected assignments')
    changed = [dict(x, control_next='fail', loss_next='pass', status='unknown') for x in rows]
    need(pairs == assign(changed, reverse), 'Outcome labels affected assignments')
    digest = sha256(''.join('|'.join(map(str, a+b))+'\n' for a, b in pairs).encode()).hexdigest()
    ys, original = {}, {}
    for x in rows:
        original[key(x)] = key(x, 'control_')
        for side in ('', 'control_'):
            y = x['control_next' if side else 'loss_next']
            need(y in ('pass', 'fail', 'unknown'), 'Unexpected outcome')
            need(ys.setdefault(key(x, side), y) == y, 'Contradictory labels')
    known = [(a, b) for a, b in pairs if 'unknown' not in (ys[a], ys[b])]
    lf = sum(ys[a] == 'fail' for a, b in known)
    cf = sum(ys[b] == 'fail' for a, b in known)
    lo = sum((ys[a] == 'fail') - (ys[b] != 'pass') for a, b in pairs)
    hi = sum((ys[a] != 'pass') - (ys[b] == 'fail') for a, b in pairs)
    return [len(rows), len(pairs), sum(original[a] != b for a, b in pairs),
            len(pairs)-len(known), lf, cf, lf-cf, lo, hi, digest]


def render():
    need(sha256((HERE/'rematch-plan.md').read_bytes()).hexdigest() == PLAN, 'Rule changed')
    need(sha256((HERE/'alternate-plan.md').read_bytes()).hexdigest() == ALTERNATE, 'Alternative changed')
    data = (HERE.parent/'matched.csv').read_bytes()
    need(sha256(data).hexdigest() == SOURCE, 'Input changed')
    rows = [x for x in csv.DictReader(io.StringIO(data.decode())) if x['control_model']]
    first = [x for x in rows if x['model'] != SIXTH]
    groups = [('first_five', first), ('without_bake', [x for x in first
              if x['repository'] != 'ebodshojaei__bake']),
              ('sixth', [x for x in rows if x['model'] == SIXTH])]
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow('archives rule candidate_losses matched new_links unknown_pairs loss_fails control_fails net min_net max_net assignment_sha256'.split())
    for name, sample in groups:
        for rule in ('original', 'reversed'):
            w.writerow([name, rule, *assess(sample, rule == 'reversed')])
    return out.getvalue().encode()


if __name__ == '__main__':
    result = render()
    path = HERE/'rematch.csv'
    if sys.argv[1:] == ['--write']:
        path.write_bytes(result)
    need(path.read_bytes() == result, 'Rematch table differs')
    print('Verified frozen matching rule, distinct controls and assignment digests.')
