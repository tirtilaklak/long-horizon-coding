"""Offline checks. The rerun examples are synthetic."""
import json
import unittest
from collections import Counter

from persistence import HERE, rows, clean, follow, describe, digest
from trial import score


class Persistence(unittest.TestCase):
    def test_controls(self):
        self.assertTrue(clean({"a": "P", "b": "F"}, {"a": "P", "b": "P"}))
        for right in ({"a": "F"}, {"a": "skipped"}, {"b": "P"}, {"a": "P", "b": "P"}):
            self.assertFalse(clean({"a": "P"}, right))
        self.assertFalse(clean({"a": "passed"}, {"a": "P"}))

    def test_changed_or_missing(self):
        stage = {"tests": {"n": "F"}, "files": {"n": "a"}}
        self.assertEqual(follow(stage, "n", "a"), "fail")
        self.assertEqual(follow(stage, "n", "b"), "unknown")
        self.assertEqual(follow(None, "n", "a"), "end")

    def test_frozen_tables(self):
        ledger, sample = [rows("followup/" + name + ".csv") for name in ("transitions", "sample")]
        def slot(r):
            return tuple(r[k] for k in ("model", "task", "before", "after"))
        witness = rows("results/witnesses.csv")
        self.assertEqual(Counter(map(slot, witness)), {slot(r): int(r["losses"]) for r in ledger})
        self.assertEqual(len({slot(r) for r in ledger}), len(ledger))
        for r in ledger + sample:
            self.assertEqual(int(r["losses"]), sum(int(r[k]) for k in ("next_pass", "next_fail", "next_unknown", "end")))
        self.assertEqual(len(set(r["repository"] for r in sample)), 30)
        self.assertEqual(len(sample), 60)
        for loss, control in zip(sample[::2], sample[1::2], strict=True):
            self.assertEqual((loss["kind"], control["kind"], control["losses"]), ("loss", "control", "0"))
            for k in ("repository", "task", "id_sha256", "file_sha256", "flat"):
                self.assertEqual(loss[k], control[k])
            self.assertTrue(any(slot(w) == slot(loss) and w["id_sha256"] == loss["id_sha256"]
                                and w["file_sha256"] == loss["file_sha256"] for w in witness))
            self.assertFalse(any(slot(w) == slot(control) for w in witness))
        for r in ledger:
            for field in ("next_pass", "next_fail", "next_unknown", "end", "losses"):
                r[field] = int(r[field])
        summary = json.loads((HERE / "persistence.json").read_text())
        self.assertEqual(describe(ledger, sample, 1136, 891), summary)

    def test_five_independent_runs(self):
        key = [dict(case="c", task="t", before_tree="1", after_tree="2", target_tree="3")]
        runs = [dict(case="c", repeat=str(i), state=s, tree=key[0][s+"_tree"], instance=s+str(i),
                     report=digest(s+str(i)), image=digest("frozen"), outcome="fail" if s == "after" else "pass")
                for s in ("before", "after", "target") for i in range(1, 6)]
        self.assertEqual(score(key, runs)["c"], "repeatable loss")
        for field, value in (("instance", "after2"), ("report", digest("after2")),
                             ("image", digest("changed")), ("tree", "2"), ("repeat", "2")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                score(key, [dict(runs[0], **{field: value})] + runs[1:])
        with self.assertRaises(ValueError):
            score(key, runs[:-1])
        runs[5]["outcome"] = "pass"
        self.assertEqual(score(key, runs)["c"], "other")
        runs[5]["outcome"] = "missing"
        self.assertEqual(score(key, runs)["c"], "unresolved")


if __name__ == "__main__":
    unittest.main()
