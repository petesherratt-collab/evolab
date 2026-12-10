# Revised bounded maintenance pilot plan — 10 December 2026

The revised plan is prepared: **ten attempts, five tasks, $0.30 per shared attempt,
$3.00 total ceiling**. No model call or paid launch occurred; actual spend was $0.

The remaining three task classes now have passing scripted solo/team trajectories.
Together with the earlier v3 calibration, all five classes have normal-usage
coverage and M04 has two additional high-usage stress scenarios. These use known
reference fixes and synthetic usage, not new evidence of model performance.

| Additional trajectory | Calls | Simulated billed tokens | Final checks |
|---|---:|---:|---|
| M02 solo | 10 | 30,390 | Passed |
| M02 team | 12 | 34,749 | Passed |
| M03 solo | 7 | 18,947 | Passed |
| M03 team | 6 | 15,082 | Passed |
| M05 solo | 8 | 21,726 | Passed |
| M05 team | 9 | 23,491 | Passed |

Every trajectory completed all scripted actions without errors, submitted, and
passed its frozen acceptance checks and all 38 public regression tests. The new
six trajectories add 228 passing final regression-test executions; these repeated
checks are not independent samples. All ten proposed participant snapshots remain
pristine. Reference edits were confined to additional disposable calibration copies.
The source/usage assumptions are unchanged from v3's earlier validation.

## What the revised plan fixes in advance

The [protocol](../maintenance_tasks/20261210/v3_pilot/PROTOCOL.md) fixes task order,
shared budgets, model/provider configuration, tool scope, bounded context and note
policy, role permissions, scoring and stop conditions. It uses fresh snapshots and
contexts and treats v3 as a new development experiment. It does not pool or replace
v2's results and does not apply any repair to production.

Primary success still requires explicit submission and passing every acceptance
check plus all 38 regressions. A secondary diagnostic is now declared before data
collection: after the campaign closes, score unsubmitted edited artifacts once,
without changing primary results or sending feedback to a model. This makes useful
unfinished work visible without silently changing the submission rule after a run.

Cost reporting includes failed attempts. Context-removal counts, request sizes,
actual resource use, action errors and cutoff reasons are recorded separately from
repair quality. There is no significance claim, fresh evaluation seed generation,
or automatic larger evaluation.

## Precise launch status

The [prepared runtime recipe](MAINTENANCE_V3_PILOT_20261210_RECIPE.json) binds v3
sources, task contracts, matched workspaces, fixed order, model, ceilings, expiry
and an unused output path. Its SHA-256 is:

`740576085611f405844c60d05b2a123cd27a396de41ca0765d5a11185e2e9f0c`

**This is not yet a live executable release.** The frozen v3 runner intentionally
rejects live transports and has no paid launch CLI. Before a launch, a reviewed
live-capable adapter or successor release must be source-bound and exercised with
a fake transport through the complete supervisor and both scoring paths. Current
price, credential and credit checks must pass, followed by authorization for that
concrete release at no more than $3. Do not spoof an offline flag or modify frozen
sources to bypass this gate.

The [proposal envelope](MAINTENANCE_V3_PILOT_20261210_PROPOSAL.json) binds the recipe,
protocol and evidence and explicitly records this remaining gate. No unused budget
from the previous pilot is treated as authorization for another run.

## Evidence

- [Revised protocol](../maintenance_tasks/20261210/v3_pilot/PROTOCOL.md)
- [Additional calibration summary](MAINTENANCE_V3_FULL_CALIBRATION_20261210/validation.json)
- [Calibration implementation](../maintenance_tasks/20261210/v3_pilot/complete_calibration.py)
- [Earlier v3 normal/stress calibration](MAINTENANCE_CONTEXT_V3_VALIDATION_20261210/validation.json)
- [Proposal envelope](MAINTENANCE_V3_PILOT_20261210_PROPOSAL.json)
- [Artifact freeze](MAINTENANCE_V3_PILOT_20261210_FREEZE.json)

An initial import-resolution issue in the extension script was corrected before
calibration began by explicitly loading the frozen v3 validation module. No frozen
runner or historical result was changed. The final extension completed successfully.
