"""Synthetic checks for the follow-up. The real packet tests use only anonymous counts."""
from fractions import Fraction
import csv
from analyze import ROOT
from call_checks import verify_records
import json
from itertools import product
from unittest import TestCase

from model_check import build
from stop_packets import packet, packets, check_plan
from stopping_check import choices, compare, controls, random_tail


def example(task, counts, steps, gaps):
    return dict(task=task, counts=counts, attempts=str(len(counts.split())-1), positive_steps=steps,
                affected=str(int(bool(steps))), events=str(len(steps.split())), mode='TDD', missing='0',
                cohort='new', status='eligible', gaps=gaps)


class StoppingTests(TestCase):
    def setUp(self):
        self.rows = [example('x', '5 6 7', '1', '2 1 0'),
                     example('y', '3 4 5 6', '3', '4 3 2 1'),
                     example('z', '7 8 8', '', '1 1 0')]
        self.key = build(self.rows, 'TDD')[1]

    def test_receipt_integrity(self):
        with (ROOT/'calls.csv').open() as src:
            rows = list(csv.DictReader(src))
        verify_records(rows)
        for change in (dict(input_tokens='-1'), dict(reply_sha256='bad'),
                       dict(submitted_utc='3000-01-01T00:00:01Z')):
            with self.assertRaises(ValueError):
                verify_records([dict(rows[0], **change), *rows[1:]])
        with self.assertRaises(ValueError):
            verify_records(rows[:-1])
        with self.assertRaises(ValueError):
            verify_records(rows + rows[:1])

    def test_freeze(self):
        check_plan()
        self.assertEqual(len(dict(packets())), 8)

    def test_one_extra_paragraph_and_order(self):
        a, _ = packet('TDD', 'blind', 'a', self.key)
        b, _ = packet('TDD', 'informed', 'a', self.key)
        c, _ = packet('TDD', 'blind', 'b', self.key)
        self.assertEqual(a.splitlines(), b.splitlines()[::2])
        x, y = [json.loads(data.splitlines()[-1]) for data in (a, c)]
        self.assertEqual(list(x), list(y))
        self.assertEqual(list(x.values()), list(y.values())[::-1])
        self.assertNotIn(b'positive_steps', b)
        self.assertNotIn(b'affected', b)
        self.assertNotIn(b'task', b)

    def test_duplicate_count_arrays(self):
        self.rows.append(dict(self.rows[0], task='extra'))
        with self.assertRaises(ValueError):
            packet('TDD', 'blind', 'a', build(self.rows, 'TDD')[1])

    def test_zero_gap_and_missing_final_hit(self):
        c = controls(self.rows)
        self.assertEqual(c['zero_final_gap'], {'eligible': 2, 'affected': 1, 'last_hits': 0})
        self.assertEqual(c['positive_final_gap']['last_hits'], 1)
        self.assertEqual(c['at_least_two']['uniform_nonfinal'], '1')
        self.assertEqual(c['at_least_two']['uniform'], '5/6')
        self.rows[1]['gaps'] = '4 3 2 0'
        with self.assertRaises(ValueError):
            controls(self.rows)

    def test_no_choice(self):
        c = controls([example('u', '5 6', '', '1 0')])
        self.assertEqual(c['at_least_two']['projects'], 0)
        self.assertEqual(c['at_least_two']['uniform_nonfinal'], '0')

    def test_distribution(self):
        p = [Fraction(1, 2), Fraction(1, 3), Fraction(1)]
        self.assertEqual(random_tail(p, 3), Fraction(1, 6))
        self.assertEqual(random_tail(p, 2), Fraction(2, 3))
        self.assertEqual(random_tail(p, 1), 1)
        with self.assertRaises(ValueError):
            random_tail([Fraction(3, 2)], 1)

    def test_all_draws_on_small_histories(self):
        possibilities = [[True, False], [False, False, True], [True, True, True, False]]
        p = [Fraction(sum(cases), len(cases)) for cases in possibilities]
        draws = list(product(*possibilities))
        for threshold in range(4):
            count = sum(sum(draw) >= threshold for draw in draws)
            self.assertEqual(random_tail(p, threshold), Fraction(count, len(draws)))

    def test_task_alignment_and_invalid(self):
        _, left = packet('TDD', 'blind', 'a', self.key)
        _, right = packet('TDD', 'informed', 'b', self.key)
        answer = b'{"K001":1,"K002":1,"K003":1}'
        left_counts, a = choices(left, answer)
        _, b = choices(right, answer)
        self.assertEqual(left_counts['hits'], 1)
        self.assertEqual(compare(a, b)['identical_valid_choices'], 3)
        info, bad = choices(left, b'{}')
        self.assertEqual(info['hits'], 0)
        self.assertEqual(compare(bad, bad)['identical_valid_choices'], 0)
        self.assertEqual(compare(a, bad)['hits_left_only'], 1)
        self.assertEqual(compare(bad, a)['hits_right_only'], 1)
        with self.assertRaises(ValueError):
            compare(a, {})
