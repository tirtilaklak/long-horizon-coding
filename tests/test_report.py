import unittest
from collections import Counter
from audit import score, witness, valid
from paired_report import compare
from scan import compact


def report(*kinds):
    tests = []
    for no, outcome in enumerate(kinds):
        row = dict(nodeid=f"tests/test_abc.py::case[{no}]", outcome=outcome)
        for step in ("setup", "call", "teardown"):
            row[step] = {"outcome": outcome if step == "call" else "passed"}
        tests.append(row)
    return dict(
        tests=tests,
        summary=dict(total=len(kinds), **Counter(kinds)),
        exitcode=int("failed" in kinds),
    )


def log(*counts):
    return [
        dict(gap=1 if n != None else -1, pytest={"passed": n} if n != None else {})
        for n in counts
    ]


class Rules(unittest.TestCase):
    def test_flat_swap(self):
        self.assertEqual(score(log(1, 1, 2))[1:], (1, 1))
        r = compare(report("passed", "failed"), report("failed", "passed"))
        self.assertEqual(r["call_failures"], 1)

    def test_dropout(self):
        self.assertEqual(score(log(1, None, 2))[1:], (0, 0))

    def test_no_resolution(self):
        self.assertEqual(score(log(2, 2))[1:], (1, 0))

    def test_cap(self):
        self.assertEqual(score(log(2, 5, 3))[0], [2, 3, 3])

    def test_twenty(self):
        self.assertEqual(score(log(*([3] * 21 + [1])))[1], 1)

    def test_skip_missing(self):
        r = compare(report("passed", "passed"), report("skipped"))
        self.assertEqual(
            (r["call_failures"], r["unobserved"], r["roster_changed"]), (0, 2, True)
        )

    def test_setup_error(self):
        b = report("failed")
        b["tests"][0]["setup"]["outcome"] = "failed"
        self.assertEqual(compare(report("passed"), b)["unobserved"], 1)

    def test_target_filter(self):
        self.assertEqual(
            compare(report("passed"), report("failed"), report("failed"))["checked"], 0
        )

    def test_duplicates(self):
        r = report("passed")
        r["tests"].append(r["tests"][0])
        with self.assertRaises(ValueError):
            compare(r, r)
        with self.assertRaises(ValueError):
            valid(compact(r))

    def test_digest_and_roster(self):
        a, b, t = [
            dict(compact(report(k)), files={"tests/test_abc.py": "digest"})
            for k in ("passed", "failed", "passed")
        ]
        n = next(iter(a["tests"]))
        self.assertTrue(witness(a, b, t, n))
        b["files"]["tests/test_abc.py"] = "other"
        self.assertFalse(witness(a, b, t, n))
        b["files"] = a["files"]
        b["tests"]["extra"] = "P"
        self.assertFalse(witness(a, b, t, n))
