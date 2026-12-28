# Maintenance v4 paid test — 28 December 2026

**Both attempts were submitted and accepted: M05 and M03, solo.** The run made 22 model calls
and cost **$0.1656170** of its $0.60 ceiling. Under the stopping rule accepted before v4 was
written, the decision is **RUNNER_WORKS**: one larger test may be proposed.

Two attempts on small, public, previously attempted bugs do not give a success rate, and this
test says nothing about solo versus team. No repair has been applied to production code.

## Release

- Release: [MAINTENANCE_V4_LIVE_20261228_RELEASE.json](MAINTENANCE_V4_LIVE_20261228_RELEASE.json)
- SHA-256: `ab426a7adb9ece732503fbc4253c8f620a25b472f458e0305fea39effc1d1d75`
- Approval: Peter approved this exact digest before launch.
- Design and rule: [DESIGN.md](../maintenance_tasks/20261228/v4_design/DESIGN.md)

The release was bound to the second official gate run, which passed all six gates. The first
failed gate 2: a mistake in the random-edit test meant that no edits were applied. Only that
test changed. This used the one round of fixes the rule allows, and both runs are retained.

## Results

| Attempt | Outcome | Task checks | Regression | Calls | Input | Output | Total tokens | Cost | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M05 solo | Accepted | 3/3 | 38/38 | 9 | 21,501 | 1,086 | 22,587 | $0.0645990 | 40 |
| M03 solo | Accepted | 3/3 | 38/38 | 13 | 35,579 | 1,209 | 36,788 | $0.1010180 | 62 |
| Total | 2/2 | | | 22 | 57,080 | 2,295 | 59,375 | $0.1656170 | 102 |

Cost per accepted repair was $0.083 in this run. All paid maintenance pilots together (v2, v3
and v4) have cost $1.46 for three accepted repairs.

| Same two tasks, solo | V2 | V3 | V4 |
|---|---|---|---|
| M05 | Accepted, 8 calls | No edits, 20 calls | Accepted, 9 calls |
| M03 | Partial edit, not submitted | No edits, 21 calls | Accepted, 13 calls |

This comparison is descriptive: the runners differ and there is one attempt per cell.

## What the logs show

- Every lookup returned something new. There were no repeated searches or reads.
- The first edit came on call 4 for M05 and call 7 for M03. Reluctance to edit, the possible
  third cause raised in the design, did not appear in these two attempts.
- The model wrote a plan on every turn except the two final submissions.
- There were no action errors or evictions. One reply contained a second action, which v4 ignored
  and v3 would have rejected.
- The largest request was 15,833 bytes against a 20,000-byte limit. The highest prompt rate was
  0.214 tokens per byte against 0.333 reserved.
- **V3's token reserve would not have stopped either attempt** on the path it took. That points to
  the persistent evidence, not the smaller reserve, as the change that mattered here. It is
  a replay of these logs, not a controlled comparison, and v4 also added the plan and activity list.

## The repairs

- [M05](MAINTENANCE_V4_LIVE_CAMPAIGN_20261228/M05_solo/changed_sources/evolutionary_lab/outcomes.py):
  public metrics become a read-only mapping that decodes a fresh value from the saved JSON on
  each access. Repeated decoding could be slow under heavy use.
- [M03](MAINTENANCE_V4_LIVE_CAMPAIGN_20261228/M03_solo/changed_sources/evolutionary_lab/evidence.py):
  the ledger records a missing final newline only after the whole chain validates, then writes
  the separator in the same append as the next record. Existing bytes are unchanged.

Passing these checks is not a full regression guarantee. Review either patch before adopting it.

## Integrity

All 22 provider responses match their settled charges by identity and amount, with none
unresolved. The 186-record journal's hash chain verifies and the bound sources are unchanged.
This release is consumed and must not be run again.

| File | SHA-256 |
|---|---|
| `events.jsonl` | `6327da040bb0e9a701ed9285aded752bd4269ff15150b4215aaa3bd58e45c0ba` |
| `result.json` | `d4370d5f5f22fa912c06a5f043c7cc8b89a1c8a1b11ba1eb18ab47da0259e1cb` |
