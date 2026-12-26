---
title: Did the same tests pass?
emoji: 🧪
colorFrom: blue
colorTo: green
sdk: static
app_file: index.html
short_description: Inspect two real test histories from SWE-CI.
tags:
  - software-engineering
  - agent-evaluation
  - reproducibility
datasets:
  - skylenage-ai/SWE-CI-trajectory
---

# Did the same tests pass?

**Musa Emin Ozdem** · Long-horizon coding

The same 744 tests ran twice. Each time 595 passed. Can you tell whether every earlier pass survived?

Use the Amaranth exercise to make a judgment before you see the individual results. Then compare two runs on Bake. The last two failures in one run tell a different story than the last two failures in the other. One clearly labeled simulation replaces a failure with a skip.

[Paper](https://sciencetostartup.com/research/when-the-pass-count-holds/) · [Reproduction code](https://github.com/tirtilaklak/long-horizon-coding)

## Evidence

The two cases are selected illustrations. Neither estimates a model’s reliability. A test can fail because of its environment or timing. A matched failure alone does not establish that a particular change caused a defect.

The recorded examples use derived counts and test outcomes from [SKYLENAGE-AI’s SWE-CI trajectory release](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD), labeled Apache-2.0. See [Chen et al., §4.3](https://arxiv.org/pdf/2603.03823v4#page=7) and the [public summary function](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L47-L113). This is an independent analysis. The Space includes no upstream code snapshots or raw logs.

| Task | Archive | Checkpoints |
| --- | --- | --- |
| `amaranth-lang__amaranth__46e0a0__a4402b` | `claude-opus-4.6.tar.zst` | 02, 03, 04 |
| `ebodshojaei__bake__cbb2b0__144d85` | `glm-5.1.tar.zst` and `qwen3.7-max.tar.zst` | 00, 19, 20 |

The evidence panel includes report hashes. To check them, hash each original `test_report.json` as bytes before parsing it. Match the full parameterized pytest node IDs across checkpoints. Check setup, call and teardown outcomes separately.

## Run locally

Open `index.html` in a browser. This is a static, self-contained exercise with no remote scripts, API keys, or analytics. JavaScript enables immediate feedback. The exercise stores no responses.

## Collaborate

Benchmark maintainers can [open an issue](https://github.com/tirtilaklak/long-horizon-coding/issues) with a public run ID and two adjacent test summaries. Include the scoring revision and explain how the runner marks skipped or uncollected tests. Please omit private logs and credentials.
