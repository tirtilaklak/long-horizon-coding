"""Verify six compressed archive pins. Inspect selected states without extracting source."""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import libarchive
from persistence import HERE, ROOT, digest, render, rows, tree

sys.path.insert(0, str(ROOT))
import scan

SIXTH = "claude-sonnet-4.6"


def inspect(entries, model):
    wanted = defaultdict(list)
    for r in rows("followup/sample.csv"):
        if r["model"] == model:
            for role in ("before", "after", "target"):
                stage = r.get(role, "target")
                wanted[r["task"], stage].append((role, r))
    files = defaultdict(dict)
    reports, commands = {}, {}
    extra = defaultdict(int)
    for entry in entries:
        parts = entry.pathname.split("/", 3)
        if len(parts) != 4 or parts[0] != model or entry.isdir:
            continue
        key = task, stage = tuple(parts[1:3])
        path = parts[3]
        if key not in wanted:
            continue
        if path.startswith("code/"):
            if not entry.isfile or entry.islnk:
                extra[key] += 1
                continue
            name = path[5:]
            if name in files[key]:
                raise ValueError("Duplicate source path")
            h = hashlib.sha256()
            for block in entry.get_blocks():
                h.update(block)
            files[key][name] = h.hexdigest()
        elif path in ("test_report.json", "test_result.json"):
            table = reports if path == "test_report.json" else commands
            if key in table:
                raise ValueError("Duplicate report")
            raw = b"".join(entry.get_blocks())
            obj = json.loads(raw)
            if table is reports:
                table[key] = (hashlib.sha256(raw).hexdigest(), bool(obj.get("environment")),
                              scan.compact(obj))
            else:
                args = obj["args"]
                if not isinstance(args, list) or "pytest" not in args:
                    raise ValueError("Unexpected command")
                table[key] = (args[args.index("pytest"):], obj["returncode"])
    for key, refs in sorted(wanted.items()):
        task, stage = key
        code = files[key]
        py = {p: h for p, h in code.items() if p.endswith(".py")}
        report, environment, calls = reports[key]
        args, status = commands[key]
        if status != calls["exitcode"] or calls["duplicate"]:
            raise ValueError("Inconsistent evidence")
        lookup = {digest(n): n for n in calls["tests"]}
        for role, r in refs:
            n = lookup[r["id_sha256"]]
            expected = "F" if role == "after" and r["kind"] == "loss" else "P"
            if (tree({"files": py}) != r[role + "_tree"] or calls["tests"][n] != expected
                    or code.get(n.split("::", 1)[0]) != r["file_sha256"]):
                raise ValueError("Sample differs from archive")
        yield dict(model=model, task=task, stage=stage, uses=len(refs), regular=len(code),
                   other=extra[key], python=len(py), regular_tree=tree({"files": code}),
                   report_sha256=report, environment_nonempty=int(environment),
                   pytest_sha256=digest(json.dumps(args, separators=(",", ":"))))


def read(path):
    spec = next(r for r in rows("followup/archives.csv")[:6] if r["name"] == path.name)
    with path.open("rb") as f:
        if (path.stat().st_size != int(spec["bytes"])
                or hashlib.file_digest(f, "sha256").hexdigest() != spec["sha256"]):
            raise ValueError("Archive does not match pin")
    model = path.name.removesuffix(".tar.zst")
    with libarchive.file_reader(str(path)) as entries:
        if model == SIXTH:
            if scan.scan_entries(entries, path.parent / model) != 100:
                raise ValueError("Incomplete sixth archive")
            return []
        return list(inspect(entries, model))


def image_pins(metadata):
    """Read the pinned base-image listing, without pulling any image."""
    entries = {r["path"]: r for r in metadata if r["path"].endswith("/image.tar.gz")}
    for task in sorted({r["task"] for r in rows("followup/sample.csv")}):
        entry = entries[f"data/{task}/image.tar.gz"]
        if entry["size"] != entry["lfs"]["size"]:
            raise ValueError("Inconsistent image metadata")
        yield dict(task=task, bytes=entry["size"], lfs_sha256=entry["lfs"]["oid"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--images", type=Path, help="SWE-CI tree metadata JSON")
    args = parser.parse_args()
    if args.images:
        images = render(list(image_pins(json.loads(args.images.read_bytes())))).encode()
        if images != (HERE / "base-images.csv").read_bytes():
            raise SystemExit("Base image listing changed")
    coverage = []
    for archive in rows("followup/archives.csv")[:6]:
        coverage.extend(read(args.folder / archive["name"]))
        print(archive["name"], "verified", flush=True)
    target = HERE / "states.csv"
    encoded = render(coverage).encode()
    if args.write:
        target.write_bytes(encoded)
    elif target.read_bytes() != encoded:
        raise SystemExit("State inventory changed")
