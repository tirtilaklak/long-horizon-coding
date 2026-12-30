# One inspection per completed run

A release reviewer knows the sequence of capped pass counts. Suppose opening the detailed reports for one adjacent pair costs one inspection. On histories with nondecreasing capped totals, can a reviewer identify a transition where a passing test failed?

Use the first five archives as the descriptive baseline. Test the same rule separately on the eighth and ninth smallest archives by compressed size, MiniMax M2.1 and GPT-5.4. Both cover tasks from the original benchmark. The previous studies used all of the sixth archive and part of the seventh. Keep those two out of this comparison.

Choose the smallest increase in capped passes, including zero. Take the earliest tied transition. Compare with the first transition, the last, the largest increase with the same tie rule, and the exact expectation for a uniformly chosen transition per run. Also evaluate a uniform draw among minimum ties. Inspect every eligible history once. Report how many affected histories each rule finds, inspections used and how many have no loss in the archive. Report results within each archive and on the intersection of eligible task IDs. Count histories, not the number of tests lost in an inspection.

Use the original strict witness and scoring definitions. A match says what the reports recorded. The archive cannot establish what a fresh execution would do. This is a retrospective rule for completed histories, with no information about the cost of reading each report. The plan was written locally before downloading these two archives. It has no public registration.
