"""Bound recorded Build-to-Fix losses in published SWE-Chain counts."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("tp", "fn", "tn", "fp", "recovered", "unrecovered")
HEADER = ["chain", "configuration", "previous", "target", "N"] + [
    phase + "_" + name for phase in ("build", "fix") for name in FIELDS
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounds(n, groups):
    """Each group has (Build pass, Build negative, Fix pass, Fix negative)."""
    require(type(n) is int and n >= 0, "invalid target capacity")
    used = needed = upper = 0
    for g in groups:
        require(len(g) == 4 and all(type(i) is int and i >= 0 for i in g),
                "invalid group counts")
        a, b, c, d = g
        used += max(a + b, c + d)
        needed += max(a + b, c + d, a + d)
        upper += min(a, d)
    require(used <= n, "incompatible counts or reference universe")
    return max(0, needed - n), upper


def no_duplicate_keys(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate JSON key")
    return result


def oracle_counts(path):
    # Read only target reference JSONs. No code execution or extraction to disk.
    capacities = {}
    with tarfile.open(path, mode="r|gz") as tar:
        for item in tar:
            parts = item.name.split("/")
            if not item.isfile() or len(parts) != 5 or parts[1] != "oracle":
                continue
            _, _, chain, version, filename = parts
            if filename != f"v{version}_test_results.json":
                continue
            key = (chain, version)
            require(key not in capacities, "duplicate oracle file")
            record = json.load(tar.extractfile(item), object_pairs_hook=no_duplicate_keys)
            require(record["test_version"] == record["source_version"] == version,
                    f"wrong reference versions for {key}")
            capacities[key] = sum(r["status"] == "passed" for r in record["results"].values())
    return capacities


def phase_counts(row):
    values = tuple(row["classification"][k] for k in FIELDS)
    require(all(type(i) is int and i >= 0 for i in values), "invalid phase count")
    cur = row["curr_results"]
    require(sum(values) == row["evaluated"] == cur["total"], "inconsistent evaluated total")
    require(sum(values[::2]) == cur["passed"], "inconsistent pass total")
    require(sum(values[1::2]) == cur["failed"] + cur["error"], "inconsistent negative total")
    return values


def extract(directory):
    capacities = oracle_counts(directory / "original.tar.gz")
    pairs = []
    with zipfile.ZipFile(directory / "results.zip") as z:
        files = sorted(f for f in z.namelist() if f.startswith("results/") and f.endswith("/eval.json"))
        require(len(files) == len(set(files)) == 108, "unexpected results inventory")
        builds = 0
        for file in files:
            _, chain, cfg, _ = file.split("/")
            data = json.loads(z.read(file), object_pairs_hook=no_duplicate_keys)
            phases = {}
            for row in data["chain"]:
                key = (row["prev_version"], row["next_version"])
                step = phases.setdefault(key, {})
                phase = row["phase"]
                require(phase in ("build", "fix_1") and phase not in step,
                        f"unexpected or duplicate phase in {file}")
                step[phase] = phase_counts(row)
            for (prev, target), step in phases.items():
                require("build" in step, "unpaired Fix")
                builds += 1
                if "fix_1" in step:
                    pairs.append([chain, cfg, prev, target, capacities[chain, target],
                                  *step["build"], *step["fix_1"]])
    require(builds == 1395 and len(pairs) == 606, "unexpected number of records")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(sorted(pairs))
    return output.getvalue().encode("utf-8")


def summarize(data):
    rows = csv.reader(io.StringIO(data.decode("utf-8")))
    require(next(rows) == HEADER, "unexpected CSV header")
    labels = ("forced", "ruled_out", "unresolved")
    counts = {k: dict.fromkeys(labels, 0) for k in
              ("all_pairs", "rising", "flat", "falling", "nondecreasing",
               "full_capacity_nondecreasing")}
    seen = set()
    witnesses = []
    for row in rows:
        key = tuple(row[:4])
        require(len(row) == len(HEADER) and key not in seen, "invalid or duplicate pair")
        seen.add(key)
        n, *v = map(int, row[4:])
        build, fix = v[:6], v[6:]
        groups = [(*build[i:i+2], *fix[i:i+2]) for i in (0, 2, 4)]
        low, high = bounds(n, groups)
        label = "forced" if low > 0 else "ruled_out" if high == 0 else "unresolved"
        before, after = sum(build[::2]), sum(fix[::2])
        direction = "rising" if after > before else "flat" if after == before else "falling"
        counts["all_pairs"][label] += 1
        counts[direction][label] += 1
        if after >= before:
            counts["nondecreasing"][label] += 1
            full = sum(build) == sum(fix) == n
            if full:
                counts["full_capacity_nondecreasing"][label] += 1
            if low > 0:
                witnesses.append(dict(zip(HEADER[:4], key), build_pass=before,
                                      fix_pass=after, lower=low, upper=high,
                                      full_capacity=full))
    require(len(seen) == 606, "unexpected pair count")
    return {"pairs_sha256": hashlib.sha256(data).hexdigest(), "counts": counts,
            "forced_despite_nondecrease": witnesses}


def verified_inputs(directory, download):
    for name, spec in json.loads((HERE / "sources.json").read_text("utf-8")).items():
        path = directory / name
        if download:
            print("Downloading", name, flush=True)
            with urllib.request.urlopen(spec["url"], timeout=180) as r, path.open("xb") as f:
                shutil.copyfileobj(r, f)
        require(path.stat().st_size == spec["bytes"], f"wrong file size for {name}")
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                digest.update(chunk)
        require(digest.hexdigest() == spec["sha256"], f"wrong SHA-256 for {name}")
    return extract(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--download", action="store_true", help="download both pinned archives")
    src.add_argument("--from-dir", type=Path, help="directory with both pinned archives")
    parser.add_argument("--write", action="store_true", help="refresh the derived files from archives")
    args = parser.parse_args()
    data_path = HERE / "pairs.csv"
    result_path = HERE / "summary.json"
    if args.download:
        with tempfile.TemporaryDirectory() as d:
            data = verified_inputs(Path(d), True)
    elif args.from_dir:
        data = verified_inputs(args.from_dir, False)
    elif args.write:
        parser.error("--write requires --from-dir or --download")
    else:
        data = data_path.read_bytes()
    report = summarize(data)
    output = (json.dumps(report, indent=2) + "\n").encode("utf-8")
    if args.write:
        data_path.write_bytes(data)
        result_path.write_bytes(output)
    else:
        require(data == data_path.read_bytes(), "pair table differs")
        require(output == result_path.read_bytes(), "summary differs")
    print(json.dumps(report["counts"], indent=2))


if __name__ == "__main__":
    main()
