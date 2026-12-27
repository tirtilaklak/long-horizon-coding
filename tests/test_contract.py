"""Exercise the same reports in the project and, when supplied, SWE-CI patch 02."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

from audit import valid
from paired_report import compare
from scan import compact
from test_report import report


def cases():
    yield "control", report("failed"), None
    for name, field, value, error in [
        ("interrupted", "exitcode", 2, "exit code"),
        ("missing row", "summary", {"failed": 1, "total": 2}, "total"),
        ("unsupported outcome count", "summary", {"failed": 1, "total": 1, "passed": 1}, "counts"),
    ]:
        yield name, report("failed") | {field: value}, error
    for label, value in [("empty", ""), ("whitespace", " \t")]:
        obj = report("failed")
        obj["tests"][0]["nodeid"] = value
        yield label, obj, "nonblank"
    obj = report("failed", "failed")
    obj["tests"][1] = deepcopy(obj["tests"][0])
    yield "repeated", obj, "duplicate"


class Contract(unittest.TestCase):
    def test_shared_cases(self):
        readers = {"standalone": lambda obj: compare(report("passed"), obj),
                   "scanner": lambda obj: valid(compact(obj))}
        if "swe_ci.transitions" in sys.modules:
            from swe_ci.transitions import compare as upstream
            readers["upstream"] = lambda obj: upstream(report("passed"), obj)
        for name, obj, error in cases():
            for reader, run in readers.items():
                with self.subTest(case=name, reader=reader):
                    if error:
                        with self.assertRaisesRegex(ValueError, error):
                            run(obj)
                    else:
                        value = run(obj)
                        if reader != "scanner":
                            self.assertEqual(value.get("failed_calls", value.get("call_failures")), 1)
        print(f"{len(readers)} readers × {len(list(cases()))} shared cases")

    def test_target_and_baseline_validation(self):
        for label, obj, error in cases():
            if error:
                for position in ("before", "after", "target"):
                    kwargs = dict(before=report("passed"), after=report("failed"), target=report("passed"))
                    kwargs[position] = obj
                    with self.subTest(label=label, position=position), self.assertRaisesRegex(
                        ValueError, position + " report: .*" + error
                    ):
                        compare(**kwargs)

    def test_mixed_observations(self):
        before = report(*(["passed"] * 5))
        after = report("passed", "failed", "skipped", "failed")
        after["tests"][3]["setup"] = None
        after["summary"].update(collected=5, deselected=1, error=0)
        valid(compact(after))
        item = compare(before, after)
        self.assertEqual([item[k] for k in ("retained", "call_failures", "unobserved")], [1, 1, 3])
        self.assertEqual(item["checked"], item["retained"]+item["call_failures"]+item["unobserved"])


if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve() / "src"))
    import swe_ci.transitions
    unittest.main()
