# SWE-CI test regressions hidden by unchanged pass counts

A release reviewer considering Amaranth at step 03 would have seen the same totals twice. The reports disagree about which tests passed.

| Claude Opus 4.6 on Amaranth | Step 02 | Step 03 |
| --- | ---: | ---: |
| Passed | 595 | 595 |
| Failed | 149 | 149 |
| `tests/test_hdl_dsl.py::DSLTestCase::test_Switch_enum` | Fail | Pass |
| `tests/test_hdl_ast.py::SignalTestCase::test_reset_shape_castable_const` | Pass | Fail |

<details>
<summary>What happened at step 04?</summary>

Both tests passed. Only 594 of the earlier 595 passes survived step 03. The reset test came back at step 04, bringing the total to 596. The [Opus reports](claude-opus-4.6.json) identify each original report by SHA-256. The [event ledger](../results/witnesses.csv#L25-L26) identifies the unchanged test files.

</details>

## Two other release decisions

**Still failing at the last observation.** Qwen3.7-Max passed 82 of 84 Bake tests at both steps 19 and 20. At 20, `tests/test_bake.py::TestTabsRule::test_converts_spaces_to_tabs` and `tests/test_comprehensive.py::TestRecipeTabs::test_spaces_to_tabs_conversion` failed. Both had passed at 19. The [reports](../examples/bake/stages.csv#L28-L29) end at 20. The two tests had switched repeatedly, so a final failure tells us little about how long it would persist. [Test identifiers](../examples/bake/bake.py) · [Event hashes](../results/witnesses.csv#L300-L301)

**No observed loss.** In [Sonnet 4.6 on PDFSyntax](claude-sonnet-4.6.json), the counts went 3, 38, 49. The same IDs appeared throughout. No passing call failed on the next step. One test you can follow is `tests/test_xref.py::Xref::test_xref_table`. It passed throughout. The Python files under `tests/` matched the reference at every step.

## A sixth archive

The [pinned directory](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) contains [32 archives](archives.csv) totaling 62,924,026,027 bytes. The paper used the five smallest by compressed size. A [second parser](reports.py) reads the first 11 complete task groups in the first 128 MiB of both Opus 4.6 and Sonnet 4.6, the sixth-smallest archive. File order determines this convenience sample. The paper's denominator stays fixed.

Of the 11 Sonnet histories, two lacked observations. All nine complete histories had nondecreasing capped totals. One had a matched loss. Amaranth gained 25 passing calls and lost one as its count rose from 559 to 583. The lost test, `tests/test_lib_data.py::ViewTestCase::test_construct_signal`, passed again at 596. A candidate loss in the Model Context Protocol Python SDK had a changed test roster, so it did not qualify.

The parser compares adjacent completed calls with normal setup and teardown. It requires identical ID sets and a passing reference call. The test file must match both steps and the reference byte for byte. Across both archives, 79 reports cover 18 complete histories, including two Opus runs with falling counts. The seven eligible Opus histories agree with the published event ledger. In the [Opus HTTPDBG run](claude-opus-4.6.json) ending in `224597`, it found a loss as the total fell from 24 to 23.

## How much the mix of tasks matters

The [500-run ledger](../results/runs.csv) gives **75 of 345 eligible histories (21.7%)** with at least one matched loss. Every affected test passed at the end in 73 of those 75. Checking only steps with unchanged totals catches 14 of the 75. Restricting the sample to constant rosters and Python test trees through the reference gives 62 of 281.

The 95% bootstrap interval is **15.6% to 28.6%**. Runs on the same task share tests, so each draw samples 95 eligible tasks with replacement and keeps their model runs together. The estimate divides affected runs by eligible runs in each draw. The limits are the nearest-rank 2.5th and 97.5th percentiles over 20,000 draws with seed 20261230. Grouping by the 66 repositories instead gives 15.4% to 28.1%. Neither interval accounts for archive selection. [Calculations and sensitivity checks](results.json)

Four groups of identical Python snapshots in the [Bake records](../examples/bake/stages.csv) recur across 19 observations. Within each group, the totals and seven tracked test outcomes agree. Other files and runtime conditions could differ. No frozen Bake snapshot was rerun. Use the flag to investigate a change. A release hold would need evidence that the failure reproduces and matters to users.

## Did the same test fail again?

A release team could wait one more step before investigating a failure. Across the [145 affected transitions](transitions.csv), we found 322 losses. We checked the same ID at the next recorded step, requiring an unchanged test file and normal setup and teardown.

| Observation after a loss | Bake | Other repositories | All |
| --- | ---: | ---: | ---: |
| Passed | 81 | 202 | 283 |
| Failed again | 0 | 35 | 35 |
| No later step | 4 | 0 | 4 |
| Total losses | 85 | 237 | 322 |

The 35 repeated failures came from 23 transitions in 21 runs across 13 repositories. In all 35 cases the test passed by the end of the run. Waiting for a second failure would have flagged those 23 transitions and left four last-step losses without an answer. Editing continued between observations. A second failure cannot establish that a frozen revision would fail twice, or that the change broke a requirement. A test can contribute several losses. [Counts and exclusions](persistence.json)

## What a previous failure predicts

A reviewer who sees a test fail needs a comparison. How often does the same test fail at the next edit when it has just passed twice? We matched on task and test ID, requiring identical test file bytes. The clean transition also had to retain every previous pass. We chose controls before comparing the next call. The [analysis plan](matching-plan.md) allows reuse and excludes overlapping three-step windows within a run.

| Matched sample | Pairs | Repositories | Failed after a loss | Failed after two passes |
| --- | ---: | ---: | ---: | ---: |
| Original five archives | 207 | 26 | 28 | 34 |
| Original five without Bake | 167 | 25 | 28 | 1 |
| Sonnet 4.6 alone | 26 | 4 | 10 | 0 |

**One Bake step accounts for 33 of 34 control failures.** Two tests passed twice and then failed. We used one of those comparisons 20 times and the other 13 times. Counting every pair gives a difference of −2.9 percentage points. Giving each repository equal weight gives +9.0 points, with a 95% repository bootstrap interval of −2.1 to +19.2. A further check after seeing the results gave each distinct control test and step equal weight. That difference was +12.0 points. [Pair ledger and exclusions](matched.csv) · [Calculations](matched.json)

We checked the [complete sixth archive](sixth.csv) separately. Of 100 Sonnet histories, 57 qualified and 15 contained a loss. Excluding the 11 histories already examined left 14 of 48 eligible histories with a loss. All 26 matched pairs came from the newly examined histories. Ten tests failed again, seven at one Griffe step and three at two Checkthechain steps. Only 26 of 60 losses had a usable comparison.

The original rates predicted a 13.5% failure rate after a loss and 16.4% after a clean transition. Sonnet recorded 38.5% and 0%. The two predictions scored worse than one pooled rate on these 52 calls (Brier score 0.163 versus 0.157, lower is better). Only four repositories contributed pairs, and the benchmark tasks recur across archives. These rates are too sensitive to the sample to set a release threshold.

## A release review experiment

We froze [30 pairs](sample.csv) across 30 of the 31 affected repositories. Each pair follows one test on the same task and file. In the control it passed twice and every previous pass survived on a fixed roster. Datasette lacked a qualifying match. All 30 pairs agree on whether the capped total rose or stayed flat, and 24 share a model. Four pairs have flat totals. Giving each repository one pair limits the influence of Bake. It also leaves just one sampled transition with a repeated failure, in pycparser. This pilot cannot estimate the frequency of production defects or evaluate a policy of waiting for repeated failures.

The [protocol](trial.md) separates the review decision from the evidence needed to justify a hold. The 30-pair human pilot remains open. In a separate [pycparser replay](reruns/README.md), two losses reproduced on frozen revisions in a new environment. The compact reports identify Python files by digest. They do not contain runnable revisions or a verified environment.

## Reproduce

Run `python3 followup/recheck.py` from the repository root for the offline ledger check. The [citation file](../CITATION.cff) gives the paper and software separate version numbers. Version 2.0 identifies the paper. Version 1.1.0 identifies the checker and tables.

The raw comparison uses Python 3.11 and zstandard 0.25.0. These commands read 256 MiB and save the original case reports locally. Keep that folder private. The reports' environment fields were empty in all 18 complete histories. The archive path is `MODEL/TASK/STAGE/test_report.json`, where the JSON files above give the task and stage. The parser checks the prefix hashes before reading any reports. It never runs archived code.

```sh
work=$(mktemp -d)
python3.11 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install zstandard==0.25.0
base=https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/resolve/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD
for model in claude-opus-4.6 claude-sonnet-4.6; do
  curl -fsSL --range 0-134217727 --max-filesize 134217728 "$base/$model.tar.zst" -o "$work/$model.tar.zst"
done
"$work/venv/bin/python" followup/test_reports.py
"$work/venv/bin/python" followup/reports.py "$work" --save "$work/reports"
```

To include Bake, place the [complete Qwen archive](../inputs.json) in the same working directory as the two prefixes and run the last command with `--bake` and a fresh output folder. This follow-up used the existing Bake report hashes. [Source credits and terms](../NOTICE.md) · [Archive listing API](https://huggingface.co/api/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD)

For the next-step analysis, first rebuild the private cache with [scan.py](../scan.py) using the [five pinned archives](../inputs.json) as described in the [main instructions](../README.md#rebuild-from-the-original-archives). Then run the following commands from the repository root. Only the second needs that cache.

```sh
python3.11 followup/test_persistence.py
python3.11 followup/persistence.py data
```

The [analysis](persistence.py) compares all 500 count sequences with the supplement, validates the reports in 345 eligible runs, reconciles all 322 test and file digests with the original ledger and compares three regenerated files byte for byte. The offline tests check the published tables and exercise the rerun rules with synthetic records.

### Check the full sixth archive and the proposed reruns

We verified the [six archive hashes](archives.csv) and located all 180 before, after and reference entries in the sample. Shared references reduce these to [156 archive locations](states.csv). Every Python tree, focal file and recorded call agreed with the sample. The regular-file digests cover file paths and bytes. They omit permissions and 121 other entries across 26 locations. The command digests cover the argument list beginning at `pytest`. The reports supplied no environment details in their environment field.

The separate [SWE-CI dataset](https://huggingface.co/datasets/skylenage-ai/SWE-CI/tree/766e41b3a2606f220d30b9ae27f3bb68b262c611/data) lists [base images for all 30 tasks](base-images.csv). We checked the file listing only. The [runner](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/run.py#L67-L75) builds a separate image with [additional installs](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/agents/Dockerfile.iflow). We could not verify the final images or an isolated execution environment. All 900 planned reruns remain pending.

Run the first command offline. For the rest, keep the five original archives and their compact reports in `data`. Use the dependencies in [requirements.txt](../requirements.txt), plus a libarchive build with Zstandard support. The full Sonnet archive occupies another 1.22 GB. The scripts read archive members as data.

```sh
python3.11 followup/test_matched.py
base=https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/resolve/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD
curl -fsSL "$base/claude-sonnet-4.6.tar.zst" -o data/claude-sonnet-4.6.tar.zst
curl -fsSL 'https://huggingface.co/api/datasets/skylenage-ai/SWE-CI/tree/766e41b3a2606f220d30b9ae27f3bb68b262c611/data?recursive=true&limit=1000' -o data/images.json
python3.11 followup/states.py data --images data/images.json
python3.11 followup/matched.py data
```
