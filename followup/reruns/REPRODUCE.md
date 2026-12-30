# How to check the evidence

Use Python 3.11 in this directory. The first two commands are offline. They check the published schedules, runtime and source identifiers, outcome counts, control ranking and diagnostic endpoints. They also test rejection of corrupt or overlapping records. A receipt digest identifies a run record. It cannot independently prove execution.

~~~sh
python3.11 -B check.py
python3.11 -B test_checks.py
~~~

## Rebuild the archive comparison

The full comparison streams 7.78 GB of compressed archives through curl. No archive is unpacked as a program. The parser temporarily retains compact records, verifies all seven sizes and SHA-256 digests, then checks the eligible reports against the iteration logs. It discards the source file contents. The comparison rebuilds the 34 selected pairs and the 1,000 draws per archive group.

~~~sh
umask 077
work=$(mktemp -d)
python3.11 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install zstandard==0.25.0
"$py" -B stream.py "$work/cache"
"$py" -B compare.py "$work/cache"
~~~

The original witness check sorts arrays containing the task, model, before stage, after stage, test ID digest and file digest from the [pinned ledger](https://github.com/tirtilaklak/long-horizon-coding/blob/9bdc59804026c8c3f81397fded53e22abf599008/results/witnesses.csv). It hashes the sorted array encoded as compact ASCII JSON. The complete original CSV has SHA-256 `3957ec8936d57384c5a8aa620c73abd54d8b1c72e917f5e551191d4885d2db30`.

The initial pass count plus the initial gap caps later totals. Exclude missing or decreasing histories. A normal call requires successful setup and teardown and an ordinary pass or failure in the test body. Identical test ID sets are required within each transition. The earlier test must pass and its file must match both the later and reference bytes. The reference must pass it.

In [draw.csv](draw.csv), `i` and `control_i` start at zero. The focal loss or two consecutive passes occur from step i to step i + 1. The outcome is recorded at i + 2. Within one run, the two windows cannot overlap. The first pair of outcome columns follows the same test. The second follows any qualifying test from each side's earlier pass set. P and F mean pass and failure. A question mark means unavailable. A failure takes precedence over an unknown in the broader outcome. In [archive.json](archive.json) each two-letter combination lists the flagged side first. Differences count additional failures, with the possible range under missing calls shown separately in percentage points.

## Rerun the two tests

The supplied harness requires macOS on Apple silicon, sandbox-exec, curl and Python 3.11. Use a fresh private working directory. To run only this part, create the environment as above, then replace the full streaming command with `"$py" -B stream.py "$work/cache" 2`. That selects GLM-5.1. The staging script streams the same 770 MB archive a second time to verify all regular file paths and bytes on the selected trees. It rejects links and special files. Never run the staged tests directly on the host.

~~~sh
"$py" -B snapshots.py "$work"
"$py" -B runner.py "$work" prepare
"$py" -B runner.py "$work" probe
"$py" -B runner.py "$work" run
"$py" -B isolate.py "$work"
"$py" -B check.py --work "$work"
~~~

The host uses a digest-checked [Wasmtime 52.0.1 release](https://github.com/bytecodealliance/wasmtime/releases/tag/v52.0.1) and a [CPython 3.15.3 WASI build](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.15.3). The interpreter is compiled locally from the verified WebAssembly module. No native project code runs on the host. The guest receives only the Python standard library, the selected project tree and a fresh scratch directory. macOS blocks network access, forking and file writes outside scratch. The guest inherits no environment, credentials or stdin. Python receives a fixed home and hash seed. The host bounds output files, wall time and CPU time. Wasmtime limits guest execution to 15 seconds, 30 billion fuel units and 192 MiB of linear memory. Each launch rechecks the compiled module and input tree. A probe checks denied writes, restricted file access, absent sockets and scratch access.

The first two launches reached the import stage and stopped before any test ran. PLY tried to create `parser.out` in a directory without write access. We gave each guest an empty scratch directory. A subsequent configuration check stopped before tests because compilation and execution used different timeout options. We aligned those options and restarted the full schedule from the first job. The 105 completed tests exclude the two failed imports. The test files and parser source stayed unchanged during the primary runs.

The guest runs one existing unittest method in its original class. An exception counts only when the test's own frame occurs in the traceback and the rest of the run is valid. The [diagnostic script](isolate.py) uses Python's SequenceMatcher on file lines, with its automatic junk heuristic off. The all-off and all-on trees must equal the archived endpoints. The checker reads locally collected raw outputs and verifies the results against the publication. Fresh instance IDs, timing, compiled artifacts and raw report hashes may differ. Keep source copies, temporary records and raw reports private.

## Sources

Jialong Chen and coauthors provide the [SWE-CI benchmark](https://arxiv.org/abs/2603.03823), [trajectory archives](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD), [dataset terms](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory) and [original runner](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/agents/Dockerfile.iflow). The [pycparser project](https://github.com/eliben/pycparser) supplies the upstream parser and tests. We used the archived benchmark states, including the coding agent's edits.

The baseline is Musa Emin Ozdem's [When the Pass Count Holds](https://doi.org/10.5281/zenodo.25675714) and its [analysis release](https://github.com/tirtilaklak/long-horizon-coding/tree/9bdc59804026c8c3f81397fded53e22abf599008). This follow-up adds isolated executions, controlled source changes and random clean comparisons. The published files contain derived results, hashes and new analysis code. They omit upstream source bodies, model transcripts, raw logs and runtime binaries.
