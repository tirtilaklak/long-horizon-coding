"""Distinguish a capped count from recovery of every reference pass."""
from pathlib import Path
import csv, io

ROOT = Path(__file__).resolve().parent


def flags(counts, gaps, cap):
    if not counts or len(counts) != len(gaps) or min(gaps) < 0 or max(counts) > cap:
        raise ValueError("Unexpected eligible series")
    return int(max(counts) == cap), int(gaps[-1] == 0)


def rows():
    with (ROOT / 'results/runs.csv').open() as stream:
        for record in csv.DictReader(stream):
            if record['status'] != 'eligible':
                continue
            counts, gaps = (list(map(int,record[k].split())) for k in ('counts','gaps'))
            cap, recovered = flags(counts, gaps, int(record['cap']))
            if str(cap) != record['resolved']:
                raise ValueError('Frozen ceiling field differs')
            yield (record['mode'], record['task'], record['cohort'], cap, recovered)


def render():
    s = io.StringIO()
    w = csv.writer(s, lineterminator='\n')
    w.writerow(['mode','task','cohort','reached_cap','final_gap_zero'])
    w.writerows(rows())
    return s.getvalue().encode()


def check():
    if flags([1,2],[1,1],2)!=(1,0) or flags([1,2],[1,0],2)!=(1,1):
        raise ValueError("Ceiling and recovery are different checks")
    if render() != (ROOT/'results/recovery.csv').read_bytes():
        raise ValueError('The recovery table changed')
    print('Eligible histories checked',len(list(rows())))


if __name__ == '__main__':
    check()
