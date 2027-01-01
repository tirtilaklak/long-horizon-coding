# What if a control can count only once?

A test that passed twice on a clean edit failed on the next call. In the [earlier comparison](../README.md#what-a-previous-failure-predicts), that one control counted 20 times. Another test on the same Bake edit counted 13 times. Reuse was allowed by design.

Counting all 207 comparisons gave six **fewer** next-call failures after a loss than after two passes. Keeping only original pairs and using each control once left 150 comparisons with **16 to 21 more failures** after a loss. When we also allowed the same published controls to change partners, the range widened to **16 to 23 more failures**. Both ranges cover every assignment that retains the largest possible number of pairs under its rule.

## At what point does the comparison reverse?

Allowing each control to count up to 13 times retains 200 pairs. The loss side has one more next-call failure. At 14 uses the sides tie. At 15 uses the control side has one more failure. Every cap from one through 13 gives a positive difference, even if we choose the least favorable set of pairs. Removing Bake leaves the difference positive at every cap. In the sixth archive no test control appears twice.

Why does one extra use change the answer? Both Bake controls mentioned above failed on their next call. All 33 loss-side observations paired with them passed next. Once the cap reaches 13, only the control that appeared 20 times can count again. The number of failures on the loss side stays at 28. At caps of 13, 14 and 15, the control side counts 27, 28 and 29 failures. Each extra count represents the same failed call.

For this [exploratory check](reuse.csv), added on 1 January 2027, we keep the most pairs each cap allows. Each loss occurs once. Within each control group, take the smallest or largest scores up to the cap. The [code](reuse.py) independently tracks all attainable sums at each group size and checks that a repeated control always has the same outcome. Run `python3.11 -IBO followup/distinct-check/reuse.py` from the repository root.

The crossover measures the influence of repeated observations on these matches. Choosing the cap after seeing the sign would bias a prediction study. Set the unit of review before seeing outcomes on a new project.

## What if the reviewer chooses another control?

The published ledger lets us try 220 eligible links for 207 losses in the first five archives and 28 links for 26 losses in Sonnet. We kept each test observation at most once, withheld both next calls and assigned the largest possible number of pairs. We then repeated the assignment in reverse order of control preference. The [original ranking](rematch-plan.md) and the [reversed ranking](alternate-plan.md) were set after seeing earlier results.

The reversed ranking changed four links in the first five archives and two in Sonnet. Both rankings gave the same [failure totals](rematch.csv). Among 150 pairs in the first five archives, 23 loss tests failed next against three controls. Without Bake, the counts were 23 and one in 147 pairs. In Sonnet, the counts were ten and zero in 26 pairs.

### Every maximum assignment among the published controls

Two rankings can miss the extremes. We therefore checked all maximum assignments using the same eligibility rules. We let outcomes determine the endpoints of this range only after constructing all eligible links.

| Archives | Eligible links | Pairs retained | Failures after a loss | Control failures | Extra failures after a loss |
|---|---:|---:|---:|---:|---:|
| First five | 220 | 150 | 19 to 26 | 3 | 16 to 23 |
| First five without Bake | 180 | 147 | 19 to 26 | 1 | 18 to 25 |
| Sonnet | 28 | 26 | 10 | 0 | 10 |

The [enumeration](rematch_bounds.py) divides links into groups that share no observations across groups. Within each group it tries every set of links without repeated endpoints and keeps all sets of maximum size. It combines the counts across groups and checks each group's size and extremes with a separate dynamic program. The [table](rematch_bounds.csv) counts assignments by their failure difference. These counts describe feasible pairings and carry no probability weights.

These are observed associations. Every selected control has to be used to reach the largest possible sample, so changing partners alone cannot change the total on the control side. The ledger omits controls never selected in the original study. Neither ranking tests that wider pool or establishes what caused the next failure.

Run `python3.11 -IBO followup/distinct-check/rematch.py` to verify [the assignment](rematch.py), including its invariance to row order and changes to next-call labels. Run `python3.11 -IBO followup/distinct-check/rematch_bounds.py` to check the range across all maximum assignments.

## If a reviewer budgets by edit using the original pairs

An engineer opening an edit might inspect several tests at once. Require each edit to appear in at most one pair on either side. That leaves 60 comparisons in the first five archives. Even the choice least favorable to the loss signal gave three extra failures. This check follows the selected test only. It cannot tell whether the entire edit failed.

| Histories | Unit allowed once | Largest set | Extra failures after a loss | Difference in percentage points |
|---|---|---:|---:|---:|
| First five archives | Test observation | 150 | 16 to 21 | 10.7 to 14.0 |
| First five archives | Edit | 60 | 3 to 13 | 5.0 to 21.7 |
| First five without Bake | Test observation | 147 | 18 to 23 | 12.2 to 15.6 |
| First five without Bake | Edit | 59 | 4 to 13 | 6.8 to 22.0 |
| Sonnet alone | Test observation | 26 | 10 | 38.5 |
| Sonnet alone | Edit | 10 | 2 to 3 | 20.0 to 30.0 |

Dropping any one of the 26 contributing repositories in the first five archives left at least nine extra failures by test and two by edit. On Sonnet alone, dropping Checkthechain could bring the edit difference to zero. Four repositories supplied the Sonnet pairs.

A release reviewer who wants to check a failing test again has a reason to keep the previous outcome on screen. The size of that signal depends on what gets counted. These ranges describe selection among existing matches. They are neither sampling intervals nor a forecast for the next project.

## How the bounds for original pairs work

Keep the [original pairs](../matched.csv) marked paired. A test observation identifies the task, model, starting step, test ID hash and test file hash. An edit uses only the first three. Draw an edge for each original comparison. Score it +1 if only the loss test fails next, −1 if only the control fails next and 0 if both agree. Connected groups share no endpoints.

For each group, choose the greatest number of edges with no shared endpoint. Among sets of that size take the lowest and highest sums separately. Add results across groups. A second calculation enumerates every distinct combination within each group and checks both limits. [Full results](bounds.csv) show every single-repository omission. The minimum and maximum use known outcomes. The [plan](plan.md) was written after seeing the earlier pooled counts.

This analysis changes how often a comparison can count. It keeps the original matches, exclusions and changes to code between observations. A wider pool could include controls missing from the published ledger. The [frozen pycparser reruns](../reruns/) address a separate question about the same code failing repeatedly.

From the repository root, run `python3.11 -IBO followup/distinct-check/check.py`. Add `--write` to regenerate the CSV. Python’s standard library suffices.

Musa Emin Ozdem · ScienceToStartup · 30 December 2026 Pacific time. OpenAI Codex prepared the analysis, code and text, including the additional sensitivity analyses on 1 January 2027. GPT-6.2 Sol and GPT-6.1 Terra reviewed excerpts of the study. No independent human has validated these additional analyses. [Source and reuse](../../NOTICE.md).
