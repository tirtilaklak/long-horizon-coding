# What changed while 82 tests passed?

Musa Emin Ozdem · [Companion essay](https://musaeminozdem.com/writing/which-test-failed) · [Working paper](https://sciencetostartup.com/research/when-the-pass-count-holds/)

The Qwen3.7-Max run of [Bake](https://github.com/EbodShojaei/bake) scored 82 out of 84 at every recorded step after the baseline. The first thing worth looking at is the pair of red tests in [steps 19 and 20](stages.csv). Neither failure survived the edit. Two others took their place.

These are three selected trajectories for one SWE-CI task, `ebodshojaei__bake__cbb2b0__144d85`. They illustrate what a reviewer can learn by opening a report. They cannot establish how often a model repeats an edit or how it arrived at one. We inspected released test reports and source snapshots. This report audit runs no archived code. A [separate follow-up experiment](probe/) runs reviewed methods in isolation.

## Eight spaces at the start of a line

The unit tests call the tab rule directly. At width four, they expect eight leading spaces to turn into two tabs. The other two tests send a whole Makefile through the formatter. Their copy commands start with eight spaces too. Both expected files put one tab before the command.

| Qwen step | Unit tests for `echo` | Files with `cp` | Total |
| --- | --- | --- | --- |
| 19 | Both pass | Two tabs where the files expect one | 82/84 |
| 20 | One tab where the tests expect two | Both pass | 82/84 |

Only line 60 of `bake/core/rules/tabs.py` changed among the 31 Python files between these steps. Subtracting one before integer division changes the quotient for eight spaces at width four. Eight divided by four gives two. Seven divided by four rounds down to one.

Across steps 01–20, 80 tests passed every time. The other four switched at every transition. The complete set of 31 archived Python files at step 09 appears byte for byte at 11, 13, 15, 17 and 19. The step 10 set recurs at 12, 14 and 20. We compared paths and bytes under `code/` for files ending in `.py`. This says nothing about the identity of the surrounding environment.

The reference implementation passes all 84. It runs a recipe validator before the tab rule. The validator can supply one leading tab to a command that lacks one. The unit tests invoke the tab rule by itself. That separation explains how both expectations can coexist. The reference is a separate snapshot, never an extra agent step.

## The score hides a recovery, too

Claude Opus 4.6 recorded 72, 79, 81, 82, 82 and 84 passes. At step 03 the two unit tests failed. Step 04 changed the rule for exact multiples of the tab width to divide the space count by that width. Both unit tests passed and both full files failed. At 05 the rule also checked how many blocks of commands the file contained and the smallest indentation that was a positive multiple of the tab width. It used one tab for these lines if there were multiple blocks and that minimum was one tab width. Otherwise it kept the proportional calculation. Only `tabs.py` changed among the archived Python files on either transition. Passing 84 tests establishes what happened on this suite. An unseen file can still expose a mistake.

Even a test name can hide a change. In GLM-5.1 the same two fixtures failed at steps 06 and 08. At 06 the first mismatch in the comments fixture was an extra tab on the copy command at line 41. At 08 it was a missing tab before `#Indented comment` at line 37. The other fixture's first mismatch moved from line 28 to 95. A failed comparison exposes its first difference, so we cannot infer that later lines all matched.

## What GNU Make does

A separate check using a one-command Makefile keeps the formatting claims in perspective. Run this in a clean shell with GNU Make. The first example deliberately fails.

```sh
for prefix in '        ' '\t' '\t\t'; do
  printf 'demo:\n%b@echo hello\n' "$prefix" | LC_ALL=C make --no-print-directory -f - demo
  printf 'exit %s\n' "$?"
done
```

GNU Make 4.4.1 rejected the eight spaces with a missing separator error and exit status 2. Both one and two tabs printed `hello` and exited 0. The Bake tests compare formatted text. Their output alone gives no evidence that a second tab broke a build. See [GNU Make on recipe syntax](https://www.gnu.org/software/make/manual/html_node/Recipe-Syntax.html).

## Verify the records

The source is the [pinned SWE-CI trajectory release](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) by Jialong Chen and coauthors ([paper](https://arxiv.org/abs/2603.03823), [dataset license](https://www.apache.org/licenses/LICENSE-2.0)). The CSVs are derived observations with selected first-difference text. Bake and the source benchmark remain the work of their authors.

Use Python 3.11 or later with system libarchive built with Zstandard support. If you downloaded the paper's inputs, point the script at that directory and skip the download. Otherwise run the following in this folder with roughly 2.6 GB free.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install libarchive-c==5.3
mkdir -p data
base=https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/resolve/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD
for model in claude-opus-4.6 qwen3.7-max glm-5.1; do
  curl -fL --retry 3 "$base/$model.tar.zst" -o "data/$model.tar.zst"
done
python bake.py data
```

The script checks all three archive SHA-256 values before using each archive, then reads selected entries in memory. It compares the rebuilt CSVs byte for byte with the copies here. Use `python bake.py data --output rebuilt` to write separate copies.

- [stages.csv](stages.csv) contains 51 reports. Each run includes its baseline (`Iter_00`), recorded steps and separate `target`. The seven short names map to the exact pytest node IDs in [bake.py](bake.py). Total counts use all 84 IDs. The initial-pass column counts tests that passed at baseline and fail in that report. The Python tree hash covers a compact JSON array of sorted path and SHA-256 pairs. The file change list compares with the previous step and excludes the reference.
- [mismatches.csv](mismatches.csv) contains the 92 recorded failures after baseline across the three runs. The assertion line is in the Python test. In the tab comparisons, the observed string comes first and the expected string comes second. Pytest numbers list elements starting at zero. Index 40 is line 41. For other assertions, the table keeps the first message line when no index appears.

We [added a second target](probe/) and measured the effect on the first command block. Can you repeat the check through the full formatter? Share the inputs and exact revision in a [repository issue](https://github.com/tirtilaklak/long-horizon-coding/issues).

OpenAI Codex agents wrote the extraction script, checked the two tables against the archived inputs and drafted this case study.
