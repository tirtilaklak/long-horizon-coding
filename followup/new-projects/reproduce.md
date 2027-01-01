# How to check a result

Use Python 3.11. Work in this folder. The first four commands need only the standard library. They run synthetic controls and rebuild the five main tables from the anonymous observations. They also check two snapshot ledgers against the project inventory and recalculate the snapshot summary.

```sh
python3.11 -B -m unittest -v
python3.11 -B verify.py
python3.11 -B analyze.py
python3.11 -B review.py
```

For an integrity check, compare the SHA-256 of `SHA256SUMS` with a separately supplied release fingerprint. Then pass that trusted hash as `--manifest` to `verify.py`. The internal consistency checks alone cannot verify who produced an archive.

## Rebuild from the source

The following commands contact public sources. The two compressed archives total 14,993,917,944 bytes. Use curl 7.84 or later with HTTPS and support for byte ranges. The scanner limits memory by reading in blocks and keeps only a private cache. Allow several GB of available memory for large reports. No model or hosted execution is required.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B select_projects.py
python -B verify.py --terms
work=$(mktemp -d)
python -B scan_v2.py TDD "$work/TDD"
python -B scan_v2.py RDD "$work/RDD"
python -B reduce.py "$work" cards.jsonl.gz
python -B crosscheck.py "$work"
python -B snapshots.py --cache "$work"
python -B sensitivity.py --cache "$work"
```

The pinned index identifies the releases selected for this study. Each complete compressed stream must match its pinned size and SHA-256. The scanner reads tar members in memory, retaining only regular Python file hashes, log counts and compact test records. It never imports, runs or unpacks a repository. Paths inside an archive never choose a destination. Keep the cache private because it contains complete pytest IDs. A failed download leaves no accepted cache. Where range requests fail, download the exact files in [inputs.json](inputs.json) separately. Pass each file path to its scan command with `--source`.

The reducer checks each decoded JSON line. To produce a new copy, use `python -B reduce.py "$work" "$work/cards.jsonl.gz" --write`. Run `python -B analyze.py --cards "$work/cards.jsonl.gz" --out "$work/rebuilt"` followed by `python -B snapshots.py --cache "$work" --results "$work/rebuilt" --write`. Compare those eight files with [results](results/). To rebuild the later sensitivity files, run `python -B sensitivity.py --cache "$work" --results "$work/rebuilt" --write`. The two reviewer exercises replay separately with `python -B review.py` and `python -B stopping_check.py`. Compression libraries may produce different bytes for the same decoded cards.

[The second checker](crosscheck.py) uses the cache directly. It builds sets of full pytest IDs and compares their intersections with the published event hashes. It shares the source reader with the main analysis. It can detect a mismatch in the reducer or scoring logic. Both calculations could share a parsing error. A new reader of the archives would offer a more independent check.

## Read a card

Each compressed line in [cards.jsonl.gz](cards.jsonl.gz) describes one task in one mode. The first 100 are TDD. The next 100 are RDD. Tasks are ordered lexicographically within each mode. Rows with `unavailable` give the reason for exclusion. Where validation succeeded, the first vector is the baseline. The final vector is the reference, immediately after the last recorded edit. Every vector uses the same test columns within one card, sorted by the SHA-256 of full UTF-8 node IDs. The file column for a test is fixed by the path before the first `::` in its ID.

| Mark | Meaning |
| --- | --- |
| P or F | Normal passing or failing call, with passing setup and teardown |
| p or f | Overall pass or failure without all three required phase checks |
| s or e | Skipped or error |
| x or X | Expected failure or unexpected pass |
| r or t | Rerun or retried |
| ? | Unknown |
| - | ID absent from this report |

`hashes` contains the node-ID digest for each candidate loss and, when available, the first stable pass. `files` gives Python file digests by stage. A null digest means there is no verified regular Python file at that path. `tree` identifies the complete mapping of paths to digests for regular Python files under `tests/`. It excludes dependencies and non-Python data. Matching hashes do not establish that the runtime was unchanged.

Report digests cover exact file bytes. To trace an event, look up its task and edit in [steps.csv](results/steps.csv). For TDD the archive prefix is `qwen3.7-max_v2`. For RDD it is `qwen3.7-max_v2-rdd`. Under that prefix, read `TASK/Iter_NN/test_report.json` at the listed edit and the preceding one. Read `TASK/target/test_report.json` for the reference. File bytes are under the corresponding `code/` directories. Read archives as data only.

## Read the tables

* [runs.csv](results/runs.csv) includes every scheduled project. `fall` means a complete history had a declining capped total. `unavailable` has priority when a history could not be validated. For both statuses, blank event fields mean unassessed. A zero in an eligible row means no qualifying loss observed. The pass count sequences start at the baseline. An absent logged pass field contributes zero. A negative gap records an unavailable evaluation.
* [steps.csv](results/steps.csv) includes each adjacent pair in an eligible history. Retained, gained and lost passes use the reported test outcome. Normal calls require the stricter phase checks. A previous normal pass either remained a normal pass, became a normal failure or had an unobserved follow-up. Among normal failures, roster exclusions take priority over file and target exclusions.
* [events.csv](results/events.csv) has one row per qualifying test and edit. The same test can recur. The initial, next and final columns require the same source digest for follow-up. A repeated failure can occur after another edit. It is not a rerun of a fixed revision.
* [omit.csv](results/omit.csv) removes one eligible project at a time within each group. [summary.json](results/summary.json) gives the exact policy expectations as fractions, including ties. The `joint` section requires eligibility in both modes. The 37 overlapping projects are a separate group throughout.

## Check repeated snapshots

The [exploratory plan](snapshot-plan.md) covers two controls. In [endpoints.csv](results/endpoints.csv), one row compares the two baselines or the two reference states. The `distinct` status requires different report bytes with identical Python paths, file hashes and ID rosters. A timestamp alone can change the report digest. Distinct bytes do not prove independent executions.

In [python_edits.csv](results/python_edits.csv), each row matches one eligible edit by mode, task and step. The digest covers a canonical JSON mapping of all regular Python files and SHA-256 hashes. [Snapshot counts](results/snapshots.json) use a fixed denominator of eligible projects in each group. The offline check validates the ledgers and recomputes the summary. The cache command above also regenerates the endpoint and edit ledgers from all regular Python file hashes.

The later exploratory check in [sensitivity.py](sensitivity.py) compares the baseline disagreements with the event IDs. Its [three ID digests](results/discordant_ids.csv) can be verified against the private cache. The second restriction keeps projects whose baselines and references both qualified for comparison without a normal pass facing a normal failure.

## Rebuild or score the masked exercise

```sh
work=$(mktemp -d)
python3.11 -B model_check.py prepare "$work/packets"
python3.11 -B model_check.py score "$work/packets/keys/TDD.json" reply.txt
```

Only the text in `questions/` goes to a reviewer. Store the exact reply in `reply.txt`. Score each mode and model separately under the [advance plan](model-plan.md). These commands make no model calls.

## Replay the stopping comparison

```sh
work=$(mktemp -d)
python3.11 -B stop_packets.py "$work/anonymous"
python3.11 -B stopping_check.py
```

The first command recreates the eight prompts from the [frozen follow-up plan](stop-plan.md) and count sequences. The second checks every prompt against its saved copy in [stopping](stopping/). It scores the sixteen replies and recomputes [the paired counts](results/stopping.json). Neither command contacts a model. The [call ledger](calls.csv) records the model identifier and usage for each of the two exercises. Times span submission to receipt retrieval in UTC, recorded to whole seconds. They include waiting before the receipt was read and cannot measure model latency. We requested Standard service with medium reasoning effort in standard mode. The sessions had no hosted tools. These records describe the requested settings and observed usage. The source files do not independently attest to the model that generated a reply.

The labels in form B go to the reversed list of cases. Pair results by project after reversing that assignment. In `blind_vs_informed`, left means the common prompt and right adds information. In `A_vs_B`, left means form A. Identical choices require valid edit numbers on both sides. The code gives invalid choices no hit, even when a different choice on the same project would have succeeded.

For a history with n edits, divide the number of qualifying edits before the final one by n − 1. Sum these probabilities for the expected number of projects found. For the probability of matching or exceeding the first-edit rule, start with all mass at zero hits. At each history, move its hit probability times the mass at each count to the next higher count. The remainder stays at the old count. Sum the final mass at or above the first-edit total. The scorer uses rational arithmetic throughout. This calculation assumes independent uniform choices and conditions on the observed histories.

## Archive format note

Two scanner prefixes distinguish these releases. One archived project, ytmusicapi, also reported a separate `retried` outcome. The first reducer flagged that label as unknown to its schema. The revised reducer preserves it separately and counts it in summary validation. A retried row supplies neither a normal pass nor a normal failure. The original study used the same eligibility rule for outcomes outside ordinary calls.
