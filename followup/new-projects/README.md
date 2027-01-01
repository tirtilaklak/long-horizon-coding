# Five new passes, one old failure

A release reviewer can miss a failure even when the pass count rises after every edit. In [When the Pass Count Holds](https://doi.org/10.5281/zenodo.25675714), the same 100 tasks recur across five archives. We checked the finding on **63 projects absent from that study**. Each project contributes one task. Qwen3.7-Max worked in OpenCode on the [SWE-CI v2 split](https://huggingface.co/datasets/skylenage-ai/SWE-CI/blob/766e41b3a2606f220d30b9ae27f3bb68b262c611/metadata/default_v2.csv).

The primary archive uses test-driven development (TDD). We use the archive label RDD for the second set of runs by the same model. Twelve projects had missing observations. Among the complete histories, 17 had a decline in the capped pass count. Of the remaining 34, **13 had a passing test fail after an edit**. The original counterexample holds on new projects. This comparison cannot show whether failures are more common than in the earlier study. The task mix and agent software changed.

## A reviewer sees 78 passes, then 82

The first affected TDD project in alphabetical order was [Apitally](https://github.com/apitally/apitally-py). Before the fourth edit, 78 of 89 tests passed. Five began passing at the fourth edit, and one of the previous 78 failed. That left 77 retained passes and five new ones.

| Apitally | Edit 3 | Edit 4 | Edit 5 |
| --- | ---: | ---: | ---: |
| Total passed | 78 | 82 | 88 |
| Same test | Pass | Fail | Pass |

The same 89 test IDs appeared throughout the run and in the reference. All 27 Python files under `tests/` matched byte for byte. The failed call had normal setup and teardown. Its [ID digest](results/events.csv) starts with `66296a4b`. It passed at edit five. The record leaves open what a rerun of edit four would have shown.

The first eligible project without a qualifying loss was [vpype](https://github.com/abey79/vpype). Its first edit raised the count from 1,294 to 1,320. Both rosters listed 1,535 tests, but 119 IDs that passed before the edit were absent afterward. Those follow-ups are unknown. All 786 IDs in the TDD aioftp run stayed on the roster. Every previous pass survived each of the four edits. [See the comparison rows.](results/steps.csv)

## How often the reports disagreed

We required a normal passing call followed by a failed call on the same full pytest ID. Both reports had to list the same tests. The test file had to match the reference byte for byte, and the call had to pass in the reference. The initial gap counts tests that pass in the reference but did not pass at baseline. The benchmark caps later totals at the baseline pass count plus that gap. For the strictest check, the raw total had to rise at every edit. The full roster and all Python files under `tests/` also had to match the reference throughout.

| New projects only | TDD, primary | RDD, second archive |
| --- | ---: | ---: |
| Scheduled | 63 | 63 |
| Missing observation | 12 | 15 |
| Complete, capped count fell | 17 | 18 |
| Affected among eligible | **13/34** | **14/30** |
| Fraction and 95% Wilson interval | 38.2% (23.9–55.0%) | 46.7% (30.2–63.9%) |
| Raw total rose at every edit | 11/28 | 8/21 |
| Strictest check | 11/27 | 7/20 |
| Still failed at the next edit, by event | 9/66 | 13/106 |
| Still failed in the final report, by event | 0/66 | 0/106 |

Each affected project counts once in its archive. A test can contribute several events. The 66 TDD events involved 57 distinct project and test combinations. The 106 RDD events involved 98 combinations. Every lost test passed at the last observation. This tells us what a reviewer would miss by comparing only the endpoints. It tells us little about how often failures persist.

### Why the last edit found nothing

A loss counts only if the test passes in the reference revision. At the final edit, 33 of the 34 eligible TDD histories and 28 of the 30 RDD histories had every reference pass in their passing set. That includes every affected history. By definition, none of those last edits could show a qualifying loss.

In the [frozen run table](results/runs.csv), `resolved` only means the pass count reached its ceiling. The [recovery table](results/recovery.csv) reports `reached_cap` and `final_gap_zero` separately for each eligible history. Only the second checks whether every reference pass appears in the final report. Run `python3.11 -IBO recovery.py` to check both fields.

A total at the cap can hide a different result. In the TDD vpype run, the count reached the cap of 1,332 at edit two. At edit twenty, 119 reference passes were still missing. A reviewer needs the IDs to tell which tests came back. In each archive, one eligible history even had a drop in raw passes that the cap hid.

### Comparing the two archives

Only 21 projects qualified in both archives. Seven had losses in both. One had a loss in TDD alone and four in RDD alone. Nine had none in either. The first affected project in RDD was aioftp. At the second edit, 31 tests started passing and two stopped, taking the total from 332 to 361. The same task had no qualifying loss in TDD. [Check both histories.](results/runs.csv)

The intervals assume independent projects and describe the scale of sampling uncertainty. These are fixed, selected archives. Removing one eligible project at a time gives 36.4–39.4% in TDD and 44.8–48.3% in RDD. If every unavailable run had qualified, counting none or all of them as affected gives extreme ranges of 28.3–54.3% and 31.1–64.4%. These scenarios do not estimate how often a real release would break. [Summary](results/summary.json) · [Project omissions](results/omit.csv)

## Choosing one edit

An inspection compares two consecutive reports. The first edit compares the baseline with the first recorded attempt, even when their totals match. Two models saw only the arrays of capped pass totals, with one choice per project. We used the projects with two or more edits. Eighteen TDD histories and 14 RDD histories had no qualifying failure to find. Both reviewers still had to choose an edit in each.

| Histories where the chosen edit disclosed a loss | TDD | RDD |
| --- | ---: | ---: |
| Eligible histories with a choice | 31 | 28 |
| Histories with any loss | 13 | 14 |
| First edit | **9** | **8** |
| Last edit | 0 | 0 |
| Smallest gain, earliest tie | 5 | 6 |
| Largest gain, earliest tie | 6 | 7 |
| Uniform draw, exact expectation rounded | 4.90 | 5.47 |
| GPT-6.2 Sol | 5 | 6 |
| GPT-6.1 Terra | 6 | 7 |

Neither model found more affected projects than the first-edit rule. In TDD, Sol caught one history that the first edit missed and missed five that the first edit caught. Terra caught no additional history and missed three. The two-sided exact paired tests give *p* = 0.219 and 0.250. In RDD those counts were two versus four and one versus two, with *p* = 0.688 and 1.000. Few projects changed hit status, even when reviewers chose different edits. The paired tests assume independent outcomes across projects. A single model reply covered every project in an archive, so its choices may be related. These comparisons give little evidence for adopting a general review policy.

The [advance plan](model-plan.md) specifies the prompt and scoring. The models answered separately at medium reasoning effort on Standard service, with hosted tools disabled. All 118 choices were valid. [The four replies](exercise/) and [their scores](results/review.json) are available alongside the [call records](calls.csv). The task measures whether the chosen edit contains a recorded loss. It cannot attribute the failure to the edit.

Inspecting only **flat** totals took 36 checks and caught 1 of 13 affected TDD histories. It took 66 checks and caught 4 of 14 in RDD. Inspecting every adjacent pair took 143 and 189 checks across all eligible histories. That last procedure defines what we counted as a loss.

## What changes when a reviewer knows when a run might end?

After the first exercise we checked how much the random comparison depends on including the last edit. We used the same 31 TDD histories and 28 RDD histories with at least two edits. Each choice still costs one inspection.

| Histories found | TDD | RDD |
| --- | ---: | ---: |
| First edit | 9 | 8 |
| Expected under a uniform draw over all edits | 4.90 | 5.47 |
| Expected under a uniform draw excluding the last edit | 7.09 | 6.87 |

The last rule selects the first edit automatically in a two-edit history. With independent draws across the archived histories, it would match or exceed the first-edit total 17.4% of the time in TDD and 34.6% in RDD. These probabilities describe the random rule on this fixed set of histories.

### Giving the reviewer the same information

We ran a second exercise on those histories. We rewrote the common instructions to describe the reference test requirement. One version added a paragraph explaining that a run can end once all reference passes are present. Neither version identified which runs ended that way. Form B reversed the order of the histories and reassigned their labels. The edits inside each history stayed in order.

Sol stopped choosing the last edit when it saw the explanation. On each TDD form, it went from 19 last-edit choices to none and found two more affected projects. On each RDD form it went from 12 to none and found one more.

| Affected histories found | Form A, common | Form A, informed | Form B, common | Form B, informed |
| --- | ---: | ---: | ---: | ---: |
| Sol, TDD | 5 | 7 | 5 | 7 |
| Terra, TDD | 6 | 7 | 3 | 10 |
| Sol, RDD | 6 | 7 | 6 | 7 |
| Terra, RDD | 7 | 7 | 5 | 4 |

Terra found 10 of the 13 affected TDD histories on informed form B, one more than inspecting the first edit. It found seven on informed form A. With only the common instructions, Terra changed its choice on all 31 TDD histories between forms. Sol kept the same choice on all 31.

| Projects with the same choice on both forms | TDD, common | TDD, informed | RDD, common | RDD, informed |
| --- | ---: | ---: | ---: | ---: |
| Sol | 31/31 | 30/31 | 28/28 | 24/28 |
| Terra | 0/31 | 10/31 | 23/28 | 20/28 |

All 472 choices in the 16 replies were valid. Each form involved a fresh response, so we cannot separate sensitivity to order from variation between responses. The [exploratory plan](stop-plan.md) came after the original results. The [prompts and replies](stopping/) and [paired scores](results/stopping.json) let readers check which histories changed. The same projects recur throughout.

## Could two reports disagree before an edit?

An [exploratory check](snapshot-plan.md) compared the starting reports in both archives. The complete set of recorded Python files and test IDs matched on 54 new projects. Three of 60,474 comparable calls disagreed across two projects, zmirror and kedro-mlflow. At the target revisions, none of 96,129 comparable calls across 62 projects disagreed. The archives cannot establish that all other files or the runtime matched. Within eligible histories, the 12 TDD and 34 RDD adjacent pairs with identical Python files had no qualifying loss. [Endpoint comparisons](results/endpoints.csv) · [Adjacent comparisons](results/python_edits.csv)

After seeing these disagreements, we restricted the analysis again. Among projects with comparable baselines and targets and no normal pass versus failure at either, 13 of 31 qualified TDD projects and 12 of 28 qualified RDD projects had losses. Removing only the specific test IDs that disagreed at baseline excluded three RDD events and no TDD events. The affected project counts stayed the same. [Sensitivity check](results/sensitivity.json)

## What a reviewer can use

Compare full test IDs on every adjacent pair of reports. Show retained passes separately from failed calls and missing observations. If the same test failed with the same test file, rerun it on both revisions under the same dependencies before deciding whether to block a change. These records cannot measure the cost of a review or tell us which failures affected a user.

## Check the evidence

The [local plan](protocol.md) predates inspection of these v2 outcomes. It has no external registration. The [selection table](selection.csv) identifies the 63 new projects and the 37 that overlap the earlier study. We checked the full compressed archives against the [pinned digests](inputs.json). [The source notes](NOTICE.md) explain the licenses and attribution.

Run `python3.11 -B verify.py` to rebuild the results from [anonymous test records](cards.jsonl.gz). The [full instructions](reproduce.md) include a second calculation using full test IDs from the original archives. Both implementations share the same reader. No archived program ran here.

Prepared by OpenAI Codex for Musa Emin Ozdem · 1 January 2027. This extends the original analysis to new projects. Independent human review remains open.

## What did Terra find that a first-edit check missed?

In this replay the model chose one edit per completed history. A hit means the chosen edit contained a hidden loss. Among the 31 TDD histories with at least two edits, 13 contained a lost pass behind a steady or rising count. Checking the first edit caught nine. On Form B, given the stopping rule, Terra caught ten. That extra hit hides a trade. **Terra found two histories the first edit missed and lost one that it caught.**

On Form A with the same information, Terra recovered three others and lost five, for seven hits. Only one extra history appeared among Terra’s finds on both forms. The table compares the same histories, even when the order changes.

| Informed TDD choice | Both methods caught it | Only the first edit | Only the model | Neither, among 13 affected |
| --- | ---: | ---: | ---: | ---: |
| Terra, A | 4 | 5 | 3 | 1 |
| Terra, B | 8 | 1 | 2 | 2 |
| Sol, A | 4 | 5 | 3 | 1 |
| Sol, B | 4 | 5 | 3 | 1 |

The input is the [stopping comparison](stopping/), which differs from the earlier exercise. The comparison reuses saved answers. Two presentations tell us little about the frequency of these outcomes on new projects. This is a retrospective choice. Before switching, a team could test new projects with only the information available at review time and record the severity of misses and time spent inspecting each choice.

Run `python3.11 -IBO decision_check.py` in this folder for the [offline calculation](decision_check.py). This exploratory check uses existing records. OpenAI Codex prepared it for Musa Emin Ozdem with input from GPT-6.2 Sol and GPT-6.1 Terra.

### Reuse check

The frozen project selector checked the joined length of two commit suffixes. It remains available as originally run. The scanner now checks six hexadecimal characters per suffix and rejects repeated task IDs. The reducer, analyzer and separate cross-check now reject unrecognized summary columns, including zero counts. The released counts are unchanged.
