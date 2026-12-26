# A repair gained 142 passes. What did it lose?

SWE-Chain supplement · Musa Emin Ozdem

In the archived Claude Code / Sonnet 4.6 upgrade of attrs 22.1.0 to 22.2.0, Build scored 1,074 passes. The first repair scored 1,216. Both phases covered the 1,231 passing tests in the pinned target reference.

| Group | Build passed | Build negative | Fix passed | Fix negative |
|---|---:|---:|---:|---:|
| Upgrade-related | 10 | 157 | 153 | 14 |
| Other tests that passed on the prior code | 1,064 | 0 | 1,063 | 1 |
| Other tests that failed or errored on the prior code | 0 | 0 | 0 | 0 |

The second row forces a loss **if the reference and group assignments stayed fixed**. Every test there passed at Build. One received a negative verdict at Fix. The count alone cannot tell us its ID or why it failed. A negative verdict includes a failure or error, even if the harness assigned it without executing an assertion.

## Reproduce the analysis

Run inside this folder with Python 3.10 or newer. No third-party packages are needed. The first command recomputes the counts on the included [paired observations](pairs.csv) and checks [the expected output](summary.json). The second includes an exhaustive check of tiny histories with missing observations.

```sh
python -B audit_chain.py
python -B -m unittest -v
```

For an independent check against the two original archives, use one of these commands. The download uses about 421 MB. For a local check, put the files named `results.zip` and `original.tar.gz` in the same input directory.

```sh
python -B audit_chain.py --download
python -B audit_chain.py --from-dir /path/to/inputs
```

Both routes verify [file sizes and SHA-256 digests](sources.json) before parsing. They rebuild the CSV and compare both outputs byte for byte. The script reads data inside the archives without executing their code. Add `--write` only to deliberately replace the derived files.

## What the counts establish

The 108 evaluation files contain 1,395 Builds. Only 606 steps include an explicit first repair. Each pair is keyed by chain, configuration directory and both versions. The same upgrade appears under multiple configurations. These are descriptive counts of selected repairs, with no independence assumption.

| Total scored passes | Pairs | Loss forced | Loss ruled out | Unresolved |
|---|---:|---:|---:|---:|
| Increased | 223 | 12 | 24 | 187 |
| Unchanged | 361 | 1 | 70 | 290 |
| Decreased | 22 | 22 | 0 | 0 |
| All | 606 | 35 | 94 | 477 |

Of the 584 pairs with no decline, at least 13 had a scored loss under the assumptions. The other 477 unresolved pairs leave a wide range of possible outcomes. Restricting to the 556 nondecreasing pairs that scored exactly N tests in both phases gives 12 forced, 85 ruled out and 459 unresolved. These figures concern SWE-Chain alone. They cannot verify a result on SWE-CI or estimate how many defects a repair caused.

## How to audit one row

N counts distinct test IDs passing in the target reference. Assume both phases draw on that universe and use the same prior code and group assignments. The released summaries do not establish the exact historical scorer or recover the paired ID histories. All bounds are conditional on these assumptions.

The CSV contains six classification counts per phase. Each adjacent pair gives passes and negatives in one group. They are `tp, fn` for upgrade-related tests, `tn, fp` for other prior passes and `recovered, unrecovered` for other prior negatives. For a group, call its Build counts a and b, its Fix counts c and d. An unscored ID need not belong to either count. Equal totals alone cannot establish equal rosters.

Let x be the number of Build passes that received a negative Fix verdict in this group. The group must contain at least a+b IDs, at least c+d IDs and at least a+d−x IDs by inclusion and exclusion. Across groups the total number of IDs cannot exceed N. Rearranging gives the lower bound. Within each group at most min(a,d) losses can occur.

- Lower bound = max(0, Σ max(a+b, c+d, a+d) − N)
- Upper bound = Σ min(a,d)

A positive lower bound forces a loss. A zero upper bound rules out this particular transition. Otherwise these bounds leave it unresolved. They say nothing about whether skipped checks still work. A maintainer with the original reports can replace the bounds with paired counts and flag inherited collection errors separately.

## Sources and reuse

[Man Ho Lam et al., SWE-Chain](https://doi.org/10.48550/arXiv.2605.14415) describe the task. The [results archive](https://huggingface.co/datasets/For-Anonymous-Submission-90/SWE-Chain-Results/tree/ec34382f6075306590a39613f1c4f390d06079db) is published by For-Anonymous-Submission-90 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The paired CSV and summary adapt those results by selecting explicit pairs, reshaping their counts, adding reference capacities and computing bounds. Reuse the derived data under CC BY 4.0 with this attribution.

Reference counts come from [CUHK-ARISE/SWE-Chain](https://github.com/CUHK-ARISE/SWE-Chain/tree/1cd84f09e41db06d8569d90355fc774d7f494eea/oracle) ([Apache 2.0](https://github.com/CUHK-ARISE/SWE-Chain/blob/1cd84f09e41db06d8569d90355fc774d7f494eea/LICENSE)). See its [classification logic](https://github.com/CUHK-ARISE/SWE-Chain/blob/1cd84f09e41db06d8569d90355fc774d7f494eea/evaluation/chain_compute.py#L111-L220) and [handling of absent tests](https://github.com/CUHK-ARISE/SWE-Chain/blob/1cd84f09e41db06d8569d90355fc774d7f494eea/validation/utils.py#L177-L230). No upstream source code or individual test bodies are included here.
