# Which tests are likely to fail at the next edit?

We fixed this design after reading the five-archive persistence totals and the published prefix of Sonnet 4.6, before computing matched outcomes or processing the full Sonnet archive. This is an exploratory follow-up. The same benchmark tasks recur across archives.

Take every matched pass-to-fail event in a history with nondecreasing capped totals. Compare its next call with the next call after the same test passed twice on a clean transition. Use the original fixed-roster and reference rules. Require identical task, full ID and test file bytes. Both histories need one further observation. Exclude overlapping three-step windows within a run. Keep all reasons for exclusion. Match with replacement before examining either next call.

Prefer the same count direction (flat or rising), then the same model. Minimize the absolute differences in raw gain, starting pass count and iteration number in that order. Break ties by model and starting iteration. Keep only normal next calls on the same file for the paired estimate. Report both directions of disagreement. Average paired differences within each repository, then weight repositories equally. Resample whole repositories 20,000 times with seed 20261230 for percentile limits. Also show pooled events, removal of Bake and pairs sharing a model and direction. Report control reuse.

Repeat the procedure for the sixth archive, Sonnet 4.6, with controls drawn only from that archive. Keep the five archives separate. Use each arm's pooled five-archive matched rate as its fixed prediction for the corresponding sixth-archive arm. Compare the predicted and observed rates and Brier scores with a single pooled prediction. Also exclude the 11 previously published Sonnet tasks. Sample size, reuse of controls and task overlap limit interpretation.

A recorded failure after another edit can reflect changes in code or environment. These comparisons cannot establish causation, reproducibility on a frozen revision or a need to hold a release.
