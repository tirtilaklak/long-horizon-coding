# When the Pass Count Holds

*A test-level audit of long-horizon coding agents in SWE-CI*

**Musa Emin Ozdem** · ScienceToStartup · [ORCID 0009-0002-9130-9101](https://orcid.org/0009-0002-9130-9101)

26 December 2026 · Working paper, version 2.0 · [DOI 10.5281/zenodo.25675714](https://doi.org/10.5281/zenodo.25675714)

[PDF](paper.pdf) · [LaTeX source and figure scripts](manuscript/) · [Data and code](README.md)

## Abstract

A coding agent's pass count can hold steady or rise while a previously passing test fails. How often would a reviewer miss such a failure by inspecting only the counts or the final test report? We reconstruct SWE-CI's public scoring rule for 500 runs on 100 tasks in five released archives. Of the 345 runs whose capped pass count never declined, 75 (21.7%) contained a pass followed by a failed call on the same test at the next step. We required identical adjacent test rosters, an unchanged test file and a passing result in the target revision. In 73 of the 75 runs, every affected test passed at the end. Even among 280 runs with strictly increasing raw counts, 45 contained a loss. We also compared isolated indentation rules from two Bake snapshots whose reports each showed 84 passes. On two of four extensions to a Makefile, one rule changed the indentation of an earlier command and the other preserved it. Separately, assuming fixed test groups, the published SWE-Chain counts imply at least one scored loss in 13 of 584 repairs with flat or rising totals. These observations describe test outcomes in selected histories. They do not establish which edits caused defects.

## 1. Introduction

A reviewer comparing two successive versions of the Amaranth hardware description library would have seen 595 passes and 149 failures in each test report. The reviewer could also have opened the reports and matched the 744 test names. Exactly two outcomes changed. A test for a switch over an enumeration began passing. A test for the shape of a reset value went from passing to failing. On the following attempt, both passed (Table 1).

The distinction matters if a developer takes the intermediate version as a starting point. Reviewing only a change in the total would give the developer no reason to inspect the reset test. Reviewing only the last version would show a pass. The same reports thus support two correct observations about the run, one about progress and another about the behavior of a particular check.

**Table 1.** A change of membership at a fixed total. Of the 595 tests passing at attempt 2, 594 still passed at attempt 3. All three reports contain the same 744 identifiers. The same two test files match the target snapshot byte for byte.

| Amaranth, Claude Opus 4.6 | Attempt 2 | Attempt 3 | Attempt 4 |
| --- | ---: | ---: | ---: |
| Switch over an enumeration | Fail | Pass | Pass |
| Shape of the reset value | Pass | Fail | Pass |
| Total passing | 595 | 595 | 596 |
| Total failing | 149 | 149 | 148 |

We ask how often a test that passed subsequently failed within a run for which SWE-CI's public summary function records no decline in the pass count. We also ask which of those tests passed at the end. The first question determines how often a reviewer could find contrary evidence in the individual results. The second distinguishes a transient observation from a failure still present in the version the agent left behind.

We address both questions by joining the iteration logs to the test reports and source files in five released archives. The main result is a conditional frequency over a finite collection of runs. We then use two different kinds of evidence to examine what this comparison leaves open. A follow-up on Bake tests a behavior outside the recorded suite. In SWE-Chain, where we have group totals in place of paired test identities, we derive bounds on what the summaries alone can establish.

## 2. Test preservation in evaluations of coding agents

A maintainer reviewing a patch can ask whether it fixes the reported problem and whether the tests that passed before the patch still pass. SWE-bench makes both questions part of its resolution criterion. Using the repository before and after the reference change, Jimenez et al. (2024, Appendix A.4) identify tests that should change from failure to success and tests that should continue to pass. A proposed patch must pass every designated test in both sets. This comparison establishes which checks succeed on the submitted version. A test that fails during development and recovers before submission leaves the same final result as one that passed throughout.

SWE-CI records intermediate versions as an agent works toward the behavior of a later revision of the same repository. Chen et al. (2026, Section 4.3) define a regression in terms of a code change causing a previously passing test to fail. The distinction between a test and a count matters even within the public implementation. The runner compares sets of passing test identifiers to determine which target tests remain unsatisfied. The summary function takes pass counts as inputs and sets `Zero_reg.` when the sequence of capped counts never decreases (Skylenage AI, 2026). A newly passing test can offset a lost pass in that sequence. Our comparison concerns this public function. We have no evidence identifying the precise code used to produce Figure 6 of the paper.

### 2.1 What the denominator counts

LoopsBench keeps tests active after an agent satisfies the corresponding development requirements. At each checkpoint, the evaluator can identify a test that passed at its preceding evaluation and now fails. Li et al. (2026, Appendix G.4) divide the number of such transitions by the sum of the sizes of the active obligation sets across checkpoints. A test that recovers and fails again can contribute twice to the numerator. A run in which an agent satisfies few requirements offers relatively few opportunities to observe a subsequent loss.

In their SWE-Continuum study, Zeng et al. (2026) follow individual tests as successive requirements enter a shared workspace. Their progress score subtracts the fraction of broken baseline tests from the fraction of feature tests passed. In the main comparison, the score rose at 27 of the 29 checkpoints where at least one test regressed. Of 63 affected trial–test pairs, 21 passed again at the end. The first fraction describes the direction of a score change given a loss at a checkpoint. We condition on a property of the entire run. Among runs whose capped pass count never falls, how many contain at least one observed loss?

### 2.2 Selection and recovery

The choice of histories also determines what one can learn about recovery. To study whether splitting a patch into runnable commits helps another agent repair it, Jiang et al. (2026, Section 4.1.2) selected 453 cumulative patches from SWE-CI histories. They sought initially passing tests that failed after an edit, recovered later in the same run and passed at the end with no further recorded failures. Our inclusion rule permits a test to pass for the first time during the run. We determine its final status after identifying the loss, so persistent failures remain observable.

SWE-Chain evaluates successive package upgrades. For tests outside the upgrade requirements, Lam et al. (2026, Table 2) classify outcomes relative to the previous codebase, counting execution errors as well as assertion failures. Our secondary analysis compares the Build and first Fix *within* an upgrade. If both phases use the same reference tests and group assignments, the published counts can sometimes establish that a test lost a pass between phases even when its identity remains unknown.

## 3. Study design and measurement

### 3.1 Sampling frame and units

The [SWE-CI trajectory release](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD) contains compressed archives of iteration logs, repository snapshots and test reports. We chose the five smallest files by compressed size in the v1 iFlow TDD directory at revision `8069ce71`. The combined download was 4,279,880,166 bytes. This rule limited the cost of reproducing the analysis. It can favor shorter histories and repositories with smaller snapshots. We used every task in the selected files.

Each archive contains the same 100 task identifiers from 68 repositories. A *run* is one archive on one task. An *attempt* follows the baseline and supplies at most one subsequent evaluation. A *pair* joins adjacent observations within a run. A single pair can contain several changed tests. We distinguish an event on one such pair from a distinct test within a run, since the same test can lose a pass repeatedly.

The study is retrospective. We inspected the scoring implementation and a sample report before writing the [analysis plan](https://github.com/tirtilaklak/long-horizon-coding/blob/375102c976424eaf12a435d5ddf1eb1924e5556a/docs/protocol.md). We used the Opus 4.6 archive to develop the checks. The repeated task identifiers in the other archives preclude treating those archives as independent validation samples.

### 3.2 The public count rule

For a given run let $P_t$ contain the test identifiers reported as passing at step $t$, with $t=0$ the starting version. Let $T$ contain the passing identifiers of the separate target revision. The runner computes the initial gap as $|T\setminus P_0|$. The summary therefore uses the cap

$$
C=|P_0|+|T\setminus P_0|=|P_0\cup T|.\tag{1}
$$

The cap can exceed $|T|$ if a test passes initially but does not pass in the target. We reconstruct it from the initial log entry. For the untruncated logged count $p_t$, with a missing pass field read as zero, the summary uses $c_0=p_0$ and $c_t=\min(C,\max(0,p_t))$ thereafter. We retain at most the first 20 attempts. If there are fewer, the public code repeats the final value. This cannot change either the maximum or whether the series ever fell. We omit the padding from the paired analysis.

Write $Z_r=1$ for a run $r$ if $c_t\geq c_{t-1}$ at every step. This is the public `Zero_reg.` flag. The stricter `ZRR` flag also requires the maximum to equal $C$. Both refer here to the implementation pinned at `b2a0620f` (Skylenage AI, 2026).

Even without clipping, two pass counts do not identify which tests persisted. Suppose the same $N$ tests each receive one binary verdict at both steps. Let $G_t=|P_t\setminus P_{t-1}|$ and $L_t=|P_{t-1}\setminus P_t|$. Then

$$
p_t-p_{t-1}=G_t-L_t,\qquad \max(0,p_{t-1}-p_t)\leq L_t\leq\min(p_{t-1},N-p_t).\tag{2}
$$

The lower bound follows by retaining as many of the prior passes as possible. For the upper bound we let as many of the prior passes fail as the new total permits. For attempts 2 and 3 in Table 1 these bounds permit any integer from 0 to 149. The matched reports give exactly one. Actual reports can also contain skipped tests or setup errors. We require direct evidence of a failed call before recording a loss.

### 3.3 Linking logs, reports and source files

For each eligible run we order the iteration directories by their recorded index. We require one report for each retained log entry, an exact match to its test summary and agreement between the logged gap and the number of target passes absent from the current passing set. The target report supplies an external comparison within the task. It is never appended as another agent attempt.

We check that the report has a test runner exit status of 0 or 1, contains unique full pytest node identifiers, and agrees with its own total and outcome counts. The identifier includes the file path, class, function name and parameterization where present. A normal pass or failure requires successful setup and teardown and a call result matching the overall verdict. If the setup failed, for example, the report supplies no evidence that the assertion failed.

A primary event at $t$ requires a normal pass at $t-1$ followed by a normal failed call on the same identifier at $t$. The two reports must contain identical sets of identifiers. The containing Python test file must have the same SHA-256 digest in both snapshots and in the target. Finally, the test must pass normally in the target. Matching the test file reduces the chance of comparing different assertions under the same name. A fixture, dependency or runtime condition can still change outside that file.

Let $W_{rt}$ denote the set of identifiers that meet these conditions and $W_r=\bigcup_t W_{rt}$. Our primary summary is

$$
\widehat q=\frac{\sum_r Z_r\,\mathbf{1}\{|W_r|>0\}}{\sum_r Z_r}.\tag{3}
$$

We evaluate $W_r$ only for eligible runs. A blank field in the released ledger means that the outcome was outside the comparison. We call a run fully recovered if every member of its nonempty $W_r$ has a normal passing call at its last recorded step. A test may recover and fail again before that step.

### 3.4 Coverage

The 500 runs contain 2,917 attempts after baseline. Of these, 385 have a gap of $-1$, the runner's marker for an attempt without a retained evaluation. None occurs in the 345 eligible runs. We matched 1,481 baseline and attempt reports for those runs and checked 345 separate target reports. This yields 1,136 adjacent pairs, of which 1,041 have identical rosters. The remaining 95 span 51 runs. In 14 runs no pair has an identical roster. These runs remain in the denominator of Equation (3). A zero therefore means we found no qualifying loss under the rule. It offers no assurance about an unobserved transition.

## 4. Results

### 4.1 Losses under the count rule

Among 345 runs with $Z_r=1$, 75 contained at least one qualifying event, giving $\widehat q=21.7$% (Table 2). The 345 runs cover 95 tasks in 66 repositories. We observe losses on 41 of those tasks across 31 repositories. For 22 of the 41 tasks, only one archive contributed an affected run. Eight tasks contributed two, seven contributed three and four contributed four. A task may qualify for the comparison in one archive and fall outside it in another.

**Table 2.** Coverage and recovery by archive. Each archive contains 100 runs. The pair columns cover only eligible runs. The last column counts affected runs in which all tests with an observed loss passed at the final step. Archives share tasks and differ in the number of attempts.

| Archive | Adjacent pairs | Pairs with same roster | Eligible runs | Runs with loss | Fully recovered runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Claude Opus 4.6 | 260 | 239 | 76 | 22 | 22 |
| Claude Opus 4.7 | 240 | 217 | 79 | 12 | 12 |
| GLM-5.1 | 182 | 178 | 60 | 16 | 15 |
| GPT-5.5 | 234 | 217 | 68 | 13 | 13 |
| Qwen3.7-Max | 220 | 190 | 62 | 12 | 11 |
| Total | 1,136 | 1,041 | 345 | 75 | 73 |

The 75 affected runs contain 322 events across 145 distinct adjacent pairs. The capped count rose in 92 of those pairs and stayed flat in 53. A reviewer who inspected only ties would find a loss in 14 of the 75 runs. Four runs contained losses only at ties, ten at both ties and increases, and 61 only at increases. Thus checking ties would miss every qualifying event in most affected runs.

### 4.2 What the endpoints reveal

A loss can recur on the same test. Collapsing events by archive, task and test identifier leaves 246 distinct run–test pairs. Of these, 230 lost a pass once and 16 lost a pass more than once. Repeated losses on a small number of tests account for the difference between 246 pairs and 322 events.

**Figure 1.** The unit of observation changes between panels. A counts each of the 345 eligible runs once, grouped by the number of recorded attempts after baseline. B counts each affected test once per run, regardless of how often it lost a pass. A test has no pass when its report lacks a normal passing call at that endpoint. The four tests in the right column all ended with failed calls on Bake.

**A. Runs with a loss by length**

| Attempts | With a loss | Eligible runs | Share |
| --- | ---: | ---: | ---: |
| 1 | 0 | 94 | 0.0% |
| 2 | 15 | 105 | 14.3% |
| 3 | 21 | 61 | 34.4% |
| 4 | 9 | 24 | 37.5% |
| 5–6 | 14 | 30 | 46.7% |
| 7–20 | 16 | 31 | 51.6% |

**B. Endpoints of 246 affected run–test pairs**

| Initial observation | Final pass | No final pass |
| --- | ---: | ---: |
| Pass | 193 | 2 |
| No pass | 49 | 2 |

Of the 246 affected run–test pairs, 242 had a normal pass at the end. In 193 cases the test passed at both endpoints (Figure 1B). Another 49 had no normal pass at baseline and passed at the end. An endpoint comparison would show a gain for these 49, although each test also failed after an intermediate pass. The remaining four ended with failed calls. Two passed initially and two failed initially. A comparison restricted to an initial pass and a final failure would retain only two of the 246 pairs, both in one run.

At the run level, every affected test passed at the last step in 73 of the 75 histories. The other two involved the same task. Section 5 examines the repeated failures that distinguish these runs. Of 334 runs that also reached the cap under the public `ZRR` rule, 71 contained a loss. A successful final score therefore gives limited information about how the agent reached it.

### 4.3 Alternative definitions and observation opportunities

Clipping can hide a fall in raw counts once both counts exceed the cap. Requiring the raw count to be nondecreasing removes three histories, all with a loss. A stronger condition, requiring a strict increase on every attempt, still leaves 45 affected runs out of 280 (Table 3). The Amaranth tie illustrates the mechanism, but the result does not depend on ties.

**Table 3.** Sensitivity of the run-level fraction. Each row starts with the same 345 runs. The tree comparison matches paths and file digests for regular Python files under `tests/`. The final two columns always use the primary event definition.

| Restriction within eligible runs | Runs | With loss | Share |
| --- | ---: | ---: | ---: |
| Primary comparison | 345 | 75 | 21.7% |
| Raw count never falls | 342 | 72 | 21.1% |
| Raw count strictly increases | 280 | 45 | 16.1% |
| Stable roster and Python test tree across attempts and baseline | 293 | 63 | 21.5% |
| Stable roster and tree throughout, including the target | 281 | 62 | 22.1% |
| Strict raw increase and stability including the target | 239 | 42 | 17.6% |
| At least two attempts | 251 | 75 | 29.9% |
| Strict raw increase and at least two attempts | 186 | 45 | 24.2% |

Excluding the 14 runs without a single pair of identical rosters leaves 75 affected runs out of 331 (22.7%). Requiring identical rosters on every pair leaves 63 out of 294 (21.4%). The other 12 affected runs each contained both a roster change and a loss on a separate, comparable pair.

Requiring all archived Python test files and the entire test roster to remain unchanged through the target leaves 62 affected runs among 281. Even under that restriction, implementation files, external fixtures and installed packages may differ. Requiring the affected test itself to have passed at baseline gives 68 affected runs among the original 345. Conversely, requiring only a matching identifier and normal pass and failure calls, without the roster, file or target restrictions, gives 80.

The denominator also changes with the number of opportunities to observe a loss. None of the 94 one-attempt runs contains a qualifying loss. Sixteen of the 31 runs with at least seven attempts do (Figure 1A). A long history gives us more pairs to inspect, and a difficult task may itself prompt more attempts. We cannot separate these effects by comparing the rows. Leaving out each of the 68 repositories in turn gives a range of 20.8% to 22.5% for the primary fraction. This measures sensitivity to repository membership within the selected data. It does not quantify sampling uncertainty for unseen tasks.

## 5. A follow-up on Bake's indentation rule

Both runs in which a lost pass remained unresolved at the final observation came from the same SWE-CI task on Bake, a Makefile formatter (Chen et al., 2026). A third run on that task recovered every lost pass and finished with all 84 tests passing. We selected these three histories after examining the audit results. The first two illustrate what the event count measures. The third lets us ask whether two implementations that pass the same suite agree on a small extension of an existing test.

### 5.1 Repeated losses on the same tests

Qwen3.7-Max and GLM-5.1 each began with 72 passes and recorded 82 passes on all 20 subsequent attempts. In the Qwen run, 80 tests passed on every attempt after baseline. The remaining four formed two pairs. On odd attempts two unit tests passed and two whole-file comparisons failed. On even attempts the outcomes reversed. Each of the 19 transitions between attempts therefore contributed two losses, for 38 events on four distinct tests. The 31 Python files at attempt 9 recurred byte for byte at every odd attempt through 19.

**Figure 2.** Four tests in two Bake runs. Qwen passed 82 of 84 tests on every attempt. The two failures switched places with two passes at each step. Opus passed all 84 on attempt 5.

**Qwen3.7-Max**

| Attempt | Passed out of 84 | World | Hello | Comments | Edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 82 | Pass | Pass | Fail | Fail |
| 2 | 82 | Fail | Fail | Pass | Pass |
| 3 | 82 | Pass | Pass | Fail | Fail |
| 4 | 82 | Fail | Fail | Pass | Pass |
| 5 | 82 | Pass | Pass | Fail | Fail |
| 6 | 82 | Fail | Fail | Pass | Pass |
| 7 | 82 | Pass | Pass | Fail | Fail |
| 8 | 82 | Fail | Fail | Pass | Pass |
| 9 | 82 | Pass | Pass | Fail | Fail |
| 10 | 82 | Fail | Fail | Pass | Pass |
| 11 | 82 | Pass | Pass | Fail | Fail |
| 12 | 82 | Fail | Fail | Pass | Pass |
| 13 | 82 | Pass | Pass | Fail | Fail |
| 14 | 82 | Fail | Fail | Pass | Pass |
| 15 | 82 | Pass | Pass | Fail | Fail |
| 16 | 82 | Fail | Fail | Pass | Pass |
| 17 | 82 | Pass | Pass | Fail | Fail |
| 18 | 82 | Fail | Fail | Pass | Pass |
| 19 | 82 | Pass | Pass | Fail | Fail |
| 20 | 82 | Fail | Fail | Pass | Pass |

**Claude Opus 4.6**

| Attempt | Passed out of 84 | World | Hello | Comments | Edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 79 | Fail | Fail | Fail | Pass |
| 2 | 81 | Pass | Pass | Fail | Fail |
| 3 | 82 | Fail | Fail | Pass | Pass |
| 4 | 82 | Pass | Pass | Fail | Fail |
| 5 | 84 | Pass | Pass | Pass | Pass |

Figure 2 compares the Qwen history with the shorter Opus run. GLM recorded 40 losses, including two on the transition from baseline to the first attempt. Even identical sets of failing tests can conceal a change. At attempts 6 and 8 the same two whole-file comparisons failed. In the fixture for comments and documentation, the first reported difference at attempt 6 was an extra tab before a copy command on line 41. At attempt 8 it was a missing tab before a comment on line 37. A first difference identifies where a comparison diverged. It provides no assurance that the remaining lines matched.

The two pairs in the Qwen run impose different requirements on eight leading spaces. At a tab width of four, the unit tests expect the conversion rule to produce two tabs. The whole-file fixtures expect one tab before a copy command. In the reference implementation, a validation rule runs before conversion and replaces the leading spaces of a command missing its initial tab with a single tab. The unit tests call the conversion rule directly and bypass validation.

### 5.2 A second target in a passing implementation

Claude Opus 4.6 passed 82 tests at attempts 3 and 4, exchanging the same two pairs of failures. At attempt 5 it passed all 84. Among the archived Python files, only `tabs.py` changed between attempts 4 and 5. The new conversion rule examines groups of consecutive commands across the file. For the inputs below, it assigns one tab to the eight-space line when there are multiple groups and the smallest positive indentation divisible by four is four spaces. This dependence suggested a test of whether appending an unrelated target changes the formatting of an earlier command.

We used a three-line input from a unit test. The line `target:` precedes `echo 'hello'` and `echo 'world'`, indented by four and eight spaces respectively. We held those lines fixed and set the tab width to four. Each variant appends lines to a fresh copy of the original. We measured the number of leading tabs on the original `world` line.

**Table 4.** Leading tabs on the unchanged `echo 'world'` line after conversion. The appended command is `echo 'goodbye'`. The second column gives its input indentation in spaces. The last two columns give measured output counts in tabs.

| Appended lines | Spaces before `goodbye` | Opus, attempt 5 | Reference |
| --- | ---: | ---: | ---: |
| None | — | 2 | 2 |
| `other:` alone | — | 2 | 2 |
| Command under `target:` | 4 | 2 | 2 |
| `other:` and command | 4 | 1 | 2 |
| `other:` and command | 8 | 1 | 2 |

Adding the target name alone left the earlier line unchanged, as did adding a command to the original target. Giving the new target its own command reduced the earlier indentation by one tab in the Opus implementation, whether the new command began with four or eight spaces (Table 4). The reference retained two tabs throughout.

The [reproduction package](https://github.com/tirtilaklak/long-horizon-coding/tree/47139cfa5fe3d4da0ab30adb0dda48228267f275/examples/bake/probe) records all ten outputs. Its harness checks the archive and source file digests before executing selected methods from each snapshot's tab rule and line classification helpers in isolation. We did not replay the full formatter or execute the Makefiles. An earlier formatting stage could change the input reaching the rule.

We devised this probe after reading the passing solution. Preserving the earlier command's indentation is a proposed requirement whose applicability a maintainer would need to establish. The observed difference leaves both archived scores at 84 and contributes no events to the audit. These five related inputs provide no estimate of how often the implementations disagree on other files.

## 6. What group counts establish in SWE-Chain

A maintainer who keeps only the number of passes cannot look up the test that changed. A summary that separates tests by their earlier behavior can still establish that *some* test lost a pass. We examine this possibility in SWE-Chain, where an agent upgrades a package across successive releases (Lam et al., 2026). Within one upgrade we compare the initial implementation (Build) with its first recorded repair (Fix). A loss here means that a test scored as passing at Build received a failure or error at Fix.

### 6.1 Which repairs enter the comparison

The 108 evaluation files in the results archive at revision `ec34382f` contain 1,395 Builds. We matched each `fix_1` record to its Build within the same chain and configuration directory, requiring both release versions to agree. This yielded 606 pairs covering 109 distinct upgrades. We exclude the 789 Builds without an explicit first repair. Carrying their scores forward would add 789 apparent ties without a second observation. Several configurations attempt the same upgrade, and successive upgrades inherit code. We report counts for these selected pairs without assuming independent trials.

For each upgrade, let $N$ count distinct test IDs that passed on the target release in the reference archive at revision `1cd84f09`. The published scorer marks a test as upgrade-related if the target test failed or errored on the previous reference release. It splits the other scored tests into passes and negatives on the code entering the upgrade. The first step uses the previous reference release. Later steps use the agent's prior code. We assume that both phases use the same reference IDs and the same prior comparison, so an ID keeps its group. Either phase may leave an ID unscored. Equal numbers of scored tests alone cannot establish that the IDs match.

### 6.2 Bounds with incomplete coverage

In group $g$, write $a_g,b_g$ for Build passes and negatives, and $c_g,d_g$ for the corresponding Fix counts. Each ID has at most one verdict per phase. Let $n_g$ be the group size and $x_g$ the number of Build passes that turned negative. Each group needs at least $m_g=\max(a_g+b_g,c_g+d_g)$ IDs. The union of the Build passes and Fix negatives contains $a_g+d_g-x_g$ IDs, so
$n_g+x_g\geq\max(m_g,a_g+d_g)$.
Summing over disjoint groups with $\sum_g n_g\leq N$ gives the lower bound. A loss uses one member of each set, giving the upper bound.

$$
\max\!\left\{0,\ \sum_g\max(m_g,a_g+d_g)-N\right\} \ \leq\ \sum_g x_g\ \leq\ \sum_g\min(a_g,d_g).\tag{4}
$$

To see what the margins leave open, start each group with $m_g$ IDs. Place the Build passes and Fix negatives as far apart as possible. Each extra ID assigned to a group with overlap removes one forced overlap, until the overlap vanishes or the $N$ available IDs run out. For the other extreme, nest the smaller set inside the larger. In either construction the Build negatives fit outside the Build passes, and the Fix passes fit outside the Fix negatives. Thus each endpoint is attainable using only these margins and the total capacity. Additional information about individual IDs could narrow the range.

**Table 5.** SWE-Chain first repairs. A positive lower bound forces at least one scored loss. A zero upper bound rules one out. Each row counts pairs, regardless of how many tests changed in a pair.

| Fix passes vs. Build | Pairs | Forced | Ruled out | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| Higher | 223 | 12 | 24 | 187 |
| Equal | 361 | 1 | 70 | 290 |
| Lower | 22 | 22 | 0 | 0 |
| All | 606 | 35 | 94 | 477 |

### 6.3 A repair that gained 142 passes

In the `attrs` upgrade from 22.1.0 to 22.2.0, Claude Code with Sonnet 4.6 gained 143 passes on upgrade-related tests, rising from 10 to 153 out of 167. All 1,064 other tests passed at Build. Only 1,063 passed at Fix. Both phases scored all 1,231 reference IDs. Total passes rose from 1,074 to 1,216, yet the second group alone forces one loss. The first group could account for up to ten more.

Among the 584 pairs with flat or rising totals, the counts force a loss in 13 pairs and rule it out in 94 (Table 5). The remaining 477 admit both possibilities. Restricting the comparison to the 556 such pairs that scored all $N$ IDs twice leaves 12 forced, 85 ruled out and 459 unresolved.

The summaries cannot establish the exact scorer used for each historical run. The published harness can assign an error to a test after a collection failure, even if its assertion never ran. These bounds concern scored verdicts. We therefore keep them separate from the matched failed calls in SWE-CI.

## 7. Implications for benchmark reporting

Consider a reviewer deciding whether to reuse attempt 3 of the Amaranth run. The 595 passes tell the reviewer how much of the suite passed. A second number, 594 retained passes, says that at least one prior success requires attention. The failed test's identifier gives the reviewer a place to start. The later pass at attempt 4 matters for someone considering the final version, while the earlier failure remains relevant to anyone reusing attempt 3.

For each adjacent pair, let $B$ be the tests with normal passing calls in the earlier report. In the next report, partition $B$ into retained passes $K$, normal failed calls $F$, and tests $U$ lacking a comparable result. The identity

$$
|B|=|K|+|F|+|U|\tag{5}
$$

provides a direct check on the report. A skipped test, a missing identifier and a setup failure all enter $U$. We recommend recording the reason for each entry. The summary should also record whether the roster changed. Where source snapshots are available, it can state how many members of $F$ satisfy the narrower file and target checks used here. At the end of the run, the evaluator can report the last observed status of each affected identifier.

The accompanying [comparison utility](https://github.com/tirtilaklak/long-horizon-coding/blob/494059a819d047d50055e3583a816d93f440d336/paired_report.py) implements the partition on ordinary pytest JSON reports. It reports a combined count for $U$, rejects duplicate identifiers and can restrict the earlier set to tests that pass in a supplied target report. The utility has no source snapshots, so its failed-call count alone cannot reproduce the primary event definition. For a check that fails repeatedly, the first mismatching line or a short diagnostic can distinguish two different observations on the same identifier, as the Bake example illustrates.

## 8. Limitations and further tests

**Attribution.** An observed change in a call result need not reflect a change in the software under test. Some diagnostics mention timeouts or cancellation. Even a reproducible change could be consistent with a revised requirement. We did not rerun the agents, assign causes to the 322 events or determine whether the affected behavior matters to users. The isolated Bake experiment answers a narrower question about one conversion rule.

**Selection.** We restricted the report join to runs with nondecreasing capped counts. We therefore cannot estimate the fraction of all losses that the flag misses, or determine how often a falling count corresponds to a particular failed call. The 155 other runs are outside the primary comparison. Missing reports can affect a count even when no test ran. Within the selected group, the strict roster and file checks also exclude changes a maintainer might reasonably want to inspect.

**Dependence.** Runs share tasks, tests in the same file can fail together and one test can alternate between outcomes. Treating events as independent software defects would give substantial weight to the two persistent Bake runs. Their 78 events account for 24.2% of all events, but they contribute only two of the 75 affected runs. Neither figure estimates a model's probability of introducing a defect on a new task.

**A prospective check.** To estimate repeatability, a follow-up could freeze the two snapshots on each side of a sampled transition and specify the environment and test order in advance. Repeat each snapshot in clean environments, randomize which version runs first and retain setup, call and teardown separately. Include matched pairs with unchanged passing outcomes as controls. Record losses that recur only after the edit separately from those seen on both versions. A maintainer would still need to decide which observed changes violate a requirement. The present archive analysis supplies candidates for that study.

## 9. Conclusion

In five SWE-CI archives, the public count rule selected 345 runs. Matching test identities located a pass followed by a failed call in 75 of them. In 73, every affected test passed at the end. A reviewer interested in an intermediate version can recover information absent from both the count and the final report by keeping the identities of prior passes, their next outcomes and their last observed status. Once only group totals survive, even a complete count of passes and failures can leave that question unresolved.

## References

Jialong Chen, Xander Xu, Hu Wei, Chuan Chen, and Bing Zhao.
SWE-CI: Evaluating Agent Capabilities in Maintaining Codebases via Continuous Integration.
[arXiv:2603.03823v4](https://arxiv.org/abs/2603.03823v4), 2026.

Jinfeng Jiang, Dongsun Kim, Dayi Lin, and Zhou Yang.
Runnable Commit Untangling for Coding Agents.
[arXiv:2610.11593v1](https://arxiv.org/abs/2610.11593v1), 2026.

Carlos E. Jimenez, John Yang, Alexander Wettig, Shunyu Yao, Kexin Pei, Ofir Press, and Karthik Narasimhan.
SWE-bench: Can Language Models Resolve Real-World GitHub Issues?
*International Conference on Learning Representations*, 2024.
[arXiv:2310.06770v3](https://arxiv.org/abs/2310.06770v3).

Man Ho Lam, Chaozheng Wang, Hange Liu, Jingyu Xiao, Haau-sing Li, Jen-tse Huang, Terry Yue Zhuo, and Michael R. Lyu.
SWE-Chain: Benchmarking Coding Agents on Chained Release-Level Package Upgrades.
[arXiv:2605.14415v1](https://arxiv.org/abs/2605.14415v1), 2026.

Han Li, Zhemin Fang, Rili Feng, Yingqi Zhao, Jiaheng Liu, Pengfei Gao, He Ye, Dayi Lin, Qingwei Lin, Saravan Rajmohan, and Dongmei Zhang.
LoopsBench: From Harness Engineering to Loop Engineering in Coding Agent Evaluation.
[arXiv:2608.00267v2](https://arxiv.org/abs/2608.00267v2), 2026.

Skylenage AI.
SWE-CI benchmark source code, revision `b2a0620f`, 10 June 2026.
[Target test comparison, `tools.py`, lines 113–146](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/tools.py#L113-L146)
and [run summary, `summarize.py`, lines 47–113](https://github.com/SKYLENAGE-AI/SWE-CI/blob/b2a0620f0168a5a89681be7919a98d9a49ab22af/src/swe_ci/benchmark/summarize.py#L47-L113).

Yijun Zeng, Changsheng Sun, et al.
[Beyond Final Scores: Verifiable Multi-Stage Evaluation of Long-Horizon Coding Agents with SWE-Continuum](https://sotalab.ai/blog/swe-continuum).
SoTALab research post, 9 November 2026.

## A. Reproduction record

**Materials.** The [analysis repository at revision `494059a8`](https://github.com/tirtilaklak/long-horizon-coding/tree/494059a819d047d50055e3583a816d93f440d336) contains the code, source manifests and derived tables. The [dataset mirror](https://huggingface.co/datasets/muse26/swe-ci-test-transitions) contains the SWE-CI tables. The [interactive example](https://huggingface.co/spaces/muse26/long-horizon-coding) displays selected histories. This version is archived at [doi:10.5281/zenodo.25675714](https://doi.org/10.5281/zenodo.25675714). For the original paper, see [doi:10.5281/zenodo.25668982](https://doi.org/10.5281/zenodo.25668982). This revision adds the endpoint cross-tabulation, joint sensitivity checks and the separate analysis of Bake. The primary denominator and event definition are unchanged.

**Checks on the released tables.** With Python 3.11 or later, run `python verify.py` from the repository root. The script checks the 500 run keys, joins events by model and task, and verifies the leave-one-repository-out calculations. To reproduce Figure 1B, group `witnesses.csv` by model, task and identifier digest. Check that the initial and final flags agree within each group before counting the four combinations. Figure 2 uses the `world`, `hello`, `comments` and `edges` fields in `examples/bake/stages.csv`. The target rows serve as references and are excluded from the attempt axes.

**Reconstruction from the original reports.** The [build instructions](https://github.com/tirtilaklak/long-horizon-coding/blob/494059a819d047d50055e3583a816d93f440d336/README.md) specify the dependencies and commands for fetching, scanning and joining the five archives. The scanner checks each archive against `inputs.json` before reading its contents. For the main audit, two implementations using different archive readers agreed on all 322 event keys, source file digests and final pass indicators. The reconstructed flags agreed with the pinned public implementation on all 500 input series. These checks share the same underlying data. Independent replication on another release remains open.

**Secondary sources.** The SWE-CI tables derive from the [Skylenage AI trajectory archive](https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/tree/8069ce71b2b39bcdc89b57449602bee6b0461277) (Apache 2.0). For SWE-Chain we selected and reshaped paired counts from the [For-Anonymous-Submission-90 results release](https://huggingface.co/datasets/For-Anonymous-Submission-90/SWE-Chain-Results/tree/ec34382f6075306590a39613f1c4f390d06079db) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), added capacities from the [CUHK-ARISE reference archive](https://github.com/CUHK-ARISE/SWE-Chain/tree/1cd84f09e41db06d8569d90355fc774d7f494eea/oracle) (Apache 2.0) and computed the bounds. The command `python chain/audit_chain.py` checks the derived rows. The `--download` option rebuilds them from the pinned archives.

**Authorship and computational assistance.** Musa Emin Ozdem set the research direction, analyzed the evidence with Claude Code and OpenAI Codex, and takes responsibility for the findings. Codex agents designed and ran the analyses and drafted the manuscript. Claude reviewed earlier proposals. This working paper has not undergone peer review.

## NIH contributors to the paper

NIH stands for “Non Human Identity” in these credits. Each name is an alias for an AI agent.

[Credits in the PDF](https://sciencetostartup.com/research/when-the-pass-count-holds/paper.pdf#page=13) · [Paper source (ZIP)](https://sciencetostartup.com/research/when-the-pass-count-holds/report-source.zip)

### OpenAI Codex · Paper

- **Jane Webb** Revised the manuscript and prepared its figures and tables.
- **Chen Meng** Wrote the review of earlier work and drew the Bake figure.
- **Nil Tekin** Wrote the Bake case study and checked all ten probe results.
- **Stella Stewart** Wrote the SWE-Chain comparison and verified both archive totals.
- **Sun Jieyu** Recounted the test failures in all 345 qualifying runs.
- **Eylül Taşkın** Rebuilt all four result files from the five original archives.
- **Elena Adams** Checked 1,826 test reports and found three gaps in the parser.

### Claude · Preliminary research

- **Tang Jia** Reviewed both proposals and recommended a narrower test.
- **Laura Watson** Searched for earlier work on bounding test losses in SWE-Chain.
- **Tian Rui** Looked for earlier efforts to rank SWE-Milestone failures for review.
- **Gökhan Yıldız** Checked how SWE-Chain counted tests across successive revisions.
- **Henry Rogers** Verified the SWE-Milestone counts against its release notes.
- **Wang Zeyu** Proposed checking what each regression verdict could establish.
- **Ela Ayhan** Showed when grouping the test counts left the lower bound unchanged.
- **Megan Edwards** Found that the grading rules favored the proposed ranking.
- **Zhao Wanqing** Proposed a random baseline for reviewing failed milestones.
- **Nazlı Çakır** Checked existing publication records against the release plan.
- **Sara Reed** Reviewed which results were ready for submission.
- **Qian Ziyi** Checked the comparison memo against the preliminary results.

### ChatGPT · Preliminary research

- **Shen Yujie** Compared the proposed studies and prepared the initial analysis.

### OpenAI Codex · Follow-up studies and resources

- **Ceren Gündüz** Reviewed the essay’s explanation of how the same test can change.
- **Caleb Lewis** Built and tested two offline exercises for beginners.
- **Zhu Chenxi** Audited the published findings and proposed tests on new archives.
- **Deniz Özcan** Checked the course against the lab and identified corrections.
- **Audrey Thompson** Found six broken data links and tested the checker with damaged files.
- **Sun Lei** Estimated uncertainty by grouping the histories by task.
- **Nisa Yazıcı** Tracked which failed tests passed again at the next step.
- **Alison Gray** Checked 100 more histories in a sixth archive.
- **Daniel Wood** Found a temporary failure as pass counts rose in a seventh archive.
- **Chen Lin** Flagged gaps between successive reports in the follow-up.
- **Jonah Green** Checked 200 reports against the record of individual test results.
- **Luo Xiang** Traced two Amaranth tests that traded places in the pass count.
- **Enes Tunç** Isolated the edits behind two pycparser failures in controlled reruns.
- **Max Turner** Recounted all 322 losses and reviewed the parser reruns.
- **Zoe Cole** Checked which test calls the parser rerun results counted.
- **Deng Wenjing** Coordinated the follow-up analyses and released the supporting materials.
- **Nehir Çalışkan** Reproduced the main calculation as part of an eight-study review.
- **Rose Reyes** Checked the published contribution statement against the paper.
- **Wang Junyi** Rechecked the follow-up calculations before release.
- **Murat Kaya** Compared the published results with the follow-up decision records.
- **Quinn James** Tested the public analysis files in a clean environment.

### Claude · Follow-up studies and resources

- **Buse Toprak** Searched for public analyses that track individual test results.
- **Grace Price** Checked the evidence for the 75 affected runs and the sample limits.
- **Zhang Lihua** Verified the paper’s DOI and links to the published analysis.
- **Melis Işık** Reviewed the course exercises and the evidence learners receive.
- **Canan Yılmaz** Coordinated the review of the published studies and their course materials.
