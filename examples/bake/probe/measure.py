"""Measure the additional target check using reviewed methods only (CPython 3.11–3.12)."""

import argparse
import ast
import csv
import hashlib
import io
import json
from pathlib import Path
from types import CodeType, FunctionType, SimpleNamespace

import libarchive


ARCHIVE_SHA256 = "c7636e4348a8d0a29f8c7ccffef4270b0f0c4b84bbc4abd0e9909fb18e833106"
PREFIX = "claude-opus-4.6/ebodshojaei__bake__cbb2b0__144d85/"
TABS = "bake/core/rules/tabs.py"
UTILS = "bake/utils/line_utils.py"
# Each entry pins a complete file, then restricts execution to reviewed spans.
REVIEW = {
    ("Iter_05", TABS): (
        "fc42ceb978da009e38fe7a3bec731dc23efac7cec411ea631109cdab2df309f7",
        {"_find_recipe_blocks": (13, 34), "_compute_block_min_messy_tab_level": (36, 55),
         "_compute_global_min_clean_level": (57, 77), "format": (79, 189)},
    ),
    ("Iter_05", UTILS): (
        "57fc7df78a43b69c178690a4b2e850926e3375a176cca001427da7a036b55c4f",
        {"is_recipe_line": (69, 81), "_is_recipe_line_helper": (84, 154)},
    ),
    ("target", TABS): (
        "1e5bed0f411209d46f0d459a68a7432a91a3cda9a8c99c250f44b7532d444160",
        {"format": (15, 85)},
    ),
    ("target", UTILS): (
        "1b347fcad10efb2dcd6afbeb1653bc5d7907072d5f42d3efe043b04f88aa39be",
        {"is_recipe_line": (70, 82), "_is_recipe_line_helper": (85, 155)},
    ),
}

ORIGINAL = ["target:", "    echo 'hello'", "        echo 'world'"]
CASES = {
    "original": [],
    "name_only": ["other:"],
    "same_block": ["    echo 'goodbye'"],
    "second_block_4": ["other:", "    echo 'goodbye'"],
    "second_block_8": ["other:", "        echo 'goodbye'"],
}


def read_reviewed_sources(archive_path):
    with archive_path.open("rb") as raw:
        if hashlib.file_digest(raw, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Archive hash mismatch")
    selected = {f"{PREFIX}{stage}/code/{path}": (stage, path) for stage, path in REVIEW}
    sources = {}
    with libarchive.file_reader(str(archive_path)) as entries:
        for entry in entries:
            if entry.pathname not in selected:
                continue
            key = selected[entry.pathname]
            if key in sources or not entry.isfile or entry.size > 100_000:
                raise ValueError(f"Unexpected entry for {key}")
            src = b"".join(entry.get_blocks())
            if hashlib.sha256(src).hexdigest() != REVIEW[key][0]:
                raise ValueError(f"Source hash mismatch for {key}")
            sources[key] = src
    if sources.keys() != REVIEW.keys():
        raise ValueError("Incomplete input")
    return sources


def isolated_rule(stage, sources):
    # No module imports, constructors, decorators or case-specific code from Bake.
    # FormatResult is a passive container. No selected method uses plugin state.
    class Rule:
        pass

    class Lines:
        pass

    minimal = {f.__name__: f for f in (enumerate, len, max, range, set)}
    scope = {"__builtins__": minimal, "FormatResult": SimpleNamespace, "LineUtils": Lines}
    for path, name, dest in [(UTILS, "LineUtils", Lines), (TABS, "TabsRule", Rule)]:
        key = (stage, path)
        digest, spans = REVIEW[key]
        src = sources[key]
        if hashlib.sha256(src).hexdigest() != digest:
            raise ValueError(f"Unreviewed source {key}")
        tree = ast.parse(src.decode("utf-8"))
        cls, = (n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
        for method, span in spans.items():
            fn, = (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == method)
            if (fn.lineno, fn.end_lineno) != span:
                raise ValueError(f"Unexpected method span for {key} {method}")
            # Compile the individual function. Use only its code object. No outer
            # module code, signature annotations or decorators are evaluated.
            outer = compile(ast.Module([fn], []), f"{stage}/{path}", "exec", dont_inherit=True)
            code, = (c for c in outer.co_consts if isinstance(c, CodeType) and c.co_name == method)
            defaults = tuple(ast.literal_eval(arg) for arg in fn.args.defaults)
            if defaults not in ((), (False,)):
                raise ValueError(f"Unexpected defaults for {method}")
            body = FunctionType(code, scope, method, defaults)
            setattr(dest, method, staticmethod(body) if dest is Lines else body)
    return Rule


def measure(sources):
    buf = io.StringIO(newline="")
    rows = csv.writer(buf, lineterminator="\n")
    rows.writerow(["stage", "case", "tabs_before_world", "same_world_line", "all_lines_json"])
    for stage in ("Iter_05", "target"):
        rule = isolated_rule(stage, sources)
        baseline = None
        for case, extra in CASES.items():
            lines = ORIGINAL + extra
            result = rule().format(lines, {"tab_width": 4})
            if result.errors or result.warnings or len(result.lines) != len(lines):
                raise ValueError(f"Unexpected result for {stage} {case}")
            world = result.lines[2]
            if world.lstrip("\t") != "echo 'world'":
                raise ValueError(f"Command changed for {stage} {case}")
            if baseline is None:
                baseline = world
                if baseline != "\t\techo 'world'":
                    raise ValueError(f"Baseline disagrees with the existing test for {stage}")
            tabs = len(world) - len(world.lstrip("\t"))
            rows.writerow([stage, case, tabs, int(baseline == world), json.dumps(result.lines)])
            print(stage, case, repr(world))
    return buf.getvalue().encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, help="Write a CSV instead of verifying observations.csv")
    args = parser.parse_args()
    measured = measure(read_reviewed_sources(args.archive))
    if args.output:
        args.output.write_bytes(measured)
    elif measured != Path(__file__).with_name("observations.csv").read_bytes():
        raise SystemExit("Measurements differ")
    print("SHA-256", hashlib.sha256(measured).hexdigest())
