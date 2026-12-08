# Collaboration launcher: offline validation

The seven-call proposal/review launcher is implemented in
[collaboration_pilot_v1.py](../collective_lab/collaboration_pilot_v1.py), with
[nine dedicated tests](../tests/test_collaboration_pilot_v1.py).
No paid requests, real development state draws, signed preparation or executable
release were produced during implementation. Mock draws are test fixtures only.

The launcher implements the 12-state allocation, isolated A/B proposals, shared
one/two-proposal reviews and continuing solo draft/revision/final transcript.
Invalid proposals become the same unavailable marker. All seven scheduled calls
remain assigned even when a proposal says finish. No evidence is purchased during
review; public optimal-continuation scoring occurs during offline replay.

It reuses the existing durable reservation and settlement client with a $7 ceiling,
84-request maximum, pinned standard OpenAI endpoint and source/price checks before
requests. An interrupted ledger cannot automatically resume. A completed ledger
cannot spend again. The command-line paid entry point requires a verified signed
release bound to the prepared tasks, blueprint, controls and sources. Preparation
itself writes execution_authorized=false; no automatic authorization is provided.

Offline checks cover a complete 84-call mock campaign and replay, duplicate-launch
blocking, timeout/unresolved-charge handling, malformed drafts, price/source
changes, over-reservation charges, the $7 reservation boundary, proposal visibility,
allocation reproducibility and bounded transcripts. The first targeted combined
suite passed 36 tests (eight new plus existing spending and scorer tests); a ninth
new test explicitly checks the $7 boundary. The dedicated nine-test suite passed.

All 528 candidate states were checked at all seven stages with every item ID and
500 four-byte Unicode characters per reason. The largest serialized request was
17,884 bytes, below the 20,000-byte limit. These overinclusive item lists bound
valid proposals; they are not model outputs. JSON escaping is included in the size.

Replay verifies the ledger chain, reservations/receipts, unique receipt IDs, wire
requests and responses, reconstructed public messages, normalized outputs and
final scores. Unfinished stages remain explicitly uncompleted with penalty 2;
unresolved reservations are reported rather than retried. A mocked timeout exposed
an initial audit bug caused by using the live wallet constructor for read-only
reconciliation; the analyzer now reconciles outstanding reservations separately.

## Next release step

Review this implementation and freeze/sign its sources before drawing the 12
actual development states. Produce a signed prepared artifact with execution
still disabled, inspect its public requests, then create a separately authorized
signed executable release and check account credit. Do not run old pilot entry
points or treat unused historical allowances as authorization. The expected
$0.40–$1.00 planning range and proposed $7 ceiling remain those in the
[pilot plan](../COLLABORATION_REVIEW_PILOT_PLAN_20261208.md); current prices must be
checked again at launch. No automatic evaluation promotion is implemented.
