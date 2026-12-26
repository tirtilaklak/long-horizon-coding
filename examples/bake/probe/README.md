# One fewer tab before `world`

**Musa Emin Ozdem** · [Essay](https://musaeminozdem.com/writing/which-test-failed) · [Working paper](https://sciencetostartup.com/research/when-the-pass-count-holds/)

We added a second target to a three-line example in Bake's test suite. The original lines stayed untouched. The tab rule at Claude Opus 4.6 step 05 changed how it indented one of them. The reference rule left it alone.

Both snapshots passed all 84 tests in the released reports. We measured this additional case separately after inspecting the code. It does not change either benchmark score.

## What we measured

The original example in `tests/test_bake.py` lines 18–30 gives `hello` four leading spaces and `world` eight. The test calls the tab rule directly with the width set to four. It expects two tabs before `world`.

```makefile
target:
    echo 'hello'
        echo 'world'
```

We appended these lines, with four spaces before `goodbye`.

```makefile
other:
    echo 'goodbye'
```

Each row starts with a fresh copy of the original input. The table counts leading tabs on the original `echo 'world'` line.

| Change | Opus step 05 | Reference |
| --- | ---: | ---: |
| None | 2 | 2 |
| Append just `other:` | 2 | 2 |
| Append the four-space command to the first target | 2 | 2 |
| Append `other:` with its four-space command | **1** | 2 |
| Append `other:` with an eight-space command | **1** | 2 |

The smallest indentation divisible by four stayed at four spaces. Step 05 counts consecutive groups of commands. As soon as there were two groups, that minimum triggered a branch which used one tab for both original commands. The reference converted the eight spaces on the `world` line independently.

[observations.csv](observations.csv) records all ten outputs. The last column is a JSON list. Each `\t` represents a tab. A 1 in `same_world_line` means the entire line matched the original output in that snapshot.

## What this establishes

The added check asks whether an unrelated target should affect the indentation of a previous command. That expectation is a proposed rule. The snapshots disagree on it. The four existing tests that call `TabsRule` directly each use one block per input (`tests/test_bake.py` lines 18–50 and `tests/test_comprehensive.py` lines 44–63). Whole-file tests apply other rules too.

We measured selected methods in isolation. We did not install Bake, run its command-line formatter or execute a Makefile. The recorded difference says nothing by itself about whether a build would fail. This case was chosen after reading the solution and gives no estimate of performance on unseen tasks.

## Reproduce the measurement

Use a clean Python environment with system libarchive built with Zstandard support. We used CPython 3.12.16. Download the [Opus 4.6 archive](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/blob/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD/claude-opus-4.6.tar.zst) or reuse the copy from the study. Run in this directory.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install libarchive-c==5.3
python -P -B measure.py /path/to/claude-opus-4.6.tar.zst
```

The default invocation recomputes the CSV and compares every byte with the checked-in copy. Add `--output rebuilt.csv` to save a separate file. The expected SHA-256 is `580bee21860dbb0f0532662f891aaca7c3ab5e762a28626850a3477cbce90e7e`.

## Proposed test for maintainers

[probe_added_target.py](probe_added_target.py) expresses the proposed rule as a pytest test. To check a reviewed Bake checkout with its dependencies installed, run `python -m pytest -q /absolute/path/to/probe_added_target.py` at the root of that checkout. The isolated measurements above used `measure.py`. The full installation still needs separate confirmation.

## Which code ran

[measure.py](measure.py) checks the 946,603,799-byte archive against SHA-256 `c7636e4348a8d0a29f8c7ccffef4270b0f0c4b84bbc4abd0e9909fb18e833106`. It reads four named files under `claude-opus-4.6/ebodshojaei__bake__cbb2b0__144d85/`. Each file has its own pinned digest in the script. Both snapshots identify mbake 1.2.0, so the version string alone cannot distinguish them.

| Snapshot | Path inside `code/` | Reviewed method lines |
| --- | --- | --- |
| `Iter_05` | `bake/core/rules/tabs.py` | 13–34, 36–55, 57–77, 79–189 |
| `Iter_05` | `bake/utils/line_utils.py` | 69–81, 84–154 |
| `target` | `bake/core/rules/tabs.py` | 15–85 |
| `target` | `bake/utils/line_utils.py` | 70–82, 85–155 |

The harness parses the pinned source and selects only these methods by class, name and line span. It runs the selected function bodies with the original recipe-line helpers. It never imports an archived module. It skips module initialization, decorators and constructors. The plugin carries no state used by these methods. A plain container accepts the result fields and leaves the output lines unchanged. The only built-ins available to these methods are `enumerate`, `len`, `max`, `range` and `set`. This harness is specific to these reviewed files. Changing the pins to run arbitrary code would defeat the review.

Source material comes from [Bake](https://github.com/EbodShojaei/bake) and Jialong Chen and colleagues’ [SWE-CI](https://arxiv.org/abs/2603.03823) trajectory release. The comparison and controls are new to this supplement.

OpenAI Codex agents helped design this check, implemented and ran it, and drafted the explanation. Please [report a full-formatter replication](https://github.com/tirtilaklak/long-horizon-coding/issues) with a revision and the two inputs.
