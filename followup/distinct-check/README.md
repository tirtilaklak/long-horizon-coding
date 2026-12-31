# What if a control can count only once?

A test that passed twice on a clean edit failed on the next call. In the [earlier comparison](../README.md#what-a-previous-failure-predicts), that one control counted 20 times. Another test on the same Bake edit counted 13 times. Reuse was allowed by design.

Counting all 207 comparisons gave six **fewer** next-call failures after a loss than after two passes. Restricting the comparison to 150 distinct control observations gave **16 to 21 more failures** after a loss. Every way of retaining as many pairs as possible without repeating a control gave the same direction.

## If a reviewer budgets by edit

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

## How the bounds work

Keep the [original pairs](../matched.csv) marked paired. A test observation identifies the task, model, starting step, test ID hash and test file hash. An edit uses only the first three. Draw an edge for each original comparison. Score it +1 if only the loss test fails next, −1 if only the control fails next and 0 if both agree. Connected groups share no endpoints.

For each group, choose the greatest number of edges with no shared endpoint. Among sets of that size take the lowest and highest sums separately. Add results across groups. A second calculation enumerates every distinct combination within each group and checks both limits. [Full results](bounds.csv) show every single-repository omission. The minimum and maximum use known outcomes. The [plan](plan.md) was written after seeing the earlier pooled counts.

This analysis changes how often a comparison can count. It keeps the original matches, exclusions and changes to code between observations. A new matching procedure could find other controls. The [frozen pycparser reruns](../reruns/) address a separate question about the same code failing repeatedly.

From the repository root, run `python3.11 -IBO followup/distinct-check/check.py`. Add `--write` to regenerate the CSV. Python’s standard library suffices.

Musa Emin Ozdem · ScienceToStartup · 30 December 2026 Pacific time. OpenAI Codex prepared the analysis, code and text. [Source and reuse](../../NOTICE.md).
