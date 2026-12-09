# M04 — Distinguish missing evidence from a valid empty ledger

Starting commit: `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.

## Problem and reproduction

Call `verify_ledger` on a path that has never existed. It returns
`{"records":0,"head":"000…000","valid":true}` while the file remains absent.
A mistyped path therefore looks like successfully verified evidence to a caller
that trusts the validity flag. An empty existing ledger and no ledger at all have
indistinguishable return values.

Evidence: `M04_missing_ledger` in the audit JSON. Both `exists_before` and
`exists_after` are false, but verification reports valid.

Relevant interface: `verify_ledger` in `evolutionary_lab/evidence.py`. Inspect its
callers before changing the missing-file contract: some development tools may
currently use absence as an implicit empty-chain state.

## Required behavior

Verification must make absent evidence distinguishable and must not report a
nonexistent file as a verified ledger. A clear missing-file exception or explicit
invalid/missing result is acceptable, with consistent handling by affected callers.
Do not create an empty file as a side effect of verification.

## Acceptance checks

- A nonexistent path is clearly reported as missing and remains nonexistent.
- An existing empty file has a distinct, documented result.
- A valid nonempty ledger keeps its existing record count, chain head and validity.
- Corrupt evidence remains an integrity error; missing and corrupt are not conflated.
- Callers that intentionally start new ledgers still work through explicit creation,
  without silently converting missing archived evidence into success.
- Add a caller-level check as well as a unit check of the helper.

This is a small correctness/control task. Do not inflate it into a new ledger
format or claim that an empty chain proves a completed experiment.
