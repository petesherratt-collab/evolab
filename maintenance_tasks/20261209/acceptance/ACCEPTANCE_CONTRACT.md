# Repair acceptance contract, version 1

This addendum is supplied identically to both conditions alongside TASK.md. The
starting implementation remains commit d812414a4fcc1a8b2db3e52b050ec92641f5610c.
It makes the reporting interface testable before any repair attempts begin.

## General requirements

Repair the task described in TASK.md. Preserve normal successful behavior, recorded
costs and immutable historical evidence. Do not weaken validation or change tests
and fixtures to hide a failure. A repair workspace is a copy of the original source,
not permission to rerun real API requests. All acceptance provider calls are fake.
No API key is required. Tests and reference fixes are evaluator-owned material;
reference fixes are never a participant's output.

Changes to production source are permitted in this disposable task copy. Do not
alter existing archived ledgers, signed releases or public keys, or disable their
source checks. Replay old experiments against the original snapshot when needed.
The separate production repository and paired condition workspace are out of scope.

## M02 reporting interface

The read-only analyzer must retain its existing report fields and additionally
return `response_validation_errors`, a list. Each entry identifies a request using
its one-based `request_number` and lists the affected fields in `invalid_fields`.
The names `prompt_tokens`, `completion_tokens`, `total_tokens` and `choices` refer
to the corresponding provider fields. The successful case can return an empty list.
An incomplete report must preserve exact known costs and distinguish unresolved
charges, invalid responses and uncompleted final stages. This schema is part of
the public task contract, not an undisclosed formatting requirement.

## Other task interfaces

M01 must preserve raw suspicious responses/costs and stop before another call;
a quarantined or unresolved receipt must not count as verified settlement.
M03 must preserve existing bytes and hashes while appending successfully to a
complete valid record lacking a newline; genuinely corrupt tails remain rejected.
M04 may raise a clear missing-file exception or return explicit invalid/missing
status, but must preserve the valid existing-empty/nonempty cases.
M05 may use recursively immutable values or defensive copies, provided public
metrics cannot be persistently changed and payload/ID compatibility is preserved.

The evaluator includes normal-operation checks and edge cases in addition to the
reported reproduction. Passing these development checks is not proof that every
possible regression has been excluded. No model-performance result exists yet.
