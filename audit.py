"""Compare the public pass-count flag with matched pytest observations."""

import argparse, csv, gzip, hashlib, json
from pathlib import Path

from itertools import pairwise
from collections import Counter
from paired_report import validate_counts
from scan import MANIFEST, ROOT
import orjson


def score(log):
    """Public Zero_reg. and ZRR. Padding repeats the last value so cannot affect either."""
    initial = log[0]["pytest"].get("passed", 0)
    cap = initial + log[0]["gap"]
    counts = [initial] + [
        min(cap, max(0, r["pytest"].get("passed", 0))) for r in log[1:21]
    ]
    zero = all(b >= a for a, b in pairwise(counts))
    return counts, int(zero), int(zero and max(counts) == cap)


def passed(report):
    return {n for n, v in report["tests"].items() if v in ("P", "passed")}


def valid(report):
    """Check the compacted outcomes independently of the archived summary."""
    if not isinstance(report, dict) or not isinstance(report.get("tests"), dict):
        raise ValueError("missing compact test records")
    if type(report.get("duplicate")) is not int or report["duplicate"] != 0:
        raise ValueError("duplicate or unverifiable node ID")
    counts = Counter()
    for name, status in report["tests"].items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("expected a nonblank node ID")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("missing test outcome")
        counts[{"P": "passed", "F": "failed"}.get(status, status)] += 1
    if dict(counts) != report.get("counts"):
        raise ValueError("compact outcome counts disagree with test rows")
    validate_counts(report.get("exitcode"), report.get("summary"), counts)


def align(d):
    """Match retained states in order. No report is imputed for a failed attempt."""
    target = d["target"]
    try:
        valid(target)
    except ValueError as exc:
        raise ValueError(f"target report: {exc}") from exc
    tp = passed(target)
    names = sorted(n for n, r in d.items() if n.startswith("Iter_") and "tests" in r)
    good = [i for i, r in enumerate(d["log"]) if r["gap"] != -1]
    pairs = []
    for i, name in zip(good, names, strict=True):
        row, rep = d["log"][i], d[name]
        try:
            valid(rep)
        except ValueError as exc:
            raise ValueError(f"{name} report: {exc}") from exc
        if row["pytest"] != rep["summary"] or row["gap"] != len(tp - passed(rep)):
            raise ValueError("cannot link iteration to report")
        pairs.append((i, name, rep))
    return pairs


def tree(r):
    return {k: v for k, v in r["files"].items() if k.startswith("tests/")}


def witness(a, b, t, n):
    """Assumes validated unique IDs in all three reports."""
    f = n.split("::", 1)[0]
    h = a["files"].get(f)
    return bool(
        a["tests"].get(n) == "P"
        and b["tests"].get(n) == "F"
        and t["tests"].get(n) == "P"
        and a["tests"].keys() == b["tests"].keys()
        and h
        and h == b["files"].get(f) == t["files"].get(f)
    )


def audit(model, task, d):
    log = d["log"]
    if not (2 <= len(log) <= 21 and log[0]["gap"] >= 0):
        raise ValueError("unexpected log length or missing baseline")
    counts, zero, zrr = score(log)
    base = dict(model=model, task=task, repository="__".join(task.split("__")[:2]))
    missing = sum(r["gap"] == -1 for r in log)
    row = dict(
        **base,
        attempts=len(log) - 1,
        missing=missing,
        zero=zero,
        zrr=zrr,
        counts=" ".join(map(str, counts)),
        paired=0,
        stable_pairs=0,
        any_call=0,
        strict=0,
        events=0,
        tree_loss=0,
        fixed_path=0,
        reference_path=0,
        initial_loss=0,
        unrecovered=0,
        increasing=0,
        flat=0,
    )
    raw = [r["pytest"].get("passed", 0) for r in log]
    row["raw_monotone"] = int(raw == sorted(raw))
    row["raw_rising"] = int(all(y > x for x, y in pairwise(raw)))
    row["final_gap"] = log[-1]["gap"]
    if not zero:
        # Prevent unchecked runs being read as true negatives in the public ledger.
        return row, []
    pairs = align(d)
    if missing or [s[1] for s in pairs] != [f"Iter_{i:02}" for i in range(len(log))]:
        raise ValueError("unexpected gap or index mismatch in primary group")
    if any(r["summary"].get("passed", 0) != len(passed(r)) for _, _, r in pairs):
        raise ValueError("passing count mismatch")
    t = d["target"]
    first = pairs[0][2]
    final = pairs[-1][2]
    row["fixed_path"] = int(
        all(
            x["tests"].keys() == first["tests"].keys() and tree(x) == tree(first)
            for _, _, x in pairs
        )
    )
    row["reference_path"] = int(
        bool(row["fixed_path"])
        and first["tests"].keys() == t["tests"].keys()
        and tree(first) == tree(t)
    )
    cases = []
    for (i, na, a), (j, nb, b) in pairwise(pairs):
        row["paired"] += 1
        row["stable_pairs"] += int(a["tests"].keys() == b["tests"].keys())
        calls = sorted(
            n for n, v in b["tests"].items() if v == "F" and a["tests"].get(n) == "P"
        )
        if calls:
            row["any_call"] = 1
        strict = [n for n in calls if witness(a, b, t, n)]
        if not strict:
            continue
        extra = (
            bool(tree(a))
            and tree(a) == tree(b) == tree(t)
            and t["tests"].keys() == b["tests"].keys()
        )
        row["tree_loss"] |= int(extra)
        row["strict"] = 1
        row["events"] += len(strict)
        row["increasing" if counts[j] > counts[i] else "flat"] += 1
        for n in strict:
            initial = first["tests"].get(n) == "P"
            last = final["tests"].get(n) == "P"
            row["initial_loss"] |= int(initial)
            row["unrecovered"] |= int(not last)
            cases.append(
                dict(
                    **base,
                    before=na,
                    after=nb,
                    passes_before=counts[i],
                    passes_after=counts[j],
                    id_sha256=hashlib.sha256(n.encode()).hexdigest(),
                    file_sha256=b["files"][n.split("::", 1)[0]],
                    tree_match=int(extra),
                    initial_pass=int(initial),
                    final_pass=int(last),
                )
            )
    return row, cases


def summarize(rows):
    counts = {
        k: sum(r[k] for r in rows)
        for k in "attempts missing zero zrr paired stable_pairs any_call strict events tree_loss fixed_path reference_path initial_loss unrecovered increasing flat".split()
    }
    clean = [r for r in rows if r["zero"]]
    counts.update(
        n=len(rows),
        tasks=len(set(r["task"] for r in rows)),
        clean_tasks=len(set(r["task"] for r in clean)),
        loss_tasks=len(set(r["task"] for r in clean if r["strict"])),
        repos=len(set(r["repository"] for r in clean)),
        loss_repos=len(set(r["repository"] for r in clean if r["strict"])),
        reference_losses=sum(r["strict"] * r["reference_path"] for r in clean),
        fixed_losses=sum(r["strict"] * r["fixed_path"] for r in clean),
        raw_monotone=sum(r["raw_monotone"] for r in clean),
        raw_losses=sum(r["raw_monotone"] * r["strict"] for r in clean),
        rising=sum(r["raw_rising"] for r in clean),
        rising_losses=sum(r["raw_rising"] * r["strict"] for r in clean),
        single_step=sum(r["attempts"] == 1 for r in clean),
        single_losses=sum(r["attempts"] == 1 and r["strict"] for r in clean),
        zrr_losses=sum(r["strict"] * r["zrr"] for r in clean),
    )
    return counts


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(data, out, raw_counts=None):
    out.mkdir(parents=True, exist_ok=True)
    rows, events, sequences = [], [], []
    stats = {}
    for file in sorted(MANIFEST):
        model = file.removesuffix(".tar.zst")
        cohort = []
        for path in sorted((data / model).glob("*.json.gz")):
            task = path.name.removesuffix(".json.gz")
            with gzip.open(path, "rb") as f:
                d = orjson.loads(f.read())
            try:
                r, w = audit(model, task, d)
            except Exception as e:
                raise ValueError(f"{model} {task}") from e
            if raw_counts is not None:
                log = d["log"]
                sequences.append(dict(
                    model=model,
                    task=task,
                    raw_counts=" ".join(str(row["pytest"].get("passed", 0)) for row in log),
                    gaps=" ".join(str(row["gap"]) for row in log),
                ))
            cohort.append(r)
            events.extend(w)
        if len(cohort) != 100 or (
            rows and [r["task"] for r in cohort] != [r["task"] for r in rows[:100]]
        ):
            raise ValueError("unexpected task inventory")
        stats[model] = summarize(cohort)
        print(model, stats[model], flush=True)
        rows.extend(cohort)
    stats["all"] = summarize(rows)
    print("all", stats["all"])
    dropped = []
    for repo in sorted(set(r["repository"] for r in rows)):
        keep = [r for r in rows if r["repository"] != repo]
        s = summarize(keep)
        dropped.append(dict(omitted=repo, strict=s["strict"], zero=s["zero"]))
    for r in rows:
        if not r["zero"]:
            for key in "paired stable_pairs any_call strict events tree_loss fixed_path reference_path initial_loss unrecovered increasing flat".split():
                r[key] = ""
    if raw_counts is not None:
        raw_counts.parent.mkdir(parents=True, exist_ok=True)
        write_csv(raw_counts, sequences)
    write_csv(out / "runs.csv", rows)
    write_csv(out / "witnesses.csv", events)
    write_csv(out / "leave_one_out.csv", dropped)
    (out / "summary.json").write_text(
        json.dumps(stats, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("--output", type=Path, default=ROOT / "results")
    p.add_argument("--raw-counts", type=Path, help="Separate CSV of uncapped totals and logged gaps")
    args = p.parse_args()
    main(args.data, args.output, args.raw_counts)
