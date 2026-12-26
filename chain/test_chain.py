"""Run with python -B -m unittest discover -s chain from the repository root."""
import itertools
import json
import unittest

from audit_chain import HERE, bounds, no_duplicate_keys, summarize


class ChainTests(unittest.TestCase):
    def test_archive_example(self):
        self.assertEqual(bounds(1231, [(10, 157, 153, 14), (1064, 0, 1063, 1), (0, 0, 0, 0)]),
                         (1, 11))

    def test_incomplete_coverage(self):
        # The missing ID might be the one that failed. Equal totals do not fix the roster.
        self.assertEqual(bounds(4, [(3, 0, 2, 1)]), (0, 1))
        self.assertEqual(bounds(3, [(3, 0, 2, 1)]), (1, 1))

    def test_no_pass_at_risk_in_negative_group(self):
        self.assertEqual(bounds(2, [(0, 1, 0, 1), (1, 0, 1, 0)]), (0, 0))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            bounds(2, [(1, 1, 0, 0), (0, 0, 0, 1)])
        with self.assertRaises(ValueError):
            bounds(2, [(0, -1, 1, 0)])
        with self.assertRaises(ValueError):
            no_duplicate_keys([("test", "passed"), ("test", "failed")])

    def test_exhaustive_small_histories(self):
        # Enumerate every assignment of up to three IDs to two groups and every
        # pair of outcomes. The group stays fixed through both observations.
        choices = list(itertools.product(range(2), "pn?", "pn?"))
        for n in range(4):
            observed = {}
            for assignment in itertools.product(choices, repeat=n):
                groups = [[0] * 4 for _ in range(2)]
                loss = 0
                for group, before, after in assignment:
                    for i, status in enumerate((before, after)):
                        if status != "?":
                            groups[group][2 * i + int(status == "n")] += 1
                    loss += int(before == "p" and after == "n")
                key = tuple(map(tuple, groups))
                observed.setdefault(key, set()).add(loss)
            for groups, values in observed.items():
                self.assertEqual(bounds(n, groups), (min(values), max(values)), (n, groups))

    def test_offline_reproduction(self):
        report = summarize((HERE / "pairs.csv").read_bytes())
        self.assertEqual(report, json.loads((HERE / "summary.json").read_text("utf-8")))
        self.assertEqual(len(report["forced_despite_nondecrease"]), 13)
        self.assertEqual(report["counts"]["nondecreasing"],
                         {"forced": 13, "ruled_out": 94, "unresolved": 477})


if __name__ == "__main__":
    unittest.main()
