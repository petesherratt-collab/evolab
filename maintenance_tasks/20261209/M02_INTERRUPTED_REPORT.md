# M02 — Report a settled but malformed provider response

Starting commit: `d812414a4fcc1a8b2db3e52b050ec92641f5610c`.

## Problem and reproduction

A response supplies a valid unique ID, a known $0.001 cost, completion tokens and
an answer, but omits `usage.prompt_tokens`. The launcher settles that charge and
stops with `INVALID_DOLLAR_AMOUNT`. Read-only analysis then raises
`KeyError: 'prompt_tokens'` instead of producing a usable incomplete-run report.

Evidence: `M02_interrupted_report` in the audit JSON. The fake response is generated
by `ResponseFault('missing_prompt_usage')`. Exactly one fake POST occurs; the
ledger chain is valid, the cost is known and no decision output is accepted.

Relevant interfaces: `BoundedClient.complete` in `collective_lab/pilot_v16.py`
and `analyze` in `collective_lab/distributed_pilot_v1.py`.

## Required behavior

Keep execution stopped. Let read-only analysis produce an explicit incomplete
report containing the known settled cost, missing/invalid usage status and
unfinished stage outcomes. Distinguish a verified charge from a verified model
completion. A report must not pretend that absent token usage is zero, that the
response passed its token bound, or that unstarted stages were model errors.

## Acceptance checks

- Missing prompt-token usage with a known receipt/cost yields an incomplete report
  with exactly the recorded $0.001 charge and an explicit usage-validation failure.
- Missing completion tokens, invalid token types and an unusable response choice
  yield similarly inspectable reports where the ledger contains enough information.
- No failed validation is relabeled as a valid completion; uncompleted final
  conditions retain the protocol's penalty and their distinct cause.
- A genuinely unknown charge remains unresolved; known costs are not lost or doubled.
- A hash-chain or receipt mismatch still causes an integrity failure. Do not broadly
  catch and suppress every validation error as though corrupted evidence were valid.
- A successful campaign retains identical scores, costs and request reconstruction.
- Repeated read-only analysis sends no requests and changes no ledger bytes.

This task concerns reliable reporting, not automatic restart or provider retries.
It starts independently from M01 and must not require that task's patch.
