# When the Pass Count Holds

**Musa Emin Ozdem** · [ORCID](https://orcid.org/0009-0002-9130-9101) · 26 December 2026 · Working paper 2.0 · [DOI 10.5281/zenodo.25675714](https://doi.org/10.5281/zenodo.25675714)

[NIH contributors to the paper](CREDITS.md)

**[Try a two-minute decision](https://sciencetostartup.com/research/tools/participate/coding/)** Which test would you rerun? This voluntary exercise uses a fictional case. Adults may try it once and keep their answer private.

**[A check on 63 new projects](followup/new-projects/)** A test report showed 78 passes, then 82. Five tests started passing and one stopped. In 13 of 34 eligible test-driven histories, a passing test failed even though the total never fell. Inspecting the first edit caught nine of the 13. GPT-6.2 Sol picked five and GPT-6.1 Terra six in the first comparison. When we explained the stopping rule, Terra caught ten in one presentation and seven in the other.

**[What if a control can count only once?](followup/distinct-check/)** With reuse, losses preceded six fewer next-call failures than controls. Across all largest subsets with distinct controls, losses preceded 16 to 21 more failures in 150 pairs.

**[What happened when we reran the same edits?](followup/reruns/)** Two tests passed before their respective edits, failed afterward and passed in the target revisions. Both came from one project. A separately selected control passed throughout. These reruns used a new environment.

[Public abstract](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [Read the paper](paper.pdf) · [Full text and tables](paper.md) · [LaTeX source](manuscript/) · [Public dataset](https://sciencetostartup.com/research/when-the-pass-count-holds/data/) · [Run ledger](results/runs.csv) · [Interactive exercise](https://sciencetostartup.com/research/when-the-pass-count-holds/demo/) · [Companion essay](https://musaeminozdem.com/writing/which-test-failed) · [Study protocol](docs/protocol.md)

On Hugging Face, [explore all 500 runs](https://huggingface.co/datasets/muse26/swe-ci-test-transitions) or [try the Amaranth and Bake exercises](https://huggingface.co/spaces/muse26/long-horizon-coding).

Two consecutive Amaranth reports show **595 passes out of 744**. Only two tests changed status. A switch test began passing. A reset-shape test began failing. One step later both passed.

| Test | 02 | 03 | 04 |
| --- | --- | --- | --- |
| Enum switch | Fail | Pass | Pass |
| Reset shape | Pass | Fail | Pass |
| Total passes | 595 | 595 | 596 |

**[New analysis · If you can look at one edit, which one should it be?](followup/decision/README.md)** · [Reproduce offline](followup/decision/check.py)

## What changed in two reports with 595 passes

[Matched comparisons and the complete sixth archive](followup/README.md#what-a-previous-failure-predicts) · [Follow-up checks](followup/README.md) · [Companion essay](https://musaeminozdem.com/writing/which-test-failed)

The paper is edition 2.0. The dataset and its verifier have their own release number, 1.1.0. Cite the paper for the finding and give the repository commit for any later checks.

OpenAI Codex agents prepared the follow-up for Musa Emin Ozdem. It has not had independent human review. The linked paper records the original contributions.

[Eight studies of agent evaluation](https://sciencetostartup.com/research/agent-evaluation/)

[SWE-CI](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [SREGym](https://sciencetostartup.com/research/sre-incident-diagnosis/) · [RSIBench](https://sciencetostartup.com/research/recursive-self-improvement/) · [Ramsey checkpoints](https://sciencetostartup.com/research/scientific-discovery/) · [WebArena-Pro](https://sciencetostartup.com/research/computer-use/) · [DuplexWorld-Omni](https://sciencetostartup.com/research/multimodal-agents/) · [DivEMT and QE4PE](https://sciencetostartup.com/research/economically-valuable-knowledge-work/) · [MMLU-Pro debate](https://sciencetostartup.com/research/multi-agent-calibration/)

## Twenty attempts at 82 out of 84

In [one run on Bake](examples/bake/), the same 80 tests passed on every attempt after baseline. The other four switched sides between attempts. The Python files at attempt 19 match those at attempt 9 byte for byte. On the same task, another agent made a similar swap at 82 and passed all 84 tests one attempt later.

[Compare the 51 reports](examples/bake/stages.csv) · [See the actual assertion differences](examples/bake/mismatches.csv) · [Rebuild both tables](examples/bake/bake.py)

Both the reference and the final Opus snapshot passed all 84 tests. We [compared their indentation rules in isolation](examples/bake/probe/). When we added a second target with a command of its own, the Opus rule changed the indentation of an earlier line. The reference rule left that line alone. The supplement includes all five inputs and ten outputs.

## What we checked

The [SWE-CI paper](https://arxiv.org/html/2603.03823v4#S4) discusses a test that passed before an edit and failed afterward. Its [public summary implementation](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L47-L113) tracks whether the capped count falls. When the flag is one, do we still see an earlier pass fail?

We examined 500 runs across the same 100 tasks in five [released trajectory archives](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD). We took the smallest five files by compressed size in the v1 iFlow TDD directory. The selection favors affordable reproduction and can bias results.

| Archive, 100 runs each | Zero_reg. = 1 | With a matched loss | All affected tests passed at end |
| --- | ---: | ---: | ---: |
| Claude Opus 4.6 | 76 | 22 | 22 |
| Claude Opus 4.7 | 79 | 12 | 12 |
| GLM-5.1 | 60 | 16 | 15 |
| GPT-5.5 | 68 | 13 | 13 |
| Qwen3.7-Max | 62 | 12 | 11 |
| **Total** | **345** | **75** | **73** |

Each run counts once. **75 of 345 (21.7%)** contained a loss under the matching rule. We required the same full pytest ID, identical adjacent ID sets, passing setup and teardown, a passing call followed by a failed call, matching file hashes in both states and target, and a normal target pass. Of 280 runs with strictly rising raw totals, 45 also contained a loss. The two affected runs with outstanding failures concern the same Bake task.

These are recorded outcomes. A timeout can fail a call. We have no causal estimate of software defects and no basis to revise the original leaderboard. The score implementation is pinned. The exact provenance of Figure 6 is still open. This study has not been peer reviewed.

## What changed in version 2

We traced 246 affected tests to the start and end of their runs, counting each test once per run. In 193 cases the test passed at both endpoints. Comparing those endpoints alone would miss every failure in between.

The revision also combines the strictest count and test stability checks. In 239 runs the raw total rose at every step, and the test roster and Python files under `tests/` matched throughout, including the target. We found a loss in 42 of them. The paper now includes the Bake comparison above.

The [version 1 paper](https://doi.org/10.5281/zenodo.25668982) and [original analysis](https://github.com/tirtilaklak/long-horizon-coding/tree/494059a819d047d50055e3583a816d93f440d336) remain available. Both versions use the same data and primary event definition. [Build the PDF and figures](manuscript/) from the tables here.

## Check the tables offline

[Download checker 1.1.0 and the SWE-CI tables](https://github.com/tirtilaklak/long-horizon-coding/releases/download/v1.1.0/swe-ci-test-transitions-1.1.0.zip) · [Release checksums](https://github.com/tirtilaklak/long-horizon-coding/releases/download/v1.1.0/SHA256SUMS) · [Exact version 2 manuscript commit](https://github.com/tirtilaklak/long-horizon-coding/tree/9b95381555d1eaf822179a205a5009efcba5f21d)

The first checker missed six kinds of damage, including impossible pairs of attempts and an empty summary. The [new checker](docs/verification.md) verifies a pinned inventory and reconciles the contents separately. All four original tables are unchanged. A new [supplement](supplement/raw_counts.csv) gives the sequences needed to check the raw growth flags. Keep the [original download](https://sciencetostartup.com/research/when-the-pass-count-holds/data/Long-Horizon-Coding-Dataset.zip) for provenance.

Use Python 3.11 or later. After checking the ZIP digest against the release, unpack it and run the first command. The second command checks the separate SWE-Chain supplement in this repository. Both use only the standard library.

```sh
python verify.py
python chain/audit_chain.py
```

The first command checks ledger consistency. The second checks the conditional bounds on 606 SWE-Chain repairs. Neither substitutes for reconstructing the tables from their sources.

## Rebuild from the original archives

On Linux install libarchive with Zstandard support, for example Debian's libarchive13 or libarchive13t64. Use a fresh working directory with at least 6 GB free. The main archive downloads total 4,279,880,166 bytes. The separate SWE-Chain supplement downloads about 421 MB. No model API keys, Docker or agent executions are needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m unittest discover -s chain -v
python fetch.py data
python scan.py data/*.tar.zst
python audit.py data --output rebuilt --raw-counts rebuilt_counts.csv
diff -ru results rebuilt
cmp supplement/raw_counts.csv rebuilt_counts.csv
python case.py data
python chain/audit_chain.py --download
```

The scan verifies archive sizes and SHA-256 digests in [inputs.json](inputs.json). It streams each archive without extracting or executing its source. Local caches contain node IDs and digests. Keep them private. If a network proxy strips byte ranges, download the five files directly at the revision linked above and begin at the scan step. The scan fails on any digest mismatch.

The [results dictionary](docs/fields.md) documents all four ledgers, matching exclusions and sensitivities. A blank outcome means we did not evaluate that run for the primary question. For an exact two-test example, run case.py on the Opus 4.6 cache alone. To explore without downloading raw archives, open [demo/index.html](demo/index.html) locally.

## Two proposed changes for SWE-CI

An unreadable iteration log can leave the previous task’s numbers in the summary. A [three-task reproduction](benchmark/swe-ci/cli_example.py) shows how this happens. [Patch 01](benchmark/swe-ci/01-skip-invalid-logs.patch) reports the missing record and summarizes only the available tasks. The incomplete result needs a coverage label. We ran the official summary command before and after the change on all 500 archived logs used here. Every score stayed the same.

[Patch 02](benchmark/swe-ci/02-test-transitions.patch) adds an optional test-level comparison. In the Amaranth example, it reports 594 retained passes and one failed call among the previous 595. The reset test passed again in the next report.

We submitted both patches upstream in [pull request 7](https://github.com/SKYLENAGE-AI/SWE-CI/pull/7) and [pull request 8](https://github.com/SKYLENAGE-AI/SWE-CI/pull/8). Both apply to the pinned upstream revision. [Reproduction instructions and test outputs](benchmark/swe-ci/) are included. These are proposals. The example with a malformed log is synthetic. It gives no reason to revise the historical leaderboard.

## Add a paired check

```sh
python paired_report.py before.json after.json --target target.json
```

Use pytest-json-report documents with per-test stages. The small reporting tool counts retained IDs, failed calls and missing follow-up. Every input, including the target, must have a complete summary and unique, nonblank IDs. Missing tests, skips and abnormal phases in valid reports count as unobserved. The three counts sum to the earlier passes in scope. It cannot verify file bytes from reports alone. The full study additionally requires file hashes and a stable roster. Keep the existing score alongside any new report.

The [SWE-Chain supplement](chain/) explains what can still be inferred when only counts survive. Its bounds are conditional on a common test universe. Its denominators and outcomes differ from those of SWE-CI.

## Replications and corrections

Please [report a replication or discrepancy](https://github.com/tirtilaklak/long-horizon-coding/issues/new?template=replication.yml). A matching run is useful too. Include its digest, the scoring revision, the number of runs with and without paired reports, and any disagreement with a repeated evaluation. Do not paste model transcripts or private logs. A useful next test repeats adjacent states in randomized order under the same dependencies.

Use [CITATION.cff](CITATION.cff) for the author and version. Pin a commit when citing a result. [Source and reuse notes](NOTICE.md) distinguish the original benchmarks and their terms. Musa Emin Ozdem set the research direction, analyzed the evidence with Claude Code and OpenAI Codex, and takes responsibility for the findings. Codex agents designed and ran the analyses and drafted the manuscript. Claude reviewed earlier proposals.

## Source check · 30 December 2026

In the first 128 MiB of a seventh SWE-CI archive, Amaranth went from 568 to 582 passes out of 744. The test_construct_signal test failed after passing. It passed again at 594. All 33 Python test files under tests/ were unchanged across those steps. The reports alone cannot establish a reproducible defect.

[Original source](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) · [Check the calculation](https://sciencetostartup.com/research/tools/evidence/#long-horizon-coding) · [Study plan](https://sciencetostartup.com/research/tools/participate/protocol/)
