"""Prepare the paired stopping prompts offline. No model calls or outcome data in packets."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

from analyze import ROOT, MODES, validate
from model_check import build, check_design
import json

ARMS = ('blind', 'informed')
FORMS = ('a', 'b')
MODELS = ('sol', 'terra')


def name(mode, arm, form):
    return f'stop-{mode.lower()}-{arm}-{form}'


def packet(mode, arm, form, key):
    validate(mode in MODES and arm in ARMS and form in FORMS, 'Invalid packet name')
    validate(key['mode'] == mode, 'Wrong archive')
    paragraphs = [s[2:] for s in (ROOT/'stop-plan.md').read_text().splitlines() if s.startswith('> ')]
    validate(len(paragraphs) == 2, 'Missing paragraph')
    histories = list(key['cases'].values())
    validate(all(len(group) == 1 for group in histories), 'Duplicate count sequence')
    if form == 'b':
        histories.reverse()
    cases = {f'K{i:03d}': group for i, group in enumerate(histories, 1)}
    arrays = {k: list(map(int, v[0]['counts'].split())) for k, v in cases.items()}
    lines = paragraphs[:1 if arm == 'blind' else 2]
    lines.append(json.dumps(arrays, separators=(',', ':')))
    data = ('\n'.join(lines) + '\n').encode()
    return data, dict(mode=mode, cases=cases, sha256=sha256(data).hexdigest())


def packets():
    check_design()
    with (ROOT/'results/runs.csv').open() as src:
        rows = list(csv.DictReader(src))
    for mode in MODES:
        old, key = build(rows, mode)
        validate(old == (ROOT/'exercise'/f'{mode}.txt').read_bytes(), 'First exercise changed')
        for arm in ARMS:
            for form in FORMS:
                yield name(mode, arm, form), packet(mode, arm, form, key)


def check_plan():
    records = (ROOT/'stop-freeze.sha256').read_text().splitlines()
    allowed = {'stop-plan.md', 'stop-utc.txt', 'stop_packets.py', 'results/runs.csv'}
    for line in records:
        digest, member = line.split('  ')
        validate(member in allowed, 'Unexpected plan member')
        allowed.remove(member)
        validate(sha256((ROOT/member).read_bytes()).hexdigest() == digest, 'Changed ' + member)
    validate(not allowed, 'Incomplete stopping plan')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new folder for the eight anonymous prompts')
    args = parser.parse_args()
    check_plan()
    args.output.mkdir(mode=0o700)
    for key, (prompt, _) in packets():
        (args.output / (key + '.txt')).write_bytes(prompt)
        print(key, len(prompt), 'bytes')
