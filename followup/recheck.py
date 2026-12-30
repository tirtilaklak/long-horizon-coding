"""Rebuild the archived counts and estimate sensitivity to the mix of tasks."""
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def bootstrap(cohort, group):
    # Every model on a task stays together. Recompute the ratio in each draw.
    totals = defaultdict(lambda: [0, 0])
    for row in cohort:
        pair = totals[row[group]]
        pair[0] += int(row["strict"])
        pair[1] += 1
    units = [totals[key] for key in sorted(totals)]
    rng = random.Random(20261230)
    draws = []
    for _ in range(20000):
        hits, size = map(sum, zip(*rng.choices(units, k=len(units))))
        draws.append(hits / size)
    draws.sort()
    return dict(clusters=len(units), lower=round(draws[499], 6), upper=round(draws[19499], 6))


def analysis():
    hashes = {path: sha for sha, path in (s.split() for s in (ROOT / "checksums.sha256").read_text().splitlines())}
    hashes["followup/archives.csv"] = "544b2cdbadb406b54c3f2b74d6f4b37831a5bb4ac5d10328a42de9cb3f1948d3"
    for path in ("inputs.json", "results/runs.csv", "results/witnesses.csv",
                 "supplement/raw_counts.csv", "examples/bake/stages.csv", "followup/archives.csv"):
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(f"Source changed: {path}")
    sources = rows(HERE / "archives.csv")
    if {a["name"]: dict(bytes=int(a["bytes"]), sha256=a["sha256"]) for a in sources[:5]} != json.loads((ROOT / "inputs.json").read_text()):
        raise ValueError("Unexpected archive selection")
    runs = rows(ROOT / "results/runs.csv")
    witnesses = rows(ROOT / "results/witnesses.csv")
    events = defaultdict(list)
    for e in witnesses:
        events[e["model"], e["task"]].append(e)
    raw = {(r["model"], r["task"]): r for r in rows(ROOT / "supplement/raw_counts.csv")}
    cohort = []
    for r in runs:
        key = r["model"], r["task"]
        observation = raw.pop(key)
        values = list(map(int, observation["raw_counts"].split()))
        cap = values[0] + int(observation["gaps"].split()[0])
        clipped = [min(v, cap) for v in values]
        eligible = clipped == sorted(clipped)
        if eligible != (r["zero"] == "1") or clipped != list(map(int, r["counts"].split())):
            raise ValueError(f"Count mismatch {key}")
        if not eligible:
            continue
        losses = events.pop(key, [])
        if (len(losses), bool(losses), any(e["final_pass"] == "0" for e in losses)) != (
                int(r["events"]), int(r["strict"]), int(r["unrecovered"])):
            raise ValueError(f"Event mismatch {key}")
        cohort.append(r)
    if raw or events:
        raise ValueError("Unmatched rows")

    def rate(group):
        return [sum(int(r["strict"]) for r in group), len(group)]

    bake = rows(ROOT / "examples/bake/stages.csv")
    repeated = defaultdict(list)
    for row in bake:
        if row["stage"] != "target":
            repeated[row["archive"], row["python_tree_sha256"]].append(row)
    repeats = []
    for (model, tree), records in sorted(repeated.items()):
        if len(records) < 2:
            continue
        fields = "passed failed world hello comments edges mixed insertion detection".split()
        patterns = {tuple(r[k] for k in fields) for r in records}
        repeats.append(dict(model=model, tree=tree, stages=[r["stage"] for r in records], patterns=len(patterns)))

    # Compare the alternative parser with the published IDs on overlapping runs.
    replay = {}
    for model in ("claude-opus-4.6", "claude-sonnet-4.6"):
        records = json.loads((HERE / (model + ".json")).read_text())
        complete = [r for r in records if not r["missing"]]
        eligible = [r for r in complete if r["nondecreasing"]]
        replay[model] = dict(tasks=len(records), complete=len(complete),
                             reports=sum(len(r["reports"]) for r in complete),
                             eligible=len(eligible), affected=sum(bool(r["matched"]) for r in eligible))
        if model == "claude-opus-4.6":
            for r in complete:
                old, = [a for a in runs if a["model"] == model and a["task"] == r["task"]]
                if r["nondecreasing"] != (old["zero"] == "1"):
                    raise ValueError("Eligibility mismatch")
                if not r["nondecreasing"]:
                    continue
                actual = sorted((e["before"], e["after"], hashlib.sha256(e["node"].encode()).hexdigest(),
                                 e["file_sha256"], e["final"] == "passed") for e in r["matched"])
                expected = sorted((e["before"], e["after"], e["id_sha256"], e["file_sha256"],
                                   e["final_pass"] == "1") for e in witnesses
                                  if e["model"] == model and e["task"] == r["task"])
                if actual != expected:
                    raise ValueError("Opus witness mismatch")

    return dict(prefix_replay=replay, archives=len(sources), archive_bytes=sum(int(a["bytes"]) for a in sources),
                selected_bytes=sum(int(a["bytes"]) for a in sources[:5]), runs=len(runs),
                main=rate(cohort), task=bootstrap(cohort, "task"), repository=bootstrap(cohort, "repository"),
                raw_nondecreasing=rate([r for r in cohort if r["raw_monotone"] == "1"]),
                stable_tests_including_target=rate([r for r in cohort if r["reference_path"] == "1"]),
                excluding_bake=rate([r for r in cohort if r["repository"] != "ebodshojaei__bake"]),
                flat_only=sum(int(r["flat"]) > 0 for r in cohort), losses=len(witnesses),
                unrecovered=sum(int(r["unrecovered"]) for r in cohort), bake_repeated_python_trees=repeats)


if __name__ == "__main__":
    answer = analysis()
    if answer != json.loads((HERE / "results.json").read_text()):
        raise SystemExit("The published follow-up did not reproduce")
    print(json.dumps(answer, indent=2))
