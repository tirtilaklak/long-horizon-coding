# Two independent changes for SWE-CI

Musa Emin Ozdem · 26 December 2026 · [Study and source](https://github.com/tirtilaklak/long-horizon-coding) · [Working paper](https://sciencetostartup.com/research/when-the-pass-count-holds/)

These proposed patches target [SKYLENAGE-AI/SWE-CI at b2a0620](https://github.com/SKYLENAGE-AI/SWE-CI/tree/b2a0620f0168a5a89681be7919a98d9a49ab22af). Each applies directly to that revision. The first fixes a reporting error. The second is a separate, optional diagnostic. Neither changes a metric formula. Neither is evidence of errors in previously published scores.

## 1 · An unreadable task inherits the preceding score

The [summary loop](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L101-L124) catches a read or scoring exception and then appends the last value of `metrics`. On the first task that variable has no value. On a later task the table prints the preceding task's scores again under a different ID.

[cli_example.py](cli_example.py) runs the official summary command in a temporary directory with three synthetic tasks. A resolves. B has a malformed JSON log. C regresses. The original command warns about B but gives it A’s perfect scores. [Patch 01](01-skip-invalid-logs.patch) skips B, keeps the warning, and passes the two valid IDs to the table.

| Official CLI output | Available rows | Mean Resolved | Mean EvoScore |
| --- | ---: | ---: | ---: |
| [Original](evidence/cli-before.txt) | 3 of 3 | 0.6667 | 0.3333 |
| [Patched](evidence/cli-after.txt) | 2 of 3 | 0.5000 | 0.0000 |

These are **partial results**. Rerun an incomplete task before comparing full benchmark scores. The upstream maintainers can also choose to reject incomplete runs entirely. On the unmodified code, [three of four summary tests fail](evidence/unpatched-tests.txt). The valid-input control passes on both versions.

## 2 · Same total, different tests

[Patch 02](02-test-transitions.patch) adds a command to follow test IDs across two reports. It requires ordinary setup and teardown and separates a failed call from a skipped or missing observation. A target report restricts the comparison to known reference passes. A final report shows whether each lost pass returned.

[archive_example.py](archive_example.py) reads the four named reports for task `amaranth-lang__amaranth__46e0a0__a4402b` from [the released Opus 4.6 archive](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/blob/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD/claude-opus-4.6.tar.zst). The script checks the archive digest before using GNU tar and Zstandard to stream report contents. No archived code is run.

Steps 02 and 03 each have 595 passes. [The actual diagnostic](evidence/amaranth.json) finds 594 retained passes. The reset-shape test failed its call, then passed at step 04. The switch test began passing at step 03 and offset that loss.

This command compares exact node IDs. It flags changes in the roster and still reports shared IDs. The [paper](https://sciencetostartup.com/research/when-the-pass-count-holds/) additionally requires stable rosters and compares test-file bytes. A failure alone cannot establish that an edit caused a defect.

## Reproduction

Use a fresh checkout on Linux with Python 3.11 or newer. Start in this directory. To test one patch alone, use its filename in both git apply commands.

```sh
PATCHDIR="$PWD"
sha256sum --check checksums.sha256
git clone https://github.com/SKYLENAGE-AI/SWE-CI.git swe-ci-check
cd swe-ci-check
git checkout --detach b2a0620f0168a5a89681be7919a98d9a49ab22af
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python "$PATCHDIR/cli_example.py"
git apply --check "$PATCHDIR"/*.patch
git apply "$PATCHDIR"/*.patch
PYTHONPATH=src python -m unittest discover -s tests -v
python "$PATCHDIR/cli_example.py"
```

For the optional archive check, download the linked 946,603,799-byte file and pass its path to `python "$PATCHDIR/archive_example.py" /path/to/claude-opus-4.6.tar.zst`. If testing only patch 01, omit this step. If testing only patch 02, both summary runs are expected to be identical.

**Validation in checker 1.1.0.** Patch 01 is unchanged. Patch 02 now rejects interrupted reports, missing rows, inconsistent categories, blank IDs and duplicate IDs at every supplied position. A skip or abnormal stage stays unobserved in a valid report. The number of prior passes in scope must equal retained passes plus failed calls plus unobserved results. The [combined run](evidence/tests-1.1.0.txt) covers the original ten tests and two additional cases. From the analysis checkout, run `PYTHONPATH=. python tests/test_contract.py /path/to/patched/SWE-CI` for the shared reader fixtures.

**Original validation.** Both patches were checked individually. We then applied both to an unmodified copy of the pinned revision and [ran all ten tests](evidence/tests.txt) on CPython 3.12.16. No Docker run, model API or full evaluation was used.

**Replication request.** Maintainers can compare a partial run against the same run after restoring its missing log. Report the number of available tasks and any mismatched IDs in [the study’s issue tracker](https://github.com/tirtilaklak/long-horizon-coding/issues/new?template=replication.yml). Omit raw transcripts and credentials.

**Attribution.** SWE-CI is by Jialong Chen and coauthors. The patches contain modified lines and context from the linked Apache-2.0 repository. This directory uses the included [Apache License 2.0](LICENSE). AI assistance was used for implementation, tests and documentation.
