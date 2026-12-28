# Second v4 test — plan

Peter accepted this plan and its success rule on 28 December 2026, with M01 included, before
the release was built. No paid call was made, and this does not authorize one. It follows the RUNNER_WORKS decision, which allows one larger test.

## Question

Can the v4 runner, unchanged, produce accepted repairs for bugs that no version has solved?

## Proposal

One solo attempt each on **M04, M02 and M01**, in that order. The ceiling is **$0.90**: the same
$0.30, 60,000 tokens, 40 calls and 900 seconds per attempt. No retries.

All three run whatever the earlier results are, so an early failure cannot hide a later one.
Only an unresolved charge, a failed price check or an infrastructure fault stops the run early.

## What to expect

The simulated model was given the lookups from v3, any missing code the reference fix changes,
and the reference edits. It waits until everything is visible before editing.

| Task | Simulated result | Tokens | Outlook |
|---|---|---:|---|
| M04 | Accepted, 10 calls | 30,820 | Good. One small change, but its callers matter. |
| M02 | Accepted, 15 calls | 51,887 | Tight. Four edits across two files. |
| M01 | **Out of tokens, no edits** | 54,162 | Poor. Its evidence does not all fit in the 10,000-byte store. |

For M05 and M03 the real model used 13–16% fewer tokens than the simulation and one call fewer.
A real model can also edit in stages, which the simulation cannot. M01 is therefore possible,
but failure is the more likely result.

**M01 stays in** because it shows where the runner's limit is. Enlarging the evidence store or the
allowance to help it would be a different runner, and would make the result harder to interpret.
Dropping M01 would cap the cost at $0.60 but leave that limit untested.

## Success rule, fixed before the run

"Accepted" means submitted and passing every task check and all 38 regression tests.

| Accepted | Decision |
|---|---|
| 2 or 3 of 3 | V4 is worth testing on new, unseen bugs. |
| 1 of 3, and it is M04 | V4 is for small fixes only. Stop expanding it. |
| 1 of 3, and it is M02 or M01 | Mixed result. Stop expanding v4. |
| 0 of 3 | Stop. M05 and M03 do not carry over to other tasks. |

- Repairs that were submitted but failed the checks are reported separately from attempts that
  never submitted, naming each check that caught them. They do not count as accepted.
- No rerun, prompt change or limit change for these three tasks, whatever the result.
- Token, dollar, size, call and time stops count as failures. Unsubmitted patches are scored
  separately and do not count.
- An infrastructure fault voids only the attempt it interrupts and any not yet started. One
  replacement run of those is allowed, with new approval. A second fault means stop.
- Three attempts do not give a reliable success rate, and team mode is not tested.

## Work needed first, all offline

1. Create a separate release package. The runner's context, engine, provider, evidence, isolation
   and prompt files must be byte-identical to v4. Only the task order, the ceiling and the
   decision rule change, with their tests.
2. Rerun all gates, and rehearse 3, 2, 1 and 0 accepted, plus an outage. M01's simulated failure
   is recorded as a known risk, not a gate failure.
3. Recheck price, model, credit and key allowance, then prepare a release for approval by digest.

## After this test

All five tasks are public and have been used repeatedly during development. Whatever the result,
a claim that v4 works more generally needs new bugs it has never been tested on.

## Reproduce the simulation

Run from the repository root, with a new output folder each time (also for M02):

```sh
python3 -B maintenance_tasks/20261228/v4_second_test/feasibility.py M01 /tmp/v4-feasibility-M01
```
