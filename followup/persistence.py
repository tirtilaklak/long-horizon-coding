"""Reconstruct matched losses and freeze one matched pair per available repository."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def tree(stage):
    return digest(json.dumps(stage["files"], sort_keys=True, separators=(",", ":")))


def rows(name):
    with (ROOT / name).open(newline="", encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def validate(stage):
    calls = stage["tests"]
    counts = Counter({"P": "passed", "F": "failed"}.get(v, v) for v in calls.values())
    summary = stage["summary"]
    reported = {k: v for k, v in summary.items() if k not in {"total", "collected", "deselected"}}
    if (stage["duplicate"] != 0 or not calls or stage["exitcode"] not in (0, 1)
            or any(not n.strip() for n in calls) or counts != reported or counts != stage["counts"]
            or len(calls) != summary["total"]
            or summary.get("collected", len(calls)) != len(calls) + summary.get("deselected", 0)):
        raise ValueError("Unusable report")
    return {n for n, v in calls.items() if v in ("P", "passed")}


def follow(stage, node, file_hash):
    if stage is None:
        return "end"
    if stage["files"].get(node.split("::", 1)[0]) != file_hash:
        return "unknown"
    return {"P": "pass", "F": "fail"}.get(stage["tests"].get(node), "unknown")


def clean(left, right):
    """Require a fixed roster and normal retention of every previous pass."""
    return (left.keys() == right.keys() and "P" in left.values()
            and all(v != "passed" and (v != "P" or right[n] == "P") for n, v in left.items()))


def transitions(cache, run, raw, witnesses):
    model, task = run["model"], run["task"]
    with gzip.open(cache / model / (task + ".json.gz")) as stream:
        data = json.load(stream)
    counts = [r["pytest"].get("passed", 0) for r in data["log"]]
    gaps = [r["gap"] for r in data["log"]]
    if counts != list(map(int, raw["raw_counts"].split())) or gaps != list(map(int, raw["gaps"].split())):
        raise ValueError("Source sequence mismatch")
    capped = [min(n, counts[0] + gaps[0]) for n in counts]
    if capped != list(map(int, run["counts"].split())) or (sorted(capped) == capped) != (run["zero"] == "1"):
        raise ValueError("Eligibility mismatch")
    if run["zero"] != "1":
        return
    names = [f"Iter_{i:02}" for i in range(len(capped))]
    target = data["target"]
    reference = validate(target)
    trees = {s: tree(data[s]) for s in names + ["target"]}
    for i, stage in enumerate(names):
        if (data[stage]["summary"] != data["log"][i]["pytest"]
                or len(reference - validate(data[stage])) != gaps[i]):
            raise ValueError("Report and log disagree")
    for i, (a, b) in enumerate(pairwise(names)):
        left, right = data[a], data[b]
        first, second = left["tests"], right["tests"]
        slot = (model, task, a, b)
        losses = {}
        if first.keys() == second.keys():
            for n in first:
                if (first[n], second[n], target["tests"].get(n)) != ("P", "F", "P"):
                    continue
                path = n.split("::", 1)[0]
                h = target["files"].get(path)
                if h and h == left["files"].get(path) == right["files"].get(path):
                    losses[digest(n)] = (n, h)
        expected = witnesses.pop(slot, {})
        if {k: v[1] for k, v in losses.items()} != expected:
            raise ValueError(f"Losses disagree at {slot}")
        nxt = data[names[i+2]] if i + 2 < len(names) else None
        outcomes = Counter(follow(nxt, n, h) for n, h in losses.values())
        info = dict(model=model, task=task, repository=run["repository"], before=a, after=b,
                    raw_before=counts[i], raw_after=counts[i+1], flat=int(capped[i] == capped[i+1]),
                    before_tree=trees[a], after_tree=trees[b], target_tree=trees["target"],
                    losses=len(losses), next_pass=outcomes["pass"], next_fail=outcomes["fail"],
                    next_unknown=outcomes["unknown"], end=outcomes["end"])
        yield info, losses, (left, right, target) if clean(first, second) else None


def match(info, losses, control, states):
    """Pick a common test that passes in both control states and target."""
    if info["task"] != control["task"]:
        return None
    # Exclude a shared archived state. Baseline snapshots can recur across runs.
    if info["model"] == control["model"] and {info["before"], info["after"]} & {control["before"], control["after"]}:
        return None
    for key, (node, h) in sorted(losses.items()):
        if all(follow(s, node, h) == "pass" for s in states):
            return key, h
    return None


def select(candidates):
    selected = []
    for repo in sorted(candidates):
        def rank(pair):
            a, b, key, _ = pair
            return (a["flat"] != b["flat"], a["model"] != b["model"],
                    abs((a["raw_after"] - a["raw_before"]) - (b["raw_after"] - b["raw_before"])),
                    abs(a["raw_before"] - b["raw_before"]),
                    digest("|".join([a["task"], a["model"], a["before"], b["model"], b["before"], key])))
        loss, control, key, h = min(candidates[repo], key=rank)
        for kind, entry in [("loss", loss), ("control", control)]:
            selected.append(dict(kind=kind, id_sha256=key, file_sha256=h, **entry))
    return selected


def rebuild(cache):
    raw = {(r["model"], r["task"]): r for r in rows("supplement/raw_counts.csv")}
    witnesses = defaultdict(dict)
    for row in rows("results/witnesses.csv"):
        slot = tuple(row[k] for k in ("model", "task", "before", "after"))
        if row["id_sha256"] in witnesses[slot]:
            raise ValueError("Duplicate witness")
        witnesses[slot][row["id_sha256"]] = row["file_sha256"]
    runs = defaultdict(list)
    for r in rows("results/runs.csv"):
        runs[r["task"]].append(r)
    ledger, candidates = [], defaultdict(list)
    checked = clean_count = 0
    for task in sorted(runs):
        exposed, controls = [], []
        for r in runs[task]:
            for info, losses, states in transitions(cache, r, raw.pop((r["model"], task)), witnesses):
                checked += 1
                if losses:
                    ledger.append(info)
                    exposed.append((info, losses))
                elif states is not None:
                    clean_count += 1
                    controls.append((info, states))
        for case, losses in exposed:
            for control, states in controls:
                common = match(case, losses, control, states)
                if common:
                    candidates[case["repository"]].append((case, control, *common))
    if witnesses or raw:
        raise ValueError("Unused evidence")
    sample = select(candidates)
    return ledger, sample, checked, clean_count


def describe(ledger, sample, checked, clean_count):
    def stats(records):
        again = [r for r in records if r["next_fail"]]
        return dict(transitions=len(records), **{k: sum(r[k] for r in records) for k in
                    ["losses", "next_pass", "next_fail", "next_unknown", "end"]},
                    transitions_with_repeat=len(again),
                    runs_with_repeat=len({(r["task"], r["model"]) for r in again}),
                    repositories_with_repeat=len({r["repository"] for r in again}))

    pairs = list(zip(sample[::2], sample[1::2], strict=True))
    return dict(checked=checked, retained_all=clean_count, all=stats(ledger),
                excluding_bake=stats([r for r in ledger if r["repository"] != "ebodshojaei__bake"]),
                matched_repositories=len(pairs), same_model=sum(a["model"] == b["model"] for a, b in pairs),
                same_direction=sum(a["flat"] == b["flat"] for a, b in pairs),
                unmatched=sorted({r["repository"] for r in ledger} - {r["repository"] for r in sample}))


def render(records):
    out = io.StringIO()
    writer = csv.DictWriter(out, list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="private outputs of scan.py")
    parser.add_argument("--write", action="store_true", help="replace follow-up tables instead of comparing")
    result = parser.parse_args()
    data = rebuild(result.cache)
    report = json.dumps(describe(*data), indent=2) + "\n"
    for name, content in [("transitions.csv", render(data[0])), ("sample.csv", render(data[1])),
                          ("persistence.json", report)]:
        if result.write:
            (HERE / name).write_text(content, encoding="utf8")
        elif (HERE / name).read_bytes() != content.encode():
            raise SystemExit(f"Could not reproduce {name}")
    print(report, end="")
