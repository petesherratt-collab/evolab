# M05 — Keep a frozen outcome's public metrics consistent

Starting commit: `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.

## Problem and reproduction

Construct a `FrozenOutcome` with
`metrics={"nested":{"score":1},"samples":[1,2]}`. Assignment through
`outcome.metrics["nested"]["score"] = 99` succeeds, as does appending 3 to its
samples list. The public metrics now show the changed values, but `payload()`
still returns score 1 and samples [1,2], and `outcome_id()` is unchanged.

Evidence: `M05_nested_frozen_metrics` in the audit JSON. The payload snapshot is
protected, but the supposedly frozen public object exposes mutable descendants,
so consumers reading its metrics can disagree with consumers of its stored payload.

Relevant interface: `FrozenOutcome.__post_init__`, `metrics`, `payload` and
`outcome_id` in `evolutionary_lab/outcomes.py`.

## Required behavior

Keep the publicly observable metrics consistent with the frozen snapshot. Either
recursively immutable views or defensive copies are acceptable: attempted changes
must be rejected or must not persist on the outcome. Retain JSON-serializable
payloads and stable existing outcome IDs for unchanged input.

## Acceptance checks

- Nested dictionaries, lists and mixtures cannot persistently mutate the outcome
  through its public metrics interface.
- Mutating the caller's original input after construction cannot affect either
  public metrics or stored payload.
- Mutating a returned payload cannot affect later payloads or outcome IDs.
- Repeated public reads and payload reads represent the same logical values.
- Existing scalar-metric behavior and frozen IDs remain compatible.
- Include several nesting levels and list-of-dictionary cases, not only the
  disclosed example. Do not forbid legitimate nested JSON metrics to hide the issue.

This task does not require changing historical payloads or IDs, or redesigning
outcome scoring. Implement in an isolated task workspace, preserving the original
snapshot for historical replay.
