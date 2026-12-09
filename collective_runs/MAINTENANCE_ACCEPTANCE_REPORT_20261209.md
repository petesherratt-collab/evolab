# Maintenance workload acceptance calibration — 9 December 2026

The five real maintenance tasks now have executable acceptance checks and ten
matched repair workspaces. No model repair attempts or paid requests were made.
Production source and historical evidence were not changed.

## Calibration results

| Task | Named checks | Original | Reference correction | Deliberately incomplete repair |
|---|---:|---|---|---|
| M01 receipt identity | 5 | Rejected | Passed | Rejected |
| M02 interrupted report | 5 | Rejected | Passed | Rejected |
| M03 ledger append | 3 | Rejected | Passed | Rejected |
| M04 missing ledger | 3 | Rejected | Passed | Rejected |
| M05 frozen metrics | 3 | Rejected | Passed | Rejected |

All 15 expected control outcomes matched: 19 named checks executed across three
variants (57 test-method executions, with additional subtests). Expected original
and bad-control failures are evidence that these defects are detected, not a
passing full repository test suite. Reference corrections are evaluator controls,
not agent results or production-ready patches.

The checks cover receipt identity/cost preservation and stopping behavior;
incomplete read-only reporting without hiding corruption; append durability and
byte preservation; missing versus existing-empty evidence; and nested metric
immutability with compatible payloads and IDs. Normal successful behavior is
checked alongside each defect. M02's additional report schema is supplied to both
conditions in the public acceptance contract.

## Workspace and evidence verification

Each solo/team pair starts from `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.
All 481 base files plus TASK.md and ACCEPTANCE_CONTRACT.md were hash-checked in
all ten copies. They contain no local credentials, Git object database or evaluator
reference patches. They are independent snapshots under
`/tmp/evolab-maintenance-workspaces-20261209`, and can be recreated from the
committed setup script. They are not OS-isolated execution environments.

The existing signed distributed-information pilot release still verifies all 136
frozen source files. No historical results were regenerated or edited.

Evidence:

- [Validation matrix](MAINTENANCE_ACCEPTANCE_VALIDATION_20261209.json)
- [Full control logs](MAINTENANCE_ACCEPTANCE_VALIDATION_20261209/)
- [Workspace provenance](MAINTENANCE_REPAIR_WORKSPACES_20261209.json)
- [SHA-256 freeze manifest](MAINTENANCE_ACCEPTANCE_FREEZE_20261209.json)
- [Reproduction instructions](../maintenance_tasks/20261209/acceptance/README.md)
- [Participant contract](../maintenance_tasks/20261209/acceptance/ACCEPTANCE_CONTRACT.md)

The manifest binds the baseline, briefs, evaluator source and recorded results.
It is a hash manifest recorded in Git, not a digital signature.

## Next step

Define the solo/team repair protocol and equal resource allowances, implement
restricted participant tool access and cost recording, then prepare a separately
bounded launch with an explicit dollar ceiling. These related, published tasks
support a small development comparison; they are not held-out evidence of a
general collaboration advantage. This calibration does not authorize a paid run.
