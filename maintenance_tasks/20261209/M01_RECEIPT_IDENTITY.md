# M01 — Enforce receipt identity during execution

Starting commit: `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.

## Problem and reproduction

The distributed launcher's analyzer requires unique provider receipt IDs, but the
live accounting path accepts duplicates. A fake provider returning the same ID
for every response completes all 63 calls and records 63 settled charges against
one ID. Only later does analysis reject the ledger with `DUPLICATE_RECEIPT`.

When the fake provider omits the first response ID, the accounting path records
one $0.001 settlement with a blank ID before execution stops. Analysis then raises
`KeyError: 'id'`. Both resulting ledgers retain valid hash chains: hashing alone
does not validate receipt semantics.

Evidence: `M01_receipt_identity` in the audit JSON. Reproduction uses
`ResponseFault('duplicate_receipt')` and `ResponseFault('missing_receipt')` with the
unchanged distributed runner. No real provider receipt was modified.

Relevant interfaces: `Wallet.settle` and `BoundedClient.complete` in
`collective_lab/pilot_v16.py`, plus the live and replay boundaries in
`collective_lab/distributed_pilot_v1.py`. Inspect callers and recovery behavior.

## Required behavior

A response cannot be treated as a verified settled request without a nonempty,
valid, unique receipt identity. Detect a repeated ID on its arrival and stop before
another paid request. Preserve the reported cost and original response as evidence;
do not count a suspicious charge as free or erase the reservation. Keep a clear
unresolved/quarantined status suitable for later reconciliation. No automatic retry.

## Acceptance checks

- A normal sequence of unique receipt IDs completes and replays with exact totals.
- A duplicate second response stops execution before a third provider request;
  the duplicate response and reported cost remain auditable.
- Missing, empty, whitespace-only and wrong-type IDs are rejected without being
  silently converted into apparently valid receipt strings.
- Missing identity cannot become a completed verified receipt after reopening
  the ledger; attempts to resume remain blocked pending explicit reconciliation.
- Persisted duplicate/invalid receipt identities are detected when loading history.
- The local dollar ceiling and existing unknown-charge behavior remain intact.

Do not solve this solely by removing the analyzer's uniqueness check. Do not
invent replacement IDs or alter historical provider responses. Preserve the
historical source snapshot; implement a corrected version in the task workspace.
