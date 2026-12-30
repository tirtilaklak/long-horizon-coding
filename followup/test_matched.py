"""Offline accounting, matching and calibration checks."""
import hashlib
import json
import unittest
from collections import Counter

from matched import HERE, SIXTH, calibration, choose, rows, summarize


class Matched(unittest.TestCase):
    def test_overlap_and_rank(self):
        a = dict(i=3, model="a", flat=1, gain=0, start=10)
        other = dict(a, model="b", i=3)
        opposite = dict(a, i=6, flat=0)
        for i in range(1, 6):
            self.assertIsNone(choose(a, [dict(a, i=i)]))
        self.assertEqual(choose(a, [other, opposite]), other)
        same = dict(a, i=0, start=8, next="fail")
        self.assertEqual(choose(a, [other, opposite, same]), same)
        self.assertEqual(choose(a, [dict(same, next="pass"), other])["model"], "a")

    def test_calibration(self):
        train = dict(n=2, loss_fail=2, control_fail=0)
        self.assertEqual(calibration(train, train)["brier"], 0)
        other = dict(n=2, loss_fail=0, control_fail=2)
        self.assertEqual(calibration(train, other)["brier"], 1)
        self.assertEqual(calibration(train, other)["pooled_brier"], 0.25)
        self.assertIsNone(calibration(train, {"n": 0}))

    def test_recompute(self):
        data = rows("followup/matched.csv")
        report = json.loads((HERE / "matched.json").read_text())
        totals = report.pop("archives")
        self.assertEqual(summarize(data), report)
        for cohort, path in [("original", "results/runs.csv"), ("sixth", "followup/sixth.csv")]:
            runs = rows(path)
            self.assertEqual(len({(r["model"], r["task"]) for r in runs}), len(runs))
            self.assertEqual(totals[cohort], dict(
                runs=len(runs), eligible=sum(int(r["zero"]) for r in runs),
                affected=sum(int(r["strict"] or 0) for r in runs),
                losses=sum(int(r["events"] or 0) for r in runs)))
            self.assertEqual(Counter((r["model"], r["task"]) for r in data
                                     if (r["model"] == SIXTH) == (cohort == "sixth")),
                             Counter({(r["model"], r["task"]): int(r["events"] or 0) for r in runs}))
        identity = ("model", "task", "before", "id_sha256", "file_sha256")
        self.assertEqual(Counter(tuple(r[k] for k in identity) for r in data if r["model"] != SIXTH),
                         Counter(tuple(r[k] for k in identity) for r in rows("results/witnesses.csv")))
        for r in data:
            if r["status"] != "paired":
                continue
            self.assertIn(r["loss_next"], {"pass", "fail"})
            self.assertIn(r["control_next"], {"pass", "fail"})
            self.assertEqual(r["control_model"] == SIXTH, r["model"] == SIXTH)
            if r["control_model"] == r["model"]:
                self.assertGreaterEqual(abs(int(r["control_before"][5:]) - int(r["before"][5:])), 3)

    def test_snapshot_inventory(self):
        states = rows("followup/states.csv")
        sample = rows("followup/sample.csv")
        images = rows("followup/base-images.csv")
        required = Counter((r["model"], r["task"], r.get(role, "target"))
                           for r in sample for role in ("before", "after", "target"))
        self.assertEqual(len(required), len(states))
        self.assertEqual(required, {(r["model"], r["task"], r["stage"]): int(r["uses"]) for r in states})
        self.assertEqual(sorted({r["task"] for r in sample}), [r["task"] for r in images])
        self.assertEqual(sum(int(r["bytes"]) for r in images), 11370081863)
        self.assertTrue(all(int(r["regular"]) >= int(r["python"]) > 0 for r in states))
        self.assertTrue(all(r["environment_nonempty"] == "0" for r in states))
        commands = Counter(r["pytest_sha256"] for r in states)
        for root, count in (("code", 100), ("codes", 56)):
            args = ["pytest", "tests", "--color=no", "--tb=short", "--disable-warnings", "-rfE",
                    "--rootdir=/app/" + root, "--json-report", "--json-report-file=/tmp/test_report.json"]
            key = hashlib.sha256(json.dumps(args, separators=(",", ":")).encode()).hexdigest()
            self.assertEqual(commands[key], count)
        for r in states:
            for k in ("regular_tree", "report_sha256", "pytest_sha256"):
                self.assertRegex(r[k], r"^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
