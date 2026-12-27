"""Read two or three pytest-json-report files. Emit no traceback or source code."""

import argparse, json, hashlib
from collections import Counter
from pathlib import Path


def validate_counts(exitcode, summary, counts):
    """Check row counts in both directions. Deselected items have no test row."""
    if type(exitcode) is not int or exitcode not in (0, 1):
        raise ValueError("expected a completed report with pytest exit code 0 or 1")
    if not isinstance(summary, dict) or "total" not in summary:
        raise ValueError("missing pytest summary or total")
    if any(type(n) is not int or n < 0 for n in summary.values()):
        raise ValueError("summary counts must be nonnegative integers")
    total = sum(counts.values())
    if not total or summary["total"] != total:
        raise ValueError("summary total does not match recorded tests")
    if "collected" in summary and summary["collected"] != total + summary.get("deselected", 0):
        raise ValueError("collected count does not match recorded and deselected tests")
    if counts.keys() & {"total", "collected", "deselected", "P", "F"}:
        raise ValueError("reserved name used as a test outcome")
    outcomes = summary.keys() - {"total", "collected", "deselected"}
    for key in outcomes | counts.keys():
        if summary.get(key, 0) != counts.get(key, 0):
            raise ValueError("outcome counts disagree with recorded tests")


def outcomes(report):
    """Index completed calls. Keep skipped tests and stage errors unclassified."""
    if not isinstance(report, dict) or not isinstance(report.get("tests"), list):
        raise ValueError("expected a pytest report with a test array")
    counts = Counter()
    result = {}
    for row in report["tests"]:
        if not isinstance(row, dict):
            raise ValueError("expected a test object")
        name, status = row.get("nodeid"), row.get("outcome")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("expected a nonblank node ID")
        if name in result:
            raise ValueError("duplicate node ID")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("missing test outcome")
        counts[status] += 1
        expected = {"setup": "passed", "call": status, "teardown": "passed"}
        regular = status in ("passed", "failed") and all(
            isinstance(row.get(phase), dict) and row[phase].get("outcome") == value
            for phase, value in expected.items()
        )
        result[name] = status if regular else None
    validate_counts(report.get("exitcode"), report.get("summary"), counts)
    return result


def read_outcomes(report, role):
    try:
        return outcomes(report)
    except ValueError as exc:
        raise ValueError(f"{role} report: {exc}") from exc


index = outcomes


def compare(before, after, target=None):
    a, b = read_outcomes(before, "before"), read_outcomes(after, "after")
    t = read_outcomes(target, "target") if target is not None else None
    ids = {n for n, v in a.items() if v == "passed"}
    if t is not None:
        ids = {n for n in ids if t.get(n) == "passed"}
    lost = {n for n in ids if b.get(n) == "failed"}
    kept = {n for n in ids if b.get(n) == "passed"}
    unknown = ids - lost - kept
    if len(ids) != len(kept) + len(lost) + len(unknown):
        raise ValueError("prior passes do not partition into the three outcomes")
    return dict(
        checked=len(ids),
        retained=len(kept),
        call_failures=len(lost),
        unobserved=len(unknown),
        roster_changed=a.keys() != b.keys(),
        failed_id_sha256=sorted(hashlib.sha256(n.encode()).hexdigest() for n in lost),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--target", type=Path)
    args = p.parse_args()
    reports = {}
    for label, path in vars(args).items():
        if path is None:
            continue
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            p.error(f"cannot read {label} as a JSON report")
        if not isinstance(report, dict):
            p.error(f"expected a JSON object for {label}")
        reports[label] = report
    try:
        result = compare(**reports)
    except ValueError as error:
        p.error(str(error))
    print(json.dumps(result, indent=2))
