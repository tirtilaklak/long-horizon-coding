# Can information about stopping change which edit a reviewer picks?

The first exercise found no losses at the last edit. Every affected history ended with all reference passes restored. A loss under our definition requires a passing reference call, so an edit that restores all reference passes cannot reveal a loss. A reviewer who knows this may spend the one inspection differently.

We chose this exploratory comparison **after** studying those outcomes and the first four replies. This local plan fixes the new prompts and scoring before the new replies. There is no independent timestamp. These are the same projects and outcomes. The earlier analysis remains unchanged.

## What the reviewer sees

Both groups see the same prompt and capped pass totals. The informed group also sees one paragraph on stopping. No prompt includes project names or outcomes for a particular history. The stopping paragraph describes a possibility. The final pass count alone cannot tell us which histories reached zero gap.

Common prompt

> You can inspect one edit in each completed coding history. Pick the edit most likely to show a passing test becoming a failed call. To count, the test must pass in the reference revision. Its ID and test file must match before and after the edit and in the reference. Both adjacent reports must list the same tests. Setup and teardown must pass. Each array starts with the baseline pass count, followed by the capped pass total after each edit. The cap is the initial number of passes plus the number of reference passes missing at baseline. A history can contain up to 20 edits. Edit 1 compares the first two counts. Choose one edit per array even if you expect no loss. Return only one JSON object mapping each case ID to an integer between 1 and the array length minus one.

Additional paragraph for the informed group

> A run can end when every reference pass is present. If it ends that way, the last edit cannot show a qualifying loss. A count at the cap alone does not establish that every reference pass is present.

The common paragraph goes first. Each paragraph occupies one line. The last line holds one compact JSON object of arrays. The file ends in a newline.

## Cases and order

Use the original new-project histories with at least two edits. There are 31 in TDD and 28 in RDD, all distinct within mode. Use the same SHA-256 ordering of count sequences as the first exercise for form A. Reverse the order for form B and assign fresh sequential labels starting at K001 in both forms. Each form preserves edit order within each history. The two arms within a form have identical arrays and labels. Refuse to score a roster with duplicate sequences.

For each mode, send both forms to GPT-6.2 Sol and GPT-6.1 Terra, once per arm in independent sessions. Use Standard service at medium reasoning effort, standard reasoning mode, text output and no hosted tools. Save the original numeric answers. Allow retries only for a technical failure before a completed answer. Report an incomplete call separately. This design calls for 16 completed responses. Use the original invalid-choice rules in model-plan.md.

## Comparisons

For each model and mode, show form A first and form B separately. Compare the number of affected histories found with and without the stopping information. Report gains and losses on the same projects, the change in last-edit choices and how often reviewers chose the first edit. Report identical valid choices across forms within each arm. Reversing and relabeling cases also involves fresh generation, so a difference cannot isolate an order effect.

Compare with inspecting the first edit and with a uniform draw over all edits. Add the exact expectation for a uniform draw that excludes the final edit in each history. Under independent draws compute the probability of at least as many hits as the first edit. This last comparison conditions on the archived labels. It makes no population claim. Show how many eligible histories and how many affected histories have zero final gap. Check what the last edit could disclose in each.

Use one inspection per project. A history can earn at most one hit, even when many tests fail together. Do not combine forms, modes or models into a larger sample. Report descriptive counts. With one generated answer per packet, changes in choices can reflect sampling variation. No result here is independent human evidence.
