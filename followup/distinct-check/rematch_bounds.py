"""Enumerate maximum matchings of the selected controls, including reassigned links."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import io
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import blocks, solve
from rematch import SOURCE, SIXTH, assess, graph, key, need


def counts(block):
    """Count each matching once by visiting its edges in increasing index order."""
    found = Counter()

    def visit(available, size, net):
        found[size, net] += 1
        for i, (a, b, score) in enumerate(available):
            remaining = [(x, y, d) for x, y, d in available[i+1:] if a != x and b != y]
            visit(remaining, size+1, net+score)

    visit(sorted(block), 0, 0)
    n = max(size for size, _ in found)
    histogram = {d: count for (size, d), count in found.items() if size == n}
    # A separate recurrence considers each control once and optimizes size before score.
    need((n, min(histogram), max(histogram)) == solve(block), 'Matching bounds disagree')
    return n, histogram


def summarize(rows):
    # Freeze links using only task, test, file, model and step information.
    loss = {key(x) for x in rows}
    control = {key(x, 'control_') for x in rows}
    links = {(a, b) for a in loss for b in control
             if (a[0], a[3], a[4]) == (b[0], b[3], b[4])
             and not (a[1] == b[1] and abs(a[2]-b[2]) < 3)}
    need(len(loss) == len(rows) and not loss & control, 'Overlapping or duplicate losses')
    need(all((key(x), key(x, 'control_')) in links for x in rows), 'Lost original pair')
    for rank in (False, True):
        ranked = graph(rows, rank)
        need(links == {(a, b) for a in ranked for b in ranked[a]}, 'Rank altered eligibility')
    outcomes = {}
    for x in rows:
        for side in ('', 'control_'):
            y = x['control_next' if side else 'loss_next']
            need(y in ('pass', 'fail'), 'Unknown outcome requires new bounds')
            need(outcomes.setdefault(key(x, side), y) == y, 'Repeated observation changed')

    scored = [(a, b, (outcomes[a] == 'fail') - (outcomes[b] == 'fail')) for a, b in links]
    size, totals = 0, Counter({0: 1})
    for block in blocks(scored):
        n, local = counts(block)
        size += n
        combined = Counter()
        # Separate components share no endpoints, so all their combinations are feasible.
        for d, ways in totals.items():
            for delta, count in local.items():
                combined[d+delta] += ways * count
        totals = combined
    need(size == len(control), 'A maximum assignment left a control unused')
    for reverse in (False, True):
        result = assess(rows, reverse)
        need(result[1] == size and result[6] in totals, 'Ranked assignment outside bounds')
    return len(links), size, sum(outcomes[b] == 'fail' for b in control), totals


def render():
    raw = (HERE.parent/'matched.csv').read_bytes()
    need(sha256(raw).hexdigest() == SOURCE, 'Input changed')
    rows = [x for x in csv.DictReader(io.StringIO(raw.decode())) if x['control_model']]
    first = [x for x in rows if x['model'] != SIXTH]
    groups = [('first_five', first, (220, 150, 16, 23)),
              ('without_bake', [x for x in first if x['repository'] != 'ebodshojaei__bake'],
               (180, 147, 18, 25)),
              ('sixth', [x for x in rows if x['model'] == SIXTH], (28, 26, 10, 10))]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow('archives links pairs loss_fails control_fails net maximum_matchings'.split())
    for name, sample, expected in groups:
        m, n, cf, histogram = summarize(sample)
        need((m, n, min(histogram), max(histogram)) == expected, 'Changed range')
        for net in sorted(histogram):
            writer.writerow([name, m, n, cf+net, cf, net, histogram[net]])
    return out.getvalue().encode()


if __name__ == '__main__':
    # Two ways to cover both controls. An attractive one-edge match cannot count.
    need(counts([(0, 3, 1), (0, 4, 0), (1, 3, 0), (2, 3, 1)]) == (2, {0: 1, 1: 1}),
         'Synthetic matching failed')
    table = render()
    path = HERE/'rematch_bounds.csv'
    if sys.argv[1:] == ['--write']:
        path.write_bytes(table)
    need(path.read_bytes() == table, 'Reassigned bounds differ')
    print('Verified maximum sizes and ranges by enumeration and dynamic programming.')
