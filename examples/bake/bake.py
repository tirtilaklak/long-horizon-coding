"""Read the raw SWE-CI Bake archives without extracting or running their code.

Usage: python bake.py /path/to/archives [--output rebuilt]
Requires Python 3.11+, libarchive-c and libarchive with Zstandard support.
"""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

import libarchive


TASK = "ebodshojaei__bake__cbb2b0__144d85"
ARCHIVES = {
    "claude-opus-4.6": "c7636e4348a8d0a29f8c7ccffef4270b0f0c4b84bbc4abd0e9909fb18e833106",
    "qwen3.7-max": "80e91432dbca2a3eeb4706649a465decb07d24f5fc8fe9e6ea0b464e7c292cd2",
    "glm-5.1": "114f0508cfd332006663d94790b82e8c0df65d0e2cc30dbf0ad6ba2e2b0ada63",
}
TESTS = {
    "world": "tests/test_bake.py::TestTabsRule::test_converts_spaces_to_tabs",
    "hello": "tests/test_comprehensive.py::TestRecipeTabs::test_spaces_to_tabs_conversion",
    "comments": "tests/test_comprehensive.py::TestCommentsAndDocumentation::test_comments_and_documentation_fixture",
    "edges": "tests/test_comprehensive.py::TestEdgeCasesAndQuirks::test_edge_cases_and_quirks_fixture",
    "mixed": "tests/test_bake.py::TestTabsRule::test_handles_mixed_indentation",
    "insertion": "tests/test_gnu_error_format.py::TestGNUErrorFormat::test_phony_insertion_check_messages",
    "detection": "tests/test_gnu_error_format.py::TestGNUErrorFormat::test_phony_detection_check_messages",
}
FIXTURES = {"comments_and_documentation": 41, "edge_cases_and_quirks": 28}
TABS = "bake/core/rules/tabs.py"
VALIDATOR = "bake/core/rules/recipe_validation.py"
FORMATTER = "bake/core/formatter.py"
OPUS = "claude-opus-4.6"
QWEN = "qwen3.7-max"
GLM = "glm-5.1"
TOTALS = {OPUS: [72, 79, 81, 82, 82, 84], QWEN: [72] + [82] * 20, GLM: [72] + [82] * 20}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def python_files(files):
    return {p: content for p, content in files.items() if p.endswith(".py")}


def tree_digest(files):
    pairs = sorted((p, digest(content)) for p, content in files.items())
    return digest(json.dumps(pairs, separators=(",", ":")).encode())


def read_archive(root, model):
    src = root / f"{model}.tar.zst"
    with src.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != ARCHIVES[model]:
            raise ValueError(f"Wrong archive digest for {src}")
    prefix = f"{model}/{TASK}/"
    snapshots = {f"Iter_{n:02}": {} for n in range(len(TOTALS[model]))}
    snapshots["target"] = {}
    with libarchive.file_reader(str(src)) as archive:
        for item in archive:
            name = item.pathname
            if not name.startswith(prefix) or not item.isfile:
                continue
            stage, _, key = name[len(prefix):].partition("/")
            if stage.startswith("Iter_") and stage not in snapshots:
                raise ValueError(f"Unexpected stage {stage}")
            if stage not in snapshots:
                continue
            if key != "test_report.json" and not (
                key.startswith("code/") and key.endswith((".py", ".mk"))
            ):
                continue
            key = key.removeprefix("code/")
            if key in snapshots[stage]:
                raise ValueError(f"Duplicate {name}")
            snapshots[stage][key] = b"".join(item.get_blocks())
    return snapshots


def check_source(snapshots):
    ref = snapshots["target"]
    fixtures = {k.split("::", 1)[0] for k in TESTS.values()}
    for name, line in FIXTURES.items():
        for mode, prefix in (("input", b"        cp "), ("expected", b"\tcp ")):
            key = f"tests/fixtures/{name}/{mode}.mk"
            fixtures.add(key)
            assert ref[key].splitlines()[line - 1].startswith(prefix)
    for stage, files in snapshots.items():
        assert all(files[p] == ref[p] for p in fixtures)
        if stage != "target":
            assert VALIDATOR not in files and b"RecipeValidationRule" not in files[FORMATTER]
    assert ref[FORMATTER].index(b"RecipeValidationRule()") < ref[FORMATTER].index(b"TabsRule()")
    assert b"self.rules.sort(key=lambda rule: rule.priority)" in ref[FORMATTER]
    assert b"priority=8" in ref[VALIDATOR] and b"priority=10" in ref[TABS]
    assert b'fixed_line = "\\t" + stripped_content' in ref[VALIDATOR]
    assert b"tab_width: int = 4" in ref["bake/config.py"]
    assert b"fix_missing_recipe_tabs: bool = True" in ref["bake/config.py"]


def analyze(model, snapshots):
    check_source(snapshots)
    previous, roster, initial_passes = None, None, None
    passes_by_stage, rows, failures = [], [], []
    for stage, files in snapshots.items():
        payload = files["test_report.json"]
        report = json.loads(payload)
        tests = {t["nodeid"]: t for t in report["tests"]}
        assert len(tests) == len(report["tests"]) == 84
        if roster is None:
            roster = set(tests)
        assert set(tests) == roster
        for t in tests.values():
            assert t["setup"]["outcome"] == t["teardown"]["outcome"] == "passed"
            assert t["call"]["outcome"] == t["outcome"] in {"passed", "failed"}
        passes = {k for k, t in tests.items() if t["outcome"] == "passed"}
        if initial_passes is None:
            initial_passes = passes
        assert len(passes) == report["summary"]["passed"]
        expected = 84 if stage == "target" else TOTALS[model][int(stage[5:])]
        assert len(passes) == expected
        if stage not in ("Iter_00", "target"):
            passes_by_stage.append(passes)
            assert (roster - passes) <= set(TESTS.values())
            for label, node in TESTS.items():
                if node not in passes:
                    crash = tests[node]["call"]["crash"]
                    # Save the first reported mismatch only, with escaped tabs.
                    lines = crash["message"].splitlines()
                    line = next((s.strip() for s in lines if s.strip().startswith("At index ")),
                                lines[0].strip())
                    failures.append([model, stage, label, crash["lineno"], line])
        changes = ""
        if previous is not None and stage != "target":
            old = snapshots[previous]
            edits = sorted(k for k in set(old) | set(files)
                           if k.endswith(".py") and old.get(k) != files.get(k))
            if model == QWEN and stage != "Iter_01":
                assert edits == [TABS]
            if model == GLM and stage != "Iter_01":
                assert edits == (["bake/config.py", TABS] if stage == "Iter_07" else [TABS])
            if model == OPUS and stage in ("Iter_04", "Iter_05"):
                assert edits == [TABS]
            changes = "|".join(edits)
        tree = python_files(files)
        rows.append([model, stage, len(passes), len(roster - passes),
                     *(tests[n]["outcome"] for n in TESTS.values()),
                     len(initial_passes - passes), digest(payload), digest(files[TABS]),
                     len(tree), tree_digest(tree), changes])
        previous = stage
    assert len(passes_by_stage) == len(TOTALS[model]) - 1
    assert len(initial_passes - passes_by_stage[-1]) == (2 if model == QWEN else 0)
    if model == QWEN:
        assert len(set.intersection(*passes_by_stage)) == 80
        for n, passed in enumerate(passes_by_stage, start=1):
            pair = ("comments", "edges") if n % 2 else ("world", "hello")
            assert roster - passed == {TESTS[field] for field in pair}
        a, b = [snapshots[k][TABS].decode().splitlines() for k in ("Iter_19", "Iter_20")]
        assert [i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y] == [60]
        assert a[59].strip() == "num_tabs = max(1, total_spaces // tab_width)"
        assert b[59].strip() == "num_tabs = max(1, (total_spaces - 1) // tab_width)"
        # Compare relative paths and raw bytes, independent of the digest in the CSV.
        trees = {n: python_files(snapshots[f"Iter_{n:02}"]) for n in range(1, 21)}
        assert all(len(tree) == 31 for tree in trees.values())
        assert [n for n, tree in trees.items() if tree == trees[9]] == [9, 11, 13, 15, 17, 19]
        assert [n for n, tree in trees.items() if tree == trees[10]] == [10, 12, 14, 20]
    if model == GLM:
        assert passes_by_stage[5] == passes_by_stage[7]
        mismatch = {(stage, label): line for _, stage, label, _, line in failures}
        for stage, idx1, idx2 in (("Iter_06", 40, 27), ("Iter_08", 36, 94)):
            assert mismatch[stage, "comments"].startswith(f"At index {idx1} ")
            assert mismatch[stage, "edges"].startswith(f"At index {idx2} ")
    if model == OPUS:
        assert roster - passes_by_stage[2] == {TESTS["world"], TESTS["hello"]}
        assert roster - passes_by_stage[3] == {TESTS["comments"], TESTS["edges"]}
        assert roster == passes_by_stage[4]
        third, fourth, fifth = [snapshots[f"Iter_{n:02}"][TABS] for n in (3, 4, 5)]
        assert third.splitlines()[93].strip() == b"num_tabs = 1"
        assert fourth.splitlines()[93].strip() == b"num_tabs = total_spaces // tab_width"
        assert b"_compute_global_min_clean_level" not in fourth
        assert b"if global_min_clean == 1 and len(recipe_blocks) > 1:" in fifth
    print(model, "reports:", len(rows), "post-baseline failures:", len(failures))
    return rows, failures


def csv_bytes(rows):
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode("utf-8")


def main():
    if not __debug__:
        raise SystemExit("Run Python without -O so that verification is enabled.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("--output", type=Path, help="Write a new copy instead of checking local CSVs.")
    args = cli.parse_args()
    stages = [["archive", "stage", "passed", "failed", *TESTS, "initial_passes_now_failing",
               "report_sha256", "tabs_py_sha256", "python_files", "python_tree_sha256",
               "changed_python_files"]]
    mismatches = [["archive", "stage", "test", "assertion_line", "first_difference"]]
    for model in ARCHIVES:
        rows, failures = analyze(model, read_archive(args.archives, model))
        stages.extend(rows)
        mismatches.extend(failures)
    for name, values in [("stages.csv", stages), ("mismatches.csv", mismatches)]:
        data = csv_bytes(values)
        if args.output:
            args.output.mkdir(exist_ok=True, parents=True)
            (args.output / name).write_bytes(data)
        elif Path(__file__).with_name(name).read_bytes() != data:
            raise ValueError(f"Mismatch in {name}")
        print(name, digest(data))


if __name__ == "__main__":
    main()
