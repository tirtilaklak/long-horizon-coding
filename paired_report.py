"""Read two or three pytest-json-report files. Emit no traceback or source code."""

import argparse, json, hashlib
from pathlib import Path


def index(report):
    tests = {}
    for node in report["tests"]:
        name = node["nodeid"]
        if name in tests:
            raise ValueError("Repeated node ID")
        status = node["outcome"]
        regular = (
            status in ("passed", "failed")
            and node.get("setup", {}).get("outcome") == "passed"
            and node.get("call", {}).get("outcome") == status
            and node.get("teardown", {}).get("outcome") == "passed"
        )
        tests[name] = status if regular else "unknown"
    return tests


def compare(before, after, target=None):
    a, b = index(before), index(after)
    t = index(target) if target is not None else None
    ids = {n for n, v in a.items() if v == "passed"}
    if t is not None:
        ids = {n for n in ids if t.get(n) == "passed"}
    lost = {n for n in ids if b.get(n) == "failed"}
    kept = {n for n in ids if b.get(n) == "passed"}
    unknown = ids - lost - kept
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
    read = lambda path: json.loads(path.read_text()) if path else None
    print(
        json.dumps(
            compare(read(args.before), read(args.after), read(args.target)), indent=2
        )
    )
