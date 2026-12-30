"""Generate private reader packets and check operator-supplied rerun records."""
import argparse
import csv
import gzip
import json
import re
import secrets
from pathlib import Path

from persistence import digest, rows, tree, validate, follow


def packets(sample, cache, dest):
    dest.mkdir(mode=0o700, parents=False, exist_ok=False)
    rng = secrets.SystemRandom()
    pairs = list(zip(sample[::2], sample[1::2], strict=True))
    rng.shuffle(pairs)
    assignments = [i % 2 for i in range(len(pairs))]
    rng.shuffle(assignments)
    key, reruns = [], []
    bundles = {f"{arm}-{i}": [] for arm in ("totals", "history") for i in (1, 2)}
    for pair, flip in zip(pairs, assignments, strict=True):
        for j, r in enumerate(pair):
            with gzip.open(cache / r["model"] / (r["task"] + ".json.gz")) as stream:
                data = json.load(stream)
            a, b = data[r["before"]], data[r["after"]]
            t = data["target"]
            for stage, field in zip((a, b, t), ("before_tree", "after_tree", "target_tree"), strict=True):
                validate(stage)
                if tree(stage) != r[field]:
                    raise ValueError("Python inventory differs")
            if a["tests"].keys() != b["tests"].keys():
                raise ValueError("Changed test roster")
            node, = [n for n in a["tests"] if digest(n) == r["id_sha256"]]
            observed = [follow(stage, node, r["file_sha256"]) for stage in (a, b, t)]
            if observed != ["pass", "fail" if r["kind"] == "loss" else "pass", "pass"]:
                raise ValueError("Wrong focal test")
            ident = secrets.token_hex(12)
            reader = j ^ flip
            key.append(dict(case=ident, **r, totals=1+reader, history=2-reader))
            summary = dict(case=ident, before=a["summary"], after=b["summary"])
            bundles[f"totals-{1+reader}"].append(summary)
            # Random row numbers, no names, model, task, target or later observations.
            calls = [(a["tests"][n], b["tests"][n]) for n in a["tests"]]
            rng.shuffle(calls)
            bundles[f"history-{2-reader}"].append(dict(**summary, tests=calls))
            for i in range(1, 6):
                order = ["before", "after", "target"]
                rng.shuffle(order)
                for state in order:
                    reruns.append(dict(case=ident, repeat=i, state=state, tree=r[state+"_tree"],
                                       image="", instance="", report="", outcome="pending"))
    for name, bundle in bundles.items():
        rng.shuffle(bundle)
        (dest / (name + ".json")).write_text(json.dumps(bundle, indent=2) + "\n")
    rng.shuffle(key)
    for name, records in [("key", key), ("reruns", reruns)]:
        with (dest / (name + ".csv")).open("x", newline="") as stream:
            writer = csv.DictWriter(stream, list(records[0]))
            writer.writeheader()
            writer.writerows(records)


def score(key, records):
    """Validate operator attestations. A matching digest alone cannot prove isolation."""
    cases = {r["case"]: r for r in key}
    if len(cases) != len(key) or not cases:
        raise ValueError("Invalid case inventory")
    needed = {(c, str(i), s) for c in cases for i in range(1, 6) for s in ("before", "after", "target")}
    instances, reports, images, outcomes = set(), set(), {}, {}
    for row in records:
        c, i, s = (row[k] for k in ("case", "repeat", "state"))
        item = (c, i, s)
        if item not in needed or row["tree"] != cases[c][s+"_tree"]:
            raise ValueError("Unexpected, repeated or altered snapshot")
        needed.remove(item)
        image, instance, report, status = (row[k] for k in ("image", "instance", "report", "outcome"))
        if status not in {"pass", "fail", "missing", "invalid", "pending"}:
            raise ValueError("Unexpected result")
        if status in ("pass", "fail"):
            if (not all(re.fullmatch("[0-9a-f]{64}", d) for d in (report, image))
                    or not instance.strip() or instance in instances or report in reports
                    or images.setdefault(cases[c]["task"], image) != image):
                raise ValueError("Missing or reused evidence or changed image")
            instances.add(instance)
            reports.add(report)
        outcomes[item] = status
    if needed:
        raise ValueError("Incomplete schedule")
    result = {}
    for c in cases:
        values = [[outcomes[c, str(i), s] for i in range(1, 6)] for s in ("before", "after", "target")]
        if any(v not in ("pass", "fail") for group in values for v in group):
            result[c] = "unresolved"
        elif values == [["pass"] * 5, ["fail"] * 5, ["pass"] * 5]:
            result[c] = "repeatable loss"
        elif all(v == "pass" for group in values for v in group):
            result[c] = "retained"
        else:
            result[c] = "other"
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="private study directory")
    cli.add_argument("--prepare", type=Path, help="read compact cache to generate a new study")
    args = cli.parse_args()
    if args.prepare:
        packets(rows("followup/sample.csv"), args.prepare, args.directory)
    def read(name):
        with (args.directory / name).open(newline="") as f:
            return list(csv.DictReader(f))
    key = read("key.csv")
    sample = rows("followup/sample.csv")
    fields = list(sample[0])
    if sorted(tuple(r[k] for k in fields) for r in key) != sorted(tuple(r.values()) for r in sample):
        raise SystemExit("Key does not match the frozen sample")
    print(json.dumps(score(key, read("reruns.csv")), indent=2))
