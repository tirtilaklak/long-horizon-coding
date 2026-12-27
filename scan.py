"""Stream verified archives without unpacking any archived code to disk."""

from collections import Counter
from pathlib import Path
import hashlib, json, sys, re, gzip
import libarchive
import orjson

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "inputs.json").read_text())
BASE = "https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/resolve/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD/"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def compact(report):
    if not isinstance(report, dict) or not isinstance(report.get("tests"), list):
        raise ValueError("expected a pytest report with a test array")
    rows = report["tests"]
    if any(not isinstance(x, dict) or not isinstance(x.get("nodeid"), str)
           or not isinstance(x.get("outcome"), str) for x in rows):
        raise ValueError("expected test rows with node IDs and outcomes")
    ids = [x["nodeid"] for x in rows]
    outcomes = Counter(x["outcome"] for x in rows)
    simple = {}
    for x in rows:
        tag = x["outcome"]
        if tag in ("passed", "failed"):
            expected = {"setup": "passed", "call": tag, "teardown": "passed"}
            regular = all(
                isinstance(x.get(phase), dict) and x[phase].get("outcome") == value
                for phase, value in expected.items()
            )
            if regular:
                tag = "P" if tag == "passed" else "F"
        simple[x["nodeid"]] = tag
    return dict(
        summary=report.get("summary"),
        exitcode=report.get("exitcode"),
        duplicate=len(rows) - len(set(ids)),
        counts=dict(outcomes),
        tests=simple,
    )


def scan(path):
    desc = MANIFEST[path.name]
    with path.open("rb") as f:
        if (
            path.stat().st_size != desc["bytes"]
            or hashlib.file_digest(f, "sha256").hexdigest() != desc["sha256"]
        ):
            raise ValueError(f"Wrong archive {path}")
    with libarchive.file_reader(str(path)) as entries:
        count = scan_entries(entries, path.parent / path.name.removesuffix(".tar.zst"))
    print(path.name, count, "tasks", flush=True)


def scan_entries(entries, out):
    """Write compact data only. Streaming callers must quarantine it until digest verification."""
    out.mkdir(exist_ok=True)
    current, group, done = None, {}, set()

    def finish():
        if current:
            if current in done:
                raise ValueError(f"Non-contiguous task {current}")
            done.add(current)
            with gzip.open(out / (current + ".json.gz"), "wb", compresslevel=1) as f:
                f.write(orjson.dumps(group))

    for entry in entries:
        key = entry.pathname
        if not isinstance(key, str) or not key.endswith(
            (".py", "/test_report.json", "/iteration.jsonl")
        ):
            continue
        parts = key.split("/", 3)
        if len(parts) < 3 or parts[0] != out.name or not entry.isfile:
            continue
        task, stage = parts[1:3]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", task) or task in {".", ".."}:
            raise ValueError("Unsafe task identifier")
        if current != task:
            finish()
            current, group = task, {}

        def read():
            return b"".join(entry.get_blocks())

        if len(parts) == 3 and stage == "iteration.jsonl":
            if "log" in group:
                raise ValueError("duplicate log")
            group["log"] = [
                {"pytest": r["pytest"], "gap": r["gap"]}
                for r in (
                    orjson.loads(line)
                    for line in read().splitlines()
                    if line.strip()
                )
            ]
        elif len(parts) == 4 and (
            stage == "target" or re.fullmatch(r"Iter_[0-9]+", stage)
        ):
            item = group.setdefault(stage, {"files": {}})
            if parts[3] == "test_report.json":
                if "tests" in item:
                    raise ValueError("duplicate report")
                item.update(compact(orjson.loads(read())))
            elif parts[3].startswith("code/") and parts[3].endswith(".py"):
                name = parts[3][5:]
                if name in item["files"]:
                    raise ValueError("duplicate Python file")
                item["files"][name] = digest(read())
    finish()
    return len(done)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        scan(Path(name))
