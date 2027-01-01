# Can a rising pass count still hide a failed test on a new project?

A reviewer has time to open one pair of reports from each completed run. We will check whether a test that passed can fail on the next edit even when the total never falls. We will also count how often the first edit reveals such a loss.

This is a local plan made before inspecting the v2 outcomes. It has no external registration or independent timestamp. The [original analysis](https://github.com/tirtilaklak/long-horizon-coding/tree/95f7e53f3db40f3c0bde827f2328a53f9f4e4636) and its [one-inspection follow-up](https://github.com/tirtilaklak/long-horizon-coding/tree/95f7e53f3db40f3c0bde827f2328a53f9f4e4636/followup/decision) are known. Before downloading trajectories, we checked the v2 metadata, directory listing and archive headers. The new projects are held out from the original SWE-CI analysis. Model training exposure is unknown.

## Selection

Use every task in the pinned SWE-CI default_v2 split whose repository is absent from all 500 rows of the original study. Match the owner and repository, ignoring case and removing the last two commit suffixes from the v2 task ID. This leaves 63 tasks on 63 new projects. Keep the 37 overlapping projects in a separate table. Verify both full 100-task inventories. The primary archive is Qwen3.7-Max in OpenCode TDD, the only v2 TDD archive at this revision. Check the same model in OpenCode RDD separately. Use the full files in inputs.json and require their published sizes and SHA-256 hashes. No replacement, selection by outcome or pooling. The v1 runs used iFlow. We cannot attribute differences to the project mix alone.

## Primary rule

For each task, use the baseline and up to 20 subsequent logged attempts. Cap every later pass total at the baseline pass count plus the baseline gap, as in the pinned public scorer. Ignore padding since repeating the final value cannot change monotonicity. Require at least one attempt and no fall in the capped sequence. A missing report, negative gap or invalid record makes the history unavailable for this rule. Count those first and report reasons. A history with all observations but a fall in the capped count is separately excluded.

Validate summaries against unique, nonblank full pytest IDs and the reported outcomes. Require exit code 0 or 1 and match each logged summary and gap to its indexed report. Recompute the gap as the number of target passes absent from the passing set. Do not bridge a missing state. Keep invalid histories visible with a blank result.

One project counts once per mode. A loss requires the same complete pytest ID to pass, then fail on the adjacent observed step, with a passing call in the target. Require passed setup and teardown and agreement between call and outcome in all three states. Adjacent ID rosters must be equal. Require identical SHA-256 digests of the corresponding Python file in both states and target. Missing or skipped calls and setup errors cannot count as losses. A transition with a changed roster cannot contribute a strict witness. Retain such transitions in coverage counts. A zero means no qualifying loss observed.

Report affected histories divided by eligible histories. One qualifying project in the primary group reproduces the counterexample. Zero is a negative finding on this sample. An empty denominator is inconclusive. A positive finding does not validate the original rate or show a causal regression.

## Checks and decisions

* Present 95% Wilson intervals by group for scale under an independent-project model, with no interval for a zero denominator. The released archives are fixed. Their selection and missing observations limit generalization. Report leave-one-project-out ranges. Bound the possible fraction if all unavailable histories were also eligible and either none or all had a loss.
* Repeat on histories with strictly rising raw totals and on those where the entire roster and Python files under tests/ match the target throughout. Report their intersection. Also report histories for which every adjacent roster matches. Show censored cases separately when following a lost ID one step later and at the end, checking its file and call phases again.
* Repeat the original one-inspection rules on completed eligible histories. Compare first, last, smallest gain and largest gain in capped totals. Break ties at the first edit. Compute exact expected hits for a uniform draw across all edits and across minimum-gain ties. Also check inspecting all flat steps and every step. Report inspection counts, hits among affected histories and histories with nothing to find. Repeat among histories with at least two edits. The all-step rule defines the target, so its coverage is an identity.
* Report the two modes separately and tabulate the same projects eligible in both. Count losses in both, one or neither. Do not interpret this conditional comparison as an effect of the mode.
* Show the lexicographically first qualifying witness by task, edit and ID hash and the first eligible no-loss project, if present. Prefer a previous pass with the same file throughout for the no-loss illustration. Use digests and derived counts only. Keep raw archives, transcripts and source code out of the release. Do not execute anything from a trajectory.
* Test a known swap and negative examples, including missing phases, changed rosters, altered bytes and invalid reports. Cross-check the logic against the original event definition. Document any adaptation to the archive format, retain failures and label later analyses exploratory.
