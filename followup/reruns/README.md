# Which edit should we rerun?

A coding agent raised the pass count from 74 to 75 on pycparser. One of the earlier 74 tests now failed. It checked whether the parser could still recognize a type name after seeing the same name inside a nested function declaration.

**Rerun the test that lost its pass.** We ran it five times on each side of that edit. It passed all five times before the change and failed all five times after it. We then tried every combination of the three blocks of code the agent had added. One block determined the result in every combination.

This is a reason to inspect the change. An automatic release hold would need broader evidence about which failures matter, what reruns cost and how often an alert is wrong.

## Two changes to the same parser

We selected both pycparser losses from the [original SWE-CI event ledger](https://github.com/tirtilaklak/long-horizon-coding/blob/9bdc59804026c8c3f81397fded53e22abf599008/results/witnesses.csv). Both came from GLM-5.1, on separate benchmark tasks. We chose this project because the snapshots included the parser library and its tests could run under Python's unittest. We knew the recorded failures before choosing it.

Each cell counts passes in five fresh processes. The reference is the benchmark's target version. We ran the original test code, byte for byte, against eight verified file trees. Each process used the same new WebAssembly environment.

| Test and edit | Original suite total passed | Before | After | Reference |
|---|---:|---:|---:|---:|
| Nested declarations, steps 04 to 05 | 74 → 75 | 5/5 | 0/5 | 5/5 |
| Same test, random clean edit 02 to 03 | 73 → 73 | 5/5 | 5/5 | 5/5 |
| Ambiguous parameters, steps 01 to 02 | 98 → 98 | 5/5 | 0/5 | 5/5 |

For the first task, three other edits retained every earlier pass, shared neither endpoint of the flagged change and passed the focal test on unchanged test bytes. A seeded draw selected one. The second task had only three edits. Both alternatives shared an endpoint with the flagged edit. We kept that case without a control.

The [case list](cases.json) gives the source and test hashes and the random ranks. The [rerun plan](experiment.md) fixes the selection and scoring rules. These 45 test calls cover **two flagged edits and one control in one project**. They cannot estimate an alert's precision across projects.

## What changed the result?

After seeing the errors we [planned a separate experiment](isolation-plan.md). We reconstructed every combination of the changed blocks or files and ran the same test five times on each. The endpoint combinations matched the full archived trees. The remaining combinations are experimental variants. All 60 calls ran in fresh processes.

**Nested declarations.** The only file that changed was `pycparser/c_parser.py`. Two insertions handled arrays. A third, in `p_parameter_declaration_2`, changed which names the parser treats as types. With the third insertion present, the parser rejected a declaration that used the outer type name. All 20 runs raised `ParseError`. With that insertion absent, all 20 passed. The other two insertions made no difference to this test.

**Ambiguous parameters.** The edit added a grammar rule in `p_direct_declarator_7` and removed a generated parser table. The test expected the parser to read a name as a type. With the new rule, the parser treated it as the name of an integer parameter. All ten runs with the rule failed that assertion. All ten without it passed, whether or not the table was present.

The [outcome table](outcomes.json) reports every combination. In the first task the three digits indicate whether the first, second and third insertions were present. In the second task the digits indicate addition of the rule and removal of the table, in that order. The [run ledger](runs.csv) gives every slot, source tree, result and receipt digest.

An engineer can now inspect the parameter handling and run the affected tests with the project's full suite. Removing the implicated code could undo other fixes. We tested only the two focal behaviors.

## Would waiting for another edit tell us the same thing?

The next edit can change the code. We separately compared archived reports from the [five original archives and two additional DeepSeek archives](archives.csv). We required an unchanged Python test file, the same task and full test ID, normal calls, a passing reference and a stable test roster across each edit. A clean edit had to retain every earlier pass normally. We sampled one match per repository in each group, with no repeated controls in a draw.

| Archive group | Eligible histories | Histories with losses | Matched repositories | Same test failed next, flagged | Same test failed next, clean |
|---|---:|---:|---:|---:|---:|
| Original five | 345/500 | 75 | 26 | 3/26 | 1/26 |
| DeepSeek V3.2 and V4 Pro | 67/200 | 16 | 8 | 2/8 | 1/8 |

We reproduced all 322 original losses. Of those, 207 had an available comparison, covering 103 of 145 affected edits. The DeepSeek archives yielded 47 losses, with comparisons for 16 across 12 of 23 affected edits. The same benchmark tasks recur across archives. The original Python-only definition leaves out two Pygments losses on non-Python example files.

The first draw gave the flagged group more subsequent failures in each sample. Changing the random seed shifted the result. Across 1,000 draws from the DeepSeek group, the flagged side had more failures in 249, fewer in 257 and the same number in 494. In the original group it had more in 900 and fewer in 19. Removing Bake from the first draw left 3 versus 0 in 25 original repositories. These draws describe sensitivity to sampling. They reuse the same observations.

A second check asked whether any qualifying test from each edit's own earlier passing set failed at the next step. In the first draw this happened 5 versus 1 times in the original group and 2 versus 2 in DeepSeek. The [archive results](archive.json), [first draw](draw.csv) and [local plan](design.md) show the exclusions and other comparisons.

Matching regular-file bytes and pytest arguments also turned up 60 directed comparisons in the original archives with distinct reports on both sides of a loss. None of the 2,070 iteration reports in the eligible histories supplied a nonempty environment field. The same observation can appear in multiple comparisons. Those records cannot establish that the original runtime stayed fixed.

## What the reruns establish

Both failures recur on the archived changes under a common new interpreter. Five repetitions measure consistency under those settings. They leave open what would happen in another environment, in a full pytest session or under a different test order. We did not reproduce the original SWE-CI image, run the proposed 900-instance study or measure human review decisions. The original project selection and this one-project experiment limit how widely the result applies.

[Reproduce the checks and executions](REPRODUCE.md) · [Runtime details](runtime.json) · [Sources and acknowledgments](REPRODUCE.md#sources)

Musa Emin Ozdem · ScienceToStartup · December 30, 2026. Analysis and execution by OpenAI Codex.
