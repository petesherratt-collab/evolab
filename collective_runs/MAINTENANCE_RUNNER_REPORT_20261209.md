# Maintenance repair runner — 9 December 2026

The comparison protocol and offline controlled runner are implemented. Ten runner
checks passed with zero skips, including real filesystem/network isolation,
credential/environment exclusion, timeout cleanup, receipt identity, unresolved
reservations, shared budgets, role permissions and frozen-input provenance.

Both scripted conditions completed all three public regression modules: **38 tests
passed per condition**, 76 executions altogether. These scripts made no repairs
and used no model. “Submitted” in their logs means the scripted workflow reached
its submission step; it does not mean a defect was fixed or accepted.

All ten participant workspaces remain pristine. Production source and historical
results remain unchanged, and the existing signed pilot still verifies 136 source
hashes. Actual new API requests: **0**. Actual spend: **$0**. Receipt costs in the
smoke logs are explicitly simulated values, not provider billing records.

## Defined comparison

Solo and the implementer/reviewer/integrator team receive the same shared ceilings
per task: 60,000 billed input/output tokens, 40 calls, 60 tool actions, 15 minutes,
and a proposed $0.30 allowance. The ten-attempt ceiling is therefore $3.00. This is
a proposed bound, not a cost estimate or paid authorization. Model/provider and
verified pricing are still to be pinned before launch. Team routing and messaging
must count against its common wallet; no small separate role budgets.

[Protocol](../maintenance_tasks/20261209/runner/PROTOCOL.md) specifies pair order,
role permissions, outcomes, failures, cost reporting and the launch gate. No
statistical significance claim or automatic promotion is planned for these five
related public development tasks.

## What works now

The runner verifies the frozen acceptance artifacts and exact starting snapshot;
restricts reads/writes to the allowed task material; executes only fixed public
test commands in disposable Bubblewrap environments; records actions/results in
an fsynced hash chain; enforces shared offline budgets; and preserves changed
source artifacts. Evaluator material and other workspaces are not mounted for
candidate test execution. Isolation failure stops the run, without a host fallback.

## Remaining before a paid comparison

The CLI only replays trusted offline scripts. It does not yet maintain real model
contexts, deliver messages to a model, call a provider, compute independent billing
reservations, enforce the aggregate campaign ceiling, or run final acceptance
scoring automatically. Add and validate these together with a pinned provider,
concrete pricing, aggregate storage quota and campaign supervisor before requesting
approval for the bounded launch. Current process limits are per-user rather than
dedicated cgroup quotas; file-size limits do not cap total disk consumption.

Validation exposed and corrected two infrastructure issues: Linux's per-user
process limit must account for already-running host threads, and the integration
harness must enable isolation tests before importing their conditional decorators.
The final complete validation passed after those corrections.

Evidence and reproduction:

- [Runner instructions](../maintenance_tasks/20261209/runner/README.md)
- [Validation summary and source hashes](MAINTENANCE_RUNNER_VALIDATION_20261209/validation.json)
- [Runner test log](MAINTENANCE_RUNNER_VALIDATION_20261209/unit_tests.txt)
- [Solo event ledger](MAINTENANCE_RUNNER_VALIDATION_20261209/solo/events.jsonl)
- [Team event ledger](MAINTENANCE_RUNNER_VALIDATION_20261209/team/events.jsonl)
- [Artifact hashes](MAINTENANCE_RUNNER_FREEZE_20261209.json)
