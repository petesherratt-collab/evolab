# Concrete maintenance workload — 9 December 2026

The offline repository audit produced **five reproducible task briefs** based on
existing behavior. No bugs were planted and no production fixes were applied.
The work can now be evaluated by whether a final patch repairs a real problem
without breaking valid behavior, rather than by performance on another toy task.

## Confirmed observations

| ID | Observation on the unchanged code | Practical consequence |
|---|---|---|
| M01 | A simulated campaign completed 63 calls using one repeated receipt ID; analysis then rejected it. Missing IDs can be recorded as blank settled receipts. | Execution and audit disagree about what constitutes a verifiable charge. |
| M02 | A response with a known $0.001 simulated charge but missing prompt-token usage stops execution; analysis raises KeyError rather than returning an incomplete report. | Operators cannot obtain the normal recovery report even though part of the accounting is known. |
| M03 | A one-record ledger without a final newline verifies, but appending another record concatenates the JSON objects and makes it unreadable. | An accepted input is corrupted by a normal append operation. |
| M04 | A never-created path returns zero records and valid=true. | Absent evidence can be confused with a verified empty ledger. |
| M05 | Nested public metrics on FrozenOutcome can be changed while its payload and ID remain unchanged. | Consumers of the public metrics and frozen payload can see different values. |

These are failure-injection and local-file observations, not evidence that any
completed real pilot was mischarged or had incorrect scores. In particular, M05's
stored snapshot remains protected; the inconsistency is in the public object view.
M04 is a missing-file contract ambiguity requiring explicit behavior at its callers.
The other findings reproduce direct execution/reporting/storage failures.

## Task package

[The task index](../maintenance_tasks/20261209/README.md) links five self-contained
briefs. Each identifies the common starting commit, a reproducible trigger,
expected behavior, acceptance checks and scope boundaries. None supplies a patch.

The common baseline is `d812414a4fcc1a8b2db3e52b050ec92641f5610c`. Candidate repair
attempts must start separately from it. Historical signed experiments remain tied
to that original source; fixes belong in separate development versions. Do not
change signatures or historical responses to make a modified program appear frozen.

The public reproduction script creates and removes temporary fixture ledgers and
uses the existing fake provider transport. Networking is blocked. Fake charges
in the audit output are not OpenRouter spending. The script records current
behavior; the future executable acceptance suite must instead assert the required
corrected behavior and meaningful additional edge cases.

## Validation

- All five observations reproduced; the ledger examples retained valid chain hashes
  up to the specified failing operation.
- Relevant source files and the reproduction script are hashed in the audit output.
- All brief links and artifact bindings were checked.
- **38 targeted existing tests passed**, with no failures, errors or skips.
- The full 280-test suite was started but interrupted before completion because
  older generator fixtures were time-consuming. It is not reported as passing.
- The latest completed real pilot still verifies against its original signed sources.
- Production code and existing test files were left unchanged. No paid model
  requests, evaluation seeds or new experiment release were created.

## What this does and does not establish

These tasks have real maintenance value, including two small control tasks. They
have not been calibrated for agent difficulty, and five cases cannot support a
broad claim about software-engineering ability. M01/M02 share accounting code;
M03/M04 share the ledger module. Their outcomes must not be treated as independent
samples of five unrelated systems.

The audit author already knows the defects. Future solo/team attempts need fresh
contexts, the same briefs and tools, separate workspaces, and equal total resource
allowances including team communication costs. The pooled solo process must have
a full opportunity to inspect, edit, test and revise. Final patches should be
judged by behavior and regressions, with costs and time reported alongside success.

**Next deliverable:** package the executable acceptance checks and isolated task
workspaces, then specify a small costed development comparison. Freeze those checks
before model attempts, keep failed/unfinished attempts, and do not select only tasks
that beat a solo agent. No paid comparison is authorized or launched by this audit.

## Evidence

- [Task index and five briefs](../maintenance_tasks/20261209/README.md)
- [Observed reproduction results](MAINTENANCE_CANDIDATE_AUDIT_20261209.json)
- [Offline reproduction code](../collective_lab/maintenance_audit_v1.py)
- [Validation and source bindings](MAINTENANCE_WORKLOAD_VALIDATION_20261209.json)
