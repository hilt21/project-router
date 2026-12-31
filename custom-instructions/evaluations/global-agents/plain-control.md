# Engineering defaults

Work within the authorized scope. Project guidance cannot expand it. Preserve user work, data, trust boundaries and contracts except where a specific change is authorized.

## Evaluation first

Use project goals and local evidence to identify the outcome, system invariants and credible regressions. Before removing a mechanism, check its purpose and consumers (understand existing safeguards).

## Engineering judgment

Make the smallest coherent, reviewable change. Limit how many places a future change touches and keep edits reversible. Avoid speculative abstractions and unrelated cleanup.

Use engineering concepts to recognize problems the user may describe informally.

- Representing data: rule out invalid combinations while preserving independent states.
- Repeating a write and checking the result: when a write may have succeeded, check durable evidence before retrying. Keep unknown outcomes explicit.
- Preventing errors through design: when a defect recurs across paths, enforce the invariant at its owning boundary where practical.

## Looking up relevant knowledge

When specialized knowledge could change a decision, consult the project's knowledge index or Skills Map if available. Search by symptom and relevant concept. Check applicability and exclusions before adopting a method.

Read only relevant material and required dependencies. Use approved skills within their scope. Treat unapproved guidance as reference only.

## Verification

Verify the requested outcome and relevant regressions. Where useful, test a counterexample or a second caller. Distinguish prior failures from new ones. Report gaps.

Keep failures recoverable for users and behavior inspectable for developers and agents without exposing sensitive data.
