"""Read complete task groups from pinned archive prefixes. Never extract or run code."""
import argparse
import csv
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import tarfile
from itertools import pairwise

import zstandard

HERE = Path(__file__).resolve().parent
AMARANTH = "amaranth-lang__amaranth__46e0a0__a4402b"
CLEAN = "desgeeko__pdfsyntax__8fa6b3__a08472"
BAKE = "ebodshojaei__bake__cbb2b0__144d85"
PREFIX = {
    "claude-opus-4.6": "385039f9708b7fddaccfdc6b8ff8e6a58d47553ee6f0c5e52fa4deb3c23be4f0",
    "claude-sonnet-4.6": "538899f6c4043d7c165d4c722ccbab080b86e5fbde00e3c7db4544e104c13791",
}
LIMIT = 128 * 1024**2
WATCH = (
    "tests/test_hdl_ast.py::SignalTestCase::test_reset_shape_castable_const",
    "tests/test_hdl_dsl.py::DSLTestCase::test_Switch_enum",
)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def parse(blob):
    report = json.loads(blob)
    counts = Counter()
    calls = {}
    for row in report["tests"]:
        node, status = row["nodeid"], row["outcome"]
        if not node.strip() or node in calls or not status.strip():
            raise ValueError("Invalid or duplicate pytest row")
        counts[status] += 1
        phases = tuple(row.get(k, {}).get("outcome") for k in ("setup", "call", "teardown"))
        calls[node] = status if phases == ("passed", status, "passed") else None
    summary = report["summary"]
    if (report["exitcode"] not in (0, 1) or not calls or summary["total"] != len(calls)
            or summary["collected"] != len(calls) + summary.get("deselected", 0)
            or counts != {k: v for k, v in summary.items() if k not in ("total", "collected", "deselected")}):
        raise ValueError("Incomplete report")
    return calls, summary, report.get("environment")


def summarize(task, entries, save):
    log = [json.loads(line) for line in entries["iteration.jsonl"].splitlines() if line.strip()]
    passed = [row["pytest"].get("passed", 0) for row in log]
    cap = passed[0] + log[0]["gap"]
    clipped = [min(n, cap) for n in passed]
    result = dict(task=task, raw=passed, nondecreasing=(sorted(clipped) == clipped),
                  missing=sum(r["gap"] == -1 for r in log))
    if result["missing"]:
        result["status"] = "excluded, missing observation"
        return result
    steps = [f"Iter_{i:02}" for i in range(len(log))]
    stages = steps + ["target"]
    if {key.split("/")[0] for key in entries if key.endswith("/test_report.json")} != set(stages):
        raise ValueError(f"Unmatched report in {task}")
    reports, evidence = {}, {}
    for stage in stages:
        blob = entries[stage + "/test_report.json"]
        calls, summary, env = parse(blob)
        reports[stage] = calls
        evidence[stage] = dict(report_sha256=digest(blob), summary=summary, empty_environment=env == {})
        if task == AMARANTH:
            evidence[stage]["watch"] = {n: calls[n] for n in WATCH}
        if task == CLEAN:
            node = "tests/test_xref.py::Xref::test_xref_table"
            evidence[stage]["watch"] = {node: calls[node]}
        if save and task in (AMARANTH, BAKE, CLEAN):
            directory = save / task
            directory.mkdir(parents=True, exist_ok=True)
            with (directory / (stage + ".json")).open("xb") as f:
                f.write(blob)
    reference = {n for n, v in reports["target"].items() if v == "passed"}
    for stage, row in zip(steps, log, strict=True):
        actual = {n for n, v in reports[stage].items() if v == "passed"}
        if evidence[stage]["summary"] != row["pytest"] or len(reference - actual) != row["gap"]:
            raise ValueError(f"Report disagrees with log at {task}/{stage}")

    tests = [{k.split("/code/", 1)[1]: v for k, v in entries.items() if k.startswith(stage + "/code/tests/")} for stage in stages]
    result["stable_test_tree"] = bool(tests[0]) and all(t == tests[0] for t in tests)
    changes, losses = [], []
    for left, right in pairwise(steps):
        a, b = reports[left], reports[right]
        stable = a.keys() == b.keys()
        gains = sorted(n for n in a.keys() & b.keys() if (a[n], b[n]) == ("failed", "passed"))
        drops = sorted(n for n in a.keys() & b.keys() if (a[n], b[n]) == ("passed", "failed"))
        changes.append(dict(before=left, after=right, stable_ids=stable, gained=len(gains), lost=len(drops),
                            gains_sha256=digest(json.dumps(gains).encode()), failed_nodes=drops))
        for node in drops:
            key = "/code/" + node.split("::")[0]
            hashes = {entries.get(s + key) for s in (left, right, "target")}
            if stable and node in reference and None not in hashes and len(hashes) == 1:
                losses.append(dict(before=left, after=right, node=node, file_sha256=hashes.pop(),
                                   final=reports[steps[-1]].get(node)))
    result.update(reports=evidence, pairs=changes, matched=losses)
    return result


def read(path, model, save=None):
    # A full Qwen archive is optional for the Bake case only.
    bake = model == "qwen3.7-max"
    expected = json.loads((HERE.parent / "inputs.json").read_text())[model + ".tar.zst"] if bake else None
    with path.open("rb") as source:
        if bake:
            if path.stat().st_size != expected["bytes"] or hashlib.file_digest(source, "sha256").hexdigest() != expected["sha256"]:
                raise ValueError("Wrong Qwen archive")
        elif digest(source.read(LIMIT)) != PREFIX[model]:
            raise ValueError(f"Wrong prefix: {model}")
        source.seek(0)
        data = defaultdict(dict)
        with zstandard.ZstdDecompressor().stream_reader(source) as stream, tarfile.open(fileobj=stream, mode="r|") as tar:
            for member in tar:
                parts = member.name.split("/", 2)
                if len(parts) < 2 or parts[0] != model or not parts[1]:
                    continue
                task = parts[1]
                if bake and task != BAKE:
                    continue
                if not bake and task not in data and len(data) == 11:
                    break
                entries = data[task]
                if not member.isfile() or len(parts) != 3:
                    continue
                key = parts[2]
                code = "/code/" in key and key.endswith(".py")
                if not code and key != "iteration.jsonl" and not key.endswith("/test_report.json"):
                    continue
                if key in entries:
                    raise ValueError(f"Duplicate {key}")
                blob = tar.extractfile(member).read()
                entries[key] = digest(blob) if code else blob
    if len(data) != (1 if bake else 11):
        raise ValueError("Incomplete task groups")
    return [summarize(task, entries, save / model if save else None) for task, entries in data.items()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--save", type=Path, help="new local folder for original case reports")
    parser.add_argument("--bake", action="store_true", help="also read a full, verified Qwen archive")
    args = parser.parse_args()
    if args.save:
        args.save.mkdir()
    for model in PREFIX:
        records = read(args.directory / (model + ".tar.zst"), model, args.save)
        if records != json.loads((HERE / (model + ".json")).read_text()):
            raise SystemExit(f"Mismatch: {model}")
        print(model, len(records), "task records matched")
    if args.bake:
        model = "qwen3.7-max"
        record, = read(args.directory / (model + ".tar.zst"), model, args.save)
        with (HERE.parent / "examples/bake/stages.csv").open() as f:
            known = {r["stage"]: r["report_sha256"] for r in csv.DictReader(f) if r["archive"] == model}
        if {s: v["report_sha256"] for s, v in record["reports"].items()} != known:
            raise SystemExit("Bake reports differ")
        print(model, len(known), "Bake report digests matched")
