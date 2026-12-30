# When would a failed test justify a hold?

The study asks whether giving reviewers individual test histories helps them identify more changes that break a requirement. This is a proposed experiment. The [recorded outcomes](README.md#did-the-same-test-fail-again) describe successive edits.

## What we fixed before rerunning

The [sample](sample.csv) identifies both steps and the reference in the [pinned archives](../inputs.json). Each tree digest covers the sorted JSON mapping from Python paths to file hashes, encoded with compact separators. The archive digest and member prefix identify the complete archived state. A tree digest alone omits other files. The next-step columns count **all** losses on the transition, including losses other than the sampled ID. The selection ignores those columns.

Of 1,136 eligible transitions, 891 kept every prior pass with normal calls and an identical roster. Controls require the same task as a loss, a passing call for the affected test in both steps and the reference, and matching test file bytes. Within a run, the two transitions cannot share a step. For each candidate pair take the first eligible ID in ascending digest order. Prefer matching count direction, then model, then the smallest differences in raw pass gains and starting totals. A hash of the identifiers breaks ties. [Selection code](persistence.py)

## Prepare the review

After [rebuilding the cache](README.md#reproduce), run these commands with Python 3.11. Keep the new directory private. The first command generates a fresh random allocation. Retain that allocation before anyone reviews a case.

```sh
umask 077
work=$(mktemp -d)
python3.11 followup/trial.py "$work/study" --prepare data
python3.11 followup/trial.py "$work/study"
```

Randomly assign four independent readers to the four packet files. Each sees 30 shuffled cases, one per repository, half controls. Every case gets two independent decisions. Both readers see before and after totals. Only the history reader sees the paired call states. Each row tracks one anonymous test, with P and F for normal passes and failures. Other outcomes lack a normal pass or fail. Do not share the sample, key, rerun schedule, later steps or other decisions with readers.

Allow five minutes per case. Record case ID, hold or proceed, reason and elapsed seconds before showing further evidence. This tests triage. Anonymous rows cannot diagnose a specific requirement. Use an independent adjudicator for every case, including cases both readers would release.

## What counts as evidence

Before running code, a qualified operator must obtain the verified archives, record the exact test command and dependency lock, verify full snapshots, and freeze the image and resource limits per task. Use isolated disposable environments with no credentials or network access. Do not run archive code on a workstation. If an environment cannot be verified, mark the affected rows missing and record why. Keep all 60 cases.

The randomized schedule in `reruns.csv` calls for five repetitions of each state in each case, 900 fresh instances in total. For each state enter the image SHA-256, unique instance ID, SHA-256 of a unique run receipt containing the raw report digest and instance record, and the focal test outcome. Use `pass` or `fail` only for a normal call with the frozen ID and file. Use `invalid` for unusable evidence, `missing` for unavailable runs and `pending` for outstanding work. Run the second command again. The [checker](trial.py) validates the schedule and metadata. Independently inspect receipts and isolation logs. Distinct identifiers alone cannot establish independence.

Require five passes before, five failures after and five reference passes to call the sampled loss repeatable. Other complete patterns remain separate. One missing or invalid run leaves a case unresolved. An adjudicator blinded to reader decisions must also cite a requirement, supply a minimal input and show how actual behavior violates it. Record other defects separately. A clean historical transition provides no assurance that the code is correct.

Report confirmed holds, unnecessary holds, unresolved holds and review time by arm on the same cases. Show disagreements case by case and repeat the comparison without Bake. Count a hold as unnecessary only after adjudication rules out a relevant defect. Report what unresolved cases could change. Without a release team's cost threshold, use the conservative pilot rule of more confirmed holds outside Bake with no more unnecessary holds and no reversal under unresolved cases. Otherwise keep the alert advisory.
