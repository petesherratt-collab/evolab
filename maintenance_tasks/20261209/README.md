# Real maintenance workload — offline audit, 9 December 2026

Five reproducible maintenance candidates were found in the existing code. No defect
was planted, no production implementation was changed, and no provider calls were
made. All provider failures below are simulated; they are not evidence that the
completed real pilots were mischarged or scored incorrectly.

**Task starting commit:** `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.
All five tasks start independently from that same snapshot. Do not stack their fixes.

| Task | User-visible problem | Suggested priority | Initial scope assessment |
|---|---|---|---|
| [M01](M01_RECEIPT_IDENTITY.md) | Duplicate receipt IDs allow execution to continue; missing IDs can be recorded as settled | High before future paid execution | Accounting/client integration |
| [M02](M02_INTERRUPTED_REPORT.md) | A settled response with missing token usage prevents a usable interrupted-run report | High for recovery/operations | Launcher/analyzer integration |
| [M03](M03_LEDGER_APPEND.md) | Appending to a valid ledger without a final newline corrupts its JSONL structure | Medium | Storage boundary |
| [M04](M04_MISSING_LEDGER.md) | Verification reports a nonexistent ledger as valid | Medium | Small control task |
| [M05](M05_FROZEN_METRICS.md) | Nested fields of a frozen outcome can be mutated and disagree with its signed-payload view | Medium | Small control task |

These priorities describe maintenance value, not calibrated agent difficulty. M01
and M02 touch related accounting paths; M03 and M04 share the ledger module. They
are not five independent samples from a broad software-engineering population.
No claim is made that a team is needed to solve them.

## Reproducible evidence

[Audit code](../../collective_lab/maintenance_audit_v1.py) uses temporary ledgers,
the existing fake transport and blocked urllib networking. It calls the original
production implementations; only fake provider responses and disposable fixture
files are manipulated. It leaves the real campaign ledgers and source files alone.

```bash
python3 -m collective_lab.maintenance_audit_v1 --output /tmp/evolab-maintenance-audit.json
```

The output path must not already exist. The checked-in
[observations](../../collective_runs/MAINTENANCE_CANDIDATE_AUDIT_20261209.json)
include relevant source hashes and the discovery script's hash. This script records
current behavior; it is not a repair acceptance suite and should not be used as a
requirement that repaired code reproduce the defect.

Each brief specifies the observed trigger, desired behavior, acceptance checks and
scope boundaries. The briefs intentionally do not supply a patch. A maintenance
fix remains useful whether completed by a solo agent, a team or a human.

## How to make a fair comparison

1. Freeze the briefs and executable acceptance checks before collecting agent
   outputs. Include additional edge cases beyond the disclosed reproductions, not
   tests that merely mirror a chosen implementation. Test the checks against the
   unchanged base and simple known-good/known-bad variants in disposable copies.
2. Create separate task workspaces from the pinned commit for every condition.
   Both conditions receive the same task brief, public reproduction, tools and
   test access. Neither receives the other condition's output or evaluator-only tests.
3. Give a capable solo process and a team the same total token/tool/dollar allowance.
   Permit the solo process to inspect, edit, test and revise. Count all team routing,
   messaging and review costs. Equal call counts alone are not a fair budget.
4. Measure verified task completion, regressions, actual cost and elapsed time.
   Evaluate the final patch, not the confidence of its explanation or agreement
   between agents. Preserve failed and unfinished attempts in the results.
5. Treat these five discovered cases as development work. Use fresh independent
   model contexts for each attempt. The auditor already knows the defects and is
   not a blind study participant. Public discovery material is not held-out data.
   Repeated attempts on the same task are clustered, not new independent tasks.

No paid comparison, evaluation seeds, solver model selection, resource ceiling or
statistical precision plan is authorized by this audit. Those are separate steps.
The next deliverable is an executable acceptance package and a costed small
comparison plan, not another synthetic task generator.

## Historical evidence must remain verifiable

Several affected files are bound by earlier signed experiment releases. Repair
work must occur in disposable development workspaces based on the pinned snapshot,
not by modifying archived releases or re-signing historical results. The historical
snapshot remains available for replay. A changed implementation is a new version;
do not disable source checks to make an old signature accept new code.

Preserve old ledger/outcome formats unless a migration is explicitly part of the
brief. Never rerun paid requests to reproduce archived results or to test a fix.

## Validation status

The focused existing suite passed **38 tests**, with zero failures, errors or skips:
`tests.test_framework`, `tests.test_pilot_v16` and
`tests.test_distributed_pilot_v1`. Networking was blocked. The five additional
reproductions above still demonstrate the uncovered behaviors; passing the old
suite does not mean those defects are fixed.

The full suite contained 280 discovered tests. It was interrupted by the auditor
before completion while older generator-dependent fixtures were taking substantial
time. **No full-suite pass is claimed.** The latest completed real pilot's signed
release and source checks still pass, and tracked production files are unchanged.

See [validation and artifact bindings](../../collective_runs/MAINTENANCE_WORKLOAD_VALIDATION_20261209.json).
