"""Small checks for the second parser. Uses only the evidence shipped here."""
import json
import unittest
from reports import AMARANTH, CLEAN, HERE, parse, summarize, digest


def sample(status):
    return {"exitcode": int(status == "failed"),
            "summary": {"total": 1, "collected": 1, status: 1},
            "tests": [{"nodeid": "tests/t.py::test_a", "outcome": status,
                       "setup": {"outcome": "passed"}, "call": {"outcome": status},
                       "teardown": {"outcome": "passed"}}]}


class TestSecondParser(unittest.TestCase):
    def test_reject_incomplete_or_duplicate(self):
        for key, value in (("exitcode", 2), ("summary", {"total": 0, "collected": 1}),
                           ("tests", sample("passed")["tests"] * 2)):
            with self.assertRaises(ValueError):
                parse(json.dumps({**sample("passed"), key: value}))

    def test_changed_file_and_missing_observation(self):
        records, log = {}, []
        for stage, outcome in (("Iter_00", "passed"), ("Iter_01", "failed"), ("target", "passed")):
            report = sample(outcome)
            records[stage + "/test_report.json"] = json.dumps(report).encode()
            records[stage + "/code/tests/t.py"] = digest(b"unchanged")
            if stage != "target":
                log.append({"pytest": report["summary"], "gap": int(outcome == "failed")})
        records["iteration.jsonl"] = "\n".join(map(json.dumps, log))
        self.assertEqual(len(summarize("test", records, None)["matched"]), 1)
        records["target/code/tests/t.py"] = digest(b"changed")
        self.assertEqual(summarize("test", records, None)["matched"], [])
        log[1]["gap"] = -1
        records["iteration.jsonl"] = "\n".join(map(json.dumps, log))
        self.assertNotIn("matched", summarize("test", records, None))

    def test_sonnet_records(self):
        data = json.loads((HERE / "claude-sonnet-4.6.json").read_text())
        eligible = [r for r in data if r["nondecreasing"] and not r["missing"]]
        self.assertEqual((len(data), len(eligible)), (11, 9))
        self.assertEqual([r["task"] for r in eligible if r["matched"]], [AMARANTH])
        clean, = [r for r in eligible if r["task"] == CLEAN]
        self.assertTrue(clean["stable_test_tree"] and all(p["stable_ids"] and p["lost"] == 0 for p in clean["pairs"]))


if __name__ == "__main__":
    unittest.main()
