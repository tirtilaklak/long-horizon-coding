# When the Pass Count Holds

A test-level audit of long-horizon coding agents in SWE-CI

**Musa Emin Ozdem**     ·     ScienceToStartup     ·     26 December 2026     ·     [ORCID 0009-0002-9130-9101](https://orcid.org/0009-0002-9130-9101)

### Abstract

A coding agent can lose an earlier pass without reducing the total number of passing tests. How often does this matter in a released benchmark? We reconstructed SWE-CI’s public zero-regression flag for 500 runs on 100 tasks in the five smallest v1 iFlow TDD archives. Of 345 runs whose capped pass counts never declined, 75 (21.7%) contained a passing test that subsequently failed on an adjacent step. We required matching test IDs, stable test rosters across the pair, an unchanged test file and a pass in the target report. In 73 of the 75 runs, every affected test passed at the final observation. Even when raw pass counts rose at every step, 45 of 280 runs contained a loss. The result measures disagreement between two descriptions of a run. It does not establish that an edit caused a defect. We propose reporting changes in test identity and final recovery alongside the count.

### One change in Amaranth

In a released run on the Amaranth hardware design library, the test suite returned the same totals on successive attempts. One test concerned a switch over an enumeration. Another checked whether a reset value had the expected bit width. Their outcomes traded places.

|Observed result|Step 02|Step 03|Step 04|
|---|---|---|---|
|Switch over an enum|Failed|Passed|Passed|
|Reset value shape|Passed|Failed|Passed|
|Total passes|595|595|596|
|Total failures|149|149|148|

**Table 1.** The same 744 test IDs ran at each step. The two tests shown were the only ones to change status between steps 02 and 03. The [example script](https://github.com/tirtilaklak/long-horizon-coding/blob/main/case.py) reconstructs the table from archived reports.

A maintainer looking at the final version sees two passes. A maintainer deciding whether to keep the intermediate version needs to know which test failed. The distinction matters whenever an intermediate version becomes someone else’s starting point.


---

## Two ways to read the same run

The [SWE-CI paper, Observation 3](https://arxiv.org/html/2603.03823v4#S4), describes a regression as a previously passing test failing because of a code change. The [public summary function](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L47-L113) compares the number of passes at successive steps. A count alone cannot distinguish the exchange in Table 1 from a history in which neither test changed at step 03.

### The count rule

Let P be the set of initially passing IDs and T the set passing in the target report. In a complete observation, the next pass total equals the previous total plus gains minus losses. A nonnegative change requires gains to cover losses. It places no requirement that losses equal zero.

The [runner](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/tools.py#L113-L164) defines the initial gap as the number of IDs in T absent from P. The public cap is the initial count plus that gap. This equals the size of the union of T and P. It can exceed the target count when a test passes only in the initial report.

For each log, we kept the initial count and clipped subsequent pass counts to the interval between zero and the cap, up to 20 attempts. Missing pass fields contribute zero. The public function repeats the last value to fill a short run. This leaves its monotonicity unchanged. We counted no padded steps as new observations.

**Zero_reg.** equals one when the clipped series never falls. **ZRR** also requires reaching the cap. We analyze the first flag and report the second separately.

### Selection and provenance

We used the [five smallest compressed archives](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) in the v1 iFlow TDD directory at revision 8069ce71. This kept the primary download near 4.28 GB. Smaller archives can favor shorter runs. Each supplied the same 100 task IDs across 68 repositories. One model archive on one task is one run.

This is retrospective. We inspected the code and an example report before writing the [analysis plan](https://github.com/tirtilaklak/long-horizon-coding/blob/main/docs/protocol.md). Opus 4.6 served as the development case. The other archives share tasks. They do not form an independent holdout.

> The analysis concerns a specified public function and specified released logs. We did not establish which script produced Figure 6 or reconstruct any published model ranking.


---

## What counts as a lost pass?

For each run that satisfied the count rule, we linked every logged state to its pytest report. We checked the full summary and independently recomputed the gap against the target’s passing IDs.

### Primary rule

A run counts once if any consecutive pair meets all the conditions below. The same ID can contribute several events within one run.

|Check|Reason for the restriction|
|---|---|
|Exact pytest ID|Match the full name including parameters. Reject duplicate IDs.|
|Clean execution stages|Require successful setup and teardown in both reports. Require a passing call followed by a failed call.|
|Same roster|Require identical sets of reported test IDs on the two sides. A skipped test is never counted as a failed call.|
|Same test file|Match the file’s SHA-256 digest in both snapshots and the target. Require that test to pass normally in the target.|

### What was observable

The five archives contain 2,917 logged attempts after the initial states. Of these, 385 have gap −1. The [runner code](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/run.py#L151-L204) uses this value for attempts that failed to produce a retained evaluation. They are not test failures. None occurred in the 345 runs satisfying the count rule.

For those runs we matched 1,481 non-target reports, including the 345 initial observations. Of 1,136 adjacent pairs, 1,041 had identical rosters. The other 95 pairs were ineligible to establish a primary event. A run without an observed event can still have an unjudged transition.

### Limits on attribution

An unchanged test file does not fix dependencies or runtime conditions. Some failing calls in these reports mention a timeout or cancellation. A passing test can also become obsolete after a change in requirements. We did not rerun agent code, reproduce the failures in fresh environments or adjudicate the intended behavior.

> A loss is an observed transition between two test results. Its cause and its importance to a user remain separate questions.


---

## What the count missed

Of 345 runs labeled zero-regression by the count rule, 75 contained at least one qualifying loss. Those runs cover 41 of the 95 tasks and 31 of the 66 repositories represented in this group.

|Released archive|Count flag|With a loss|All back at end|
|---|---|---|---|
|Claude Opus 4.6|76|22|22|
|Claude Opus 4.7|79|12|12|
|GLM-5.1|60|16|15|
|GPT-5.5|68|13|13|
|Qwen3.7-Max|62|12|11|
|Total|345|75|73|

**Table 2.** Each archive has 100 runs. Each column narrows the preceding group. The last column requires a final passing call on every ID with an observed loss. It says nothing about tests that were never lost or never passed.

### Recovery changes the interpretation

There were 322 loss events across 145 adjacent pairs. In 92 pairs the clipped count rose. In the remaining 53 it held steady. Counting each ID just once per run leaves 246 distinct run and test combinations. Of those, 242 passed at the end.

The four remaining IDs all came from one task in Bake. Two runs began at 72 passes and stayed at 82 for the next 20 steps. In each run, two IDs failed ten times apiece after passing. Those four IDs account for 40 events. Counting each event as a defect would badly distort this example.

In the GLM-5.1 run, the two tests failed initially, passed later and failed again. In Qwen3.7-Max the two affected tests passed initially. A comparison restricted to the endpoints misses the former history entirely for those IDs.

### Relevance to the final result

Among the 334 runs also marked resolved under ZRR, 71 contained a qualifying loss. The flag can coexist with a temporary failure and a successful finish. The [run ledger](https://github.com/tirtilaklak/long-horizon-coding/tree/main/results) preserves both observations.


---

## Would a stricter rule settle it?

Even a reviewer who accepts only runs with a rising raw count at every step would still select 45 histories with a lost pass. That is 16.1% of the 280 such histories in the flagged group.

|Restriction within the 345 flagged runs|Runs|With loss|Share|
|---|---|---|---|
|Primary rule|345|75|21.7%|
|Raw count never falls|342|72|21.1%|
|Raw count always rises|280|45|16.1%|
|Same roster and Python test tree throughout, including target|281|62|22.1%|
|At least two attempts|251|75|29.9%|

**Table 3.** Each row starts again with the flagged group. The tree check compares every regular Python file under tests/ by path and digest. It does not compare implementation code, fixtures elsewhere or the execution environment.

### Opportunity and concentration

None of the 94 single-attempt runs in the flagged group met the loss rule. Longer runs offer more chances to see a loss. Difficulty, stopping policy and archive selection also influence duration. A comparison between rows cannot isolate an effect of length.

Leaving out one repository at a time gives a range of 20.8% to 22.5%. This is a sensitivity check. The repeated tasks and deliberate selection of small archives make a population confidence interval or a model ranking inappropriate.

### Other definitions

Requiring the lost ID to have passed at the initial state leaves 68 affected runs. Relaxing the matching rule to a normal pass and subsequent failed call on the same ID, regardless of target, roster or file, gives 80. These are different questions.

The 155 runs with a falling count lie outside the primary comparison. An empty report can drive the public count down. We do not label those runs as confirmed losses or use them to estimate sensitivity, specificity or a corrected leaderboard.


---

## When only group counts survive

SWE-Chain records package upgrades and an optional repair within an upgrade. The [released summaries](https://huggingface.co/datasets/For-Anonymous-Submission-90/SWE-Chain-Results/tree/ec34382f6075306590a39613f1c4f390d06079db) let us ask a weaker question. Given the reported counts, must some Build pass have received a negative verdict at the first repair?

### A lower bound with missing observations

Assume a fixed universe of N target-reference passes and a stable partition into upgrade tests, other prior passes and other prior failures or errors. Within group g, let a and b be Build passes and negatives. Let c and d be Fix passes and negatives. Unobserved IDs need not enter either count.

If x Build passes turn negative, the group must contain at least a + d − x distinct IDs. It also needs room for both observed totals. Its size is therefore at least max(a + b, c + d, a + d) − x. Sum over groups and use the capacity N to obtain the first bound. The second follows because a loss requires both a pass and a negative.

> Minimum guaranteed losses = max(0, sum of max(a + b, c + d, a + d) over groups − N). An upper bound is the sum of min(a, d) over groups.

### The 606 explicit Build and first-repair pairs

|Total passes at Fix|Forced loss|Ruled out|Unresolved|
|---|---|---|---|
|Higher than Build|12|24|187|
|Equal to Build|1|70|290|
|Lower than Build|22|0|0|

**Table 4.** Among 584 pairs with no decline, the bounds force a loss in 13 and rule it out in 94. The remaining 477 do not establish preservation. Requiring both phases to score all N IDs leaves 12 forced losses in 556 nondecreasing pairs.

In the attrs upgrade to 22.2.0 under Claude Code with Sonnet 4.6, total passes rose from 1,074 to 1,216. The group of 1,064 other prior passes went from perfect to one negative. The [supplement](https://github.com/tirtilaklak/long-horizon-coding/tree/main/chain) shows the row and the assumptions. A scored error can be assigned without a failed test call. These pairs cannot be pooled with Table 2.


---

## What a maintainer should report

Keep the original count for comparison. Alongside it, report how many previously passing IDs passed again, how many failed during the call and how many could no longer be judged. At the last step, recheck the IDs that failed along the way.

### What this adds to prior work

[SWE-Continuum](https://sotalab.ai/blog/swe-continuum) already reports rising scores at 27 of 29 checkpoints with a regression. [LoopsBench](https://arxiv.org/html/2608.00267v2#A7.SS4) carries previously passed tests forward as obligations. [Jiang et al.](https://arxiv.org/pdf/2610.11593#page=8) use SWE-CI histories to select patches for which earlier passes fail and subsequently recover. Temporary losses are well documented.

Our question runs in the other direction. Given that the public count rule declares a run free of regression, what evidence of loss is still present? The primary analysis conditions on the run flag, then compares IDs. We retain cases regardless of eventual recovery and show how the answer changes under stricter checks.

### Reproduction and limitations

Two implementations read the same archives, one with libarchive and one with Python tarfile and Zstandard. All 322 event keys agreed on archive, task, step and test ID. The flags also matched the published Python function on all 500 input series. This is a computational cross-check on shared evidence. Independent replication remains open.

The [code and data](https://github.com/tirtilaklak/long-horizon-coding) include input hashes, a small reporting utility and the [event ledger](https://github.com/tirtilaklak/long-horizon-coding/blob/main/results/witnesses.csv). The analysis did not run untrusted code from the trajectories. A useful replication would retest adjacent snapshots in randomized order and record environment failures separately. The immediate question for such a study is how many reported losses persist on replay.

### Sources and disclosure

Chen et al., [SWE-CI](https://arxiv.org/abs/2603.03823), arXiv 2603.03823v4. [Trajectory release](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD), SHA 8069ce71. [Scoring code](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L47-L113), SHA b2a0620f. Lam et al., [SWE-Chain](https://arxiv.org/html/2605.14415v1), arXiv 2605.14415. Li et al., [LoopsBench](https://arxiv.org/abs/2608.00267), arXiv 2608.00267. Jiang et al., [Runnable Commit Untangling for Coding Agents](https://arxiv.org/pdf/2610.11593#page=8), arXiv 2610.11593. SoTALab, [SWE-Continuum](https://sotalab.ai/blog/swe-continuum), research post.

Musa Emin Ozdem set the research direction. OpenAI Codex agents designed and ran the analyses and drafted this note. Claude reviewed earlier proposals. This working paper has not undergone peer review. [Replication and corrections](https://github.com/tirtilaklak/long-horizon-coding/issues) are welcome.

