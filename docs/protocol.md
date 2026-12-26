# Decision rule for a descriptive reanalysis

Musa Emin Ozdem · 26 December 2026

Exploratory design. This working note was drafted after inspection of the scoring code and sample report format. It is not a prospective registration. We selected the five smallest compressed SWE-CI v1 iFlow TDD archives by size at revision 8069ce71b2b39bcdc89b57449602bee6b0461277 to limit download cost. Selection by size can select on run length or performance. Opus 4.6 was the development archive. The other archives repeat many of the same tasks. Treat these as overlapping cases, never a population sample or a leaderboard.

1. Reconstruct the public Zero_reg. indicator at 20 attempts on the released logs, including the initial count, cap and empty summaries. Independently examine the maximum resolved flag. Do not equate our output with any historical figure.
2. Within runs with no count drop, count those with an observed pass to a failed call on the same full pytest node ID at consecutive successful evaluations. Prefer tests passing in target, a stable test roster, unchanged source file for the affected test, ordinary setup and teardown, and exact agreement of counts with the log. Record which checks can actually be made. Reject duplicate IDs. Report broader sensitivities and missingness. Do not count a skip, absent test, setup failure, collection failure or unobserved attempt as a failed call. Investigate corrections to the above if required by the actual file layout. Do not interpolate through missing reports.
3. Aggregate by run with an accompanying task and repository breakdown. Show an inspectable witness and recovery if present, and leave out each repository. Use disagreement as a trigger for review only. No causal claim, count of distinct bugs, or claim of historical ranking changes follows.
4. Stop at a logical counterexample if no paired evidence survives. Publish the result as a bounded technical note if the evidence supports it. Preserve negative and unresolved cases.

A separate SWE-Chain analysis uses partially identified counts. Do not pool its denominators with SWE-CI.
