"""Compare the next recorded call after a loss and a matched clean transition."""
import argparse
import gzip
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from persistence import HERE, ROOT, clean, digest, follow, render, rows

SIXTH = "claude-sonnet-4.6"
BAKE = "ebodshojaei__bake"


def choose(a, options):
    """Options already share task, test ID and test file. Never rank by next result."""
    def rank(b):
        return (a["flat"] != b["flat"], a["model"] != b["model"],
                abs(a["gain"] - b["gain"]), abs(a["start"] - b["start"]),
                abs(a["i"] - b["i"]), b["model"], b["i"])
    usable = [b for b in options if a["model"] != b["model"] or abs(a["i"] - b["i"]) >= 3]
    return min(usable, key=rank, default=None)


def match(histories, events):
    for w in events:
        model, task = w["model"], w["task"]
        node = histories[model]["lookup"][w["id_sha256"]]
        h = w["file_sha256"]
        a = histories[model]["steps"][int(w["before"][5:])]
        record = {k: w[k] for k in ("repository", "task", "model", "before", "id_sha256", "file_sha256")}
        record.update(flat=int(a["flat"]), start=a["start"], gain=a["gain"],
                      control_model="", control_before="", control_flat="", control_start="",
                      control_gain="", loss_next="", control_next="", status="end")
        if a["next"] is None:
            yield record
            continue
        options = []
        for history in histories.values():
            for b in history["steps"]:
                if (b["clean"] and b["next"] is not None
                        and all(follow(s, node, h) == "pass" for s in b["states"])):
                    options.append(b)
        b = choose(a, options)
        if b is None:
            record["status"] = "overlap" if options else "no_eligible_control"
        else:
            x, y = (follow(s["next"], node, h) for s in (a, b))
            record.update(control_model=b["model"], control_before=f'Iter_{b["i"]:02}',
                          control_flat=int(b["flat"]), control_start=b["start"], control_gain=b["gain"],
                          loss_next=x, control_next=y,
                          status="unknown" if "unknown" in (x, y) else "paired")
        yield record


def rebuild(cache, sixth):
    sys.path.insert(0, str(ROOT))
    from audit import audit
    published = rows("results/runs.csv")
    models = [SIXTH] if sixth else sorted({r["model"] for r in published})
    totals = Counter()
    ledger, contrasts, witnesses = [], [], []
    for task in sorted({r["task"] for r in published}):
        histories, selected = {}, []
        for model in models:
            with gzip.open(cache / model / (task + ".json.gz")) as f:
                d = json.load(f)
            run, events = audit(model, task, d)
            ledger.append(run)
            witnesses.extend(events)
            totals.update(runs=1, eligible=run["zero"], affected=run["strict"], losses=len(events))
            if not run["zero"]:
                for k in "paired stable_pairs any_call strict events tree_loss fixed_path reference_path initial_loss unrecovered increasing flat".split():
                    run[k] = ""
                continue
            capped = list(map(int, run["counts"].split()))
            steps, lookup = [], {}
            for i in range(len(capped) - 1):
                left, right = d[f"Iter_{i:02}"], d[f"Iter_{i+1:02}"]
                start = left["summary"].get("passed", 0)
                steps.append(dict(model=model, i=i, start=start,
                                  gain=right["summary"].get("passed", 0) - start,
                                  flat=capped[i] == capped[i+1], states=(left, right, d["target"]),
                                  clean=clean(left["tests"], right["tests"]), next=d.get(f"Iter_{i+2:02}")))
            if events:
                lookup = {digest(n): n for n in d["target"]["tests"]}
            histories[model] = dict(lookup=lookup, steps=steps)
            selected.extend(events)
        contrasts.extend(match(histories, selected))
    if not sixth:
        def canonical(records):
            return sorted(tuple(sorted((k, str(v)) for k, v in r.items())) for r in records)
        if canonical(ledger) != canonical(published) or canonical(witnesses) != canonical(rows("results/witnesses.csv")):
            raise ValueError("Original runs or events changed")
    return contrasts, totals, ledger


def stats(pairs):
    if not pairs:
        return {"n": 0}
    diff = defaultdict(list)
    outcomes = Counter()
    controls = defaultdict(list)
    loss_steps, control_steps = set(), set()
    for r in pairs:
        x, y = r["loss_next"] == "fail", r["control_next"] == "fail"
        outcomes[x, y] += 1
        diff[r["repository"]].append(int(x) - int(y))
        control = tuple(r[k] for k in ("task", "control_model", "control_before", "id_sha256"))
        controls[control].append(int(x) - int(y))
        if x:
            loss_steps.add((r["task"], r["model"], r["before"]))
        if y:
            control_steps.add(control[:3])
    values = [mean(diff[k]) for k in sorted(diff)]
    rng = random.Random(20261230)
    draws = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(20000))
    a, b, both = outcomes[True, False], outcomes[False, True], outcomes[True, True]
    return dict(n=len(pairs), repositories=len(diff), unique_control_tests=len(controls),
                loss_fail=a+both, control_fail=b+both, loss_only=a, control_only=b, both=both,
                loss_steps_with_failure=len(loss_steps), control_steps_with_failure=len(control_steps),
                largest_control_reuse=max(map(len, controls.values())),
                posthoc_equal_control_difference=round(mean(mean(s) for s in controls.values()), 6),
                pooled_difference=round((a-b)/len(pairs), 6),
                repository_difference=round(mean(values), 6),
                repository_interval=[round(draws[i], 6) for i in (499, 19499)])


def calibration(train, test):
    if not test["n"]:
        return None
    pred = [train[k]/train["n"] for k in ("loss_fail", "control_fail")]
    obs = [test[k]/test["n"] for k in ("loss_fail", "control_fail")]

    def brier(probs):
        return mean(p*p - 2*p*y + y for p, y in zip(probs, obs, strict=True))

    return dict(predicted=[round(x, 6) for x in pred], observed=[round(x, 6) for x in obs],
                brier=round(brier(pred), 6), pooled_brier=round(brier([mean(pred)]*2), 6))


def summarize(ledger):
    prefix = {r["task"] for r in json.loads((HERE / (SIXTH + ".json")).read_text())}
    result = {}
    for name in ("original", "sixth", "sixth_without_prefix"):
        group = [r for r in ledger if (name == "original") == (r["model"] != SIXTH)
                 and (name != "sixth_without_prefix" or r["task"] not in prefix)]
        matched = [r for r in group if r["status"] == "paired"]
        result[name] = dict(flow=dict(sorted(Counter(r["status"] for r in group).items())),
                            all=stats(matched),
                            excluding_bake=stats([r for r in matched if r["repository"] != BAKE]),
                            same_model_direction=stats([r for r in matched if r["model"] == r["control_model"]
                                                       and r["flat"] == r["control_flat"]]))
        if name != "original":
            result[name]["calibration"] = calibration(result["original"]["all"], result[name]["all"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("--sixth-cache", type=Path)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    main, original, _ = rebuild(args.cache, False)
    extra, sixth, runs = rebuild(args.sixth_cache or args.cache, True)
    analysis = summarize(main + extra)
    analysis["archives"] = dict(original=original, sixth=sixth)
    report = json.dumps(analysis, indent=2, sort_keys=True) + "\n"
    for name, content in (("matched.csv", render(main + extra)), ("sixth.csv", render(runs)),
                          ("matched.json", report)):
        if args.write:
            (HERE / name).write_bytes(content.encode())
        elif (HERE / name).read_bytes() != content.encode():
            raise SystemExit(f"Could not reproduce {name}")
    print(report, end="")
