# If you can look at one edit, which one should it be?

A reviewer has two reports open. The coding agent gained 29 passing tests on PDFSyntax, going from 3 to 32. At least one of those first three tests now fails. The [GPT-5.4 ledger](runs.csv) records a matched loss on that first edit and again on the third.

We asked how often a reviewer would find such a change by choosing one adjacent pair of reports per eligible run. The original five archives made the first edit look promising. It exposed a loss in **52 of 75** affected runs. On two additional complete archives it caught **3 of 10**. Choosing the smallest increase in the pass count found just two.

## One inspection per eligible history

| Archive | Inspections | Affected | First edit | Last edit | Smallest gain | Largest gain | Random edit | Random among smallest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original five | 345 | 75 | 52 | 2 | 18 | 47 | 27.89 | 14.56 |
| MiniMax M2.1 | 15 | 4 | 1 | 0 | 2 | 1 | 0.99 | 0.56 |
| GPT-5.4 | 23 | 6 | 2 | 0 | 0 | 3 | 1.90 | 0.33 |
| Two additional archives | 38 | 10 | 3 | 0 | 2 | 4 | 2.89 | 0.89 |

The last six columns count affected runs found. The two random rules give exact expectations rounded to two decimals. For the other rules, ties go to the earliest edit. A gain can be zero. We use the same capped totals as the [original study](https://doi.org/10.5281/zenodo.25675714).

Choosing a transition after reading the totals requires a completed history. A hit requires the same test ID to go from pass to fail with normal setup and teardown. Both steps must have the same test roster. The reference must pass the test, and the test file must be byte-identical at all three states.

## Why we count runs

A single MiniMax run on wrapt accounts for 110 of the 129 matched losses in the two new archives. It counts once here. With one inspection, 28 of 38 eligible histories contain no loss to find. Those inspections cost the reviewer just as much under our rule. Actual review time is unknown.

Across 200 additional histories, 73 had missing observations and a further 89 had complete observations but a decline in capped totals. All 162 fail the original eligibility rule. The archives cover the same 100 tasks as before. Only eight tasks are eligible in both new archives, with one affected history between them. Only five are eligible in all seven. The [common-task comparisons](results.json) give little evidence for choosing one model or one inspection rule.

A release team can compare the test IDs automatically at every step, then decide which failures deserve another run. The recorded failures alone cannot establish a reproducible defect. No archived program ran here.

## Reproduction

The [local design](design.md) predates the two downloads. It was not registered publicly. We chose the eighth and ninth archives by compressed size in the [pinned listing](../archives.csv) after earlier work had inspected the first seven. Analysis and code by OpenAI Codex for Musa Emin Ozdem. [Data credits and reuse](../../NOTICE.md).

Use Python 3.11 at the repository root. The first command checks the saved results against the original event ledger and the two new run tables. Blank event counts identify excluded histories. Steps start at one. The remaining commands stream about 3.10 GB from [SWE-CI](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) and compare all 200 rows. Install curl and libarchive with zstd support. Use a virtual environment.

~~~sh
python3.11 -B followup/decision/check.py
python3.11 -m pip install -r requirements.txt
python3.11 -B followup/decision/source.py
~~~

The streaming reader checks each archive’s size and SHA-256 before accepting the compacted reports. Temporary files contain only test metadata, outcomes and digests. The task ledger is ordered by model and task within the selected archive order. To regenerate, pass `--write` to the source script and then to the check script. A changed ledger digest stops the check for inspection.
