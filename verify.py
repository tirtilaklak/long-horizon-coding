"""Check released ledgers without network access or Python dependencies."""

from pathlib import Path
import csv, json, hashlib, collections

ROOT = Path(__file__).resolve().parent


def check():
    def read(name):
        with (ROOT / "results" / name).open(newline="") as f:
            return list(csv.DictReader(f))

    runs = read("runs.csv")
    events = read("witnesses.csv")

    def tag(r):
        return (r["model"], r["task"])

    assert len(runs) == len(set(map(tag, runs))) == 500
    assert len(set(r["task"] for r in runs)) == 100
    keys = {(tag(r), r["after"], r["id_sha256"]) for r in events}
    assert len(keys) == len(events) == 322
    by = collections.Counter(tag(r) for r in events)
    assert len(by) == 75
    stat = json.loads((ROOT / "results/summary.json").read_text())
    assert len({(tag(r), r["id_sha256"]) for r in events}) == 246
    assert len({tag(r) for r in events if r["final_pass"] == "0"}) == 2
    assert len({(tag(r), r["after"]) for r in events}) == 145
    for r in runs:
        c = list(map(int, r["counts"].split()))
        assert int(r["zero"]) == int(c == sorted(c))
        if r["zero"] == "1":
            assert int(r["events"]) == by[tag(r)]
            assert int(r["strict"]) == int(by[tag(r)] > 0)
            assert int(r["missing"]) == 0
        else:
            assert not r["strict"] and not by[tag(r)]
    for name, s in stat.items():
        group = [r for r in runs if name in ("all", r["model"])]
        for field in [
            "zero",
            "zrr",
            "strict",
            "events",
            "paired",
            "stable_pairs",
            "tree_loss",
            "unrecovered",
            "reference_path",
        ]:
            assert sum(int(r[field] or 0) for r in group) == s[field]
    for r in read("leave_one_out.csv"):
        keep = [x for x in runs if x["repository"] != r["omitted"] and x["zero"] == "1"]
        assert len(keep) == int(r["zero"])
        assert sum(int(x["strict"]) for x in keep) == int(r["strict"])
    print(
        "500 runs | 345 count-positive | 75 affected | 322 events | 73 with full final recovery"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    check()
