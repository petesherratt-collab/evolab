# Maintenance v4 second paid test and close-out — 28 December 2026

**One of three repairs was accepted: M04.** M02 was submitted but rejected, and M01 ran out of
tokens before submitting. The run made 43 model calls and cost **$0.4123255** of its $0.90
ceiling. Under the rule accepted before the run, the decision is **SMALL_FIXES_ONLY**: v4 is for
small fixes only, and it will not be expanded.

These are single attempts on known, previously attempted bugs. They do not give a success rate
and say nothing about solo versus team. No repair has been applied to production code.

## Release

- Release: [MAINTENANCE_V4_SECOND_LIVE_20261228_RELEASE.json](MAINTENANCE_V4_SECOND_LIVE_20261228_RELEASE.json)
- SHA-256: `64abdcb94ad7a77b61233eadb9d557da14e3e33612a3e266146221cc4dd52d1a`
- Approval: Peter approved this release before launch.
- Plan and rule: [PLAN.md](../maintenance_tasks/20261228/v4_second_test/PLAN.md)
- Gates: [all six passed](MAINTENANCE_V4_SECOND_GATES_20261228/) on the first official run.

The model-facing and accounting files are byte-identical to the first v4 test. Only the task list,
campaign ceiling, decision rule, reporting and tests changed.

## Results

| Attempt | Outcome | Task checks | Regression | Calls | Input | Output | Total tokens | Cost | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M04 solo | Accepted | 3/3 | 38/38 | 14 | 48,187 | 1,759 | 49,946 | $0.1380365 | 71 |
| M02 solo | Submitted, rejected | 4/5 | 38/38 | 14 | 48,142 | 1,446 | 49,588 | $0.1347940 | 74 |
| M01 solo | STOP_TOKENS, not submitted | – | – | 15 | 50,511 | 1,324 | 51,835 | $0.1394950 | 68 |
| Total | 1/3 | | | 43 | 146,840 | 4,529 | 151,369 | $0.4123255 | 213 |

## Submitted but rejected: M02

One task check caught it: `test_malformed_settled_responses_return_inspectable_report`. Two of
its six malformed-response cases did not pass:

| Case | Result | What happened |
|---|---|---|
| `string_usage` | Failed | The client accepted a token count sent as text, and the campaign ran to completion. |
| `total_tokens` | Error | The client recorded the response as a completion, then the analyzer raised `INVALID_COMPLETION_RESPONSE` instead of returning an incomplete report. |

The patch changed only `analyze` in `distributed_pilot_v1.py`. It did not change
`BoundedClient.complete` in `pilot_v16.py`, which the task names and the model had read. The
public tests it ran passed, but they do not cover these cases, and it added no test for them.
The task explicitly mentions invalid token types; a missing total is covered only by its general
wording about missing usage.

## Not submitted: M01

M01 made its first edit on call 14 and a second on call 15. It had 8,165 tokens left and the next
call needed 8,584 reserved. The last two of its calls before editing re-read sections that had
been evicted from the 10,000-byte evidence store.

The unfinished patch was scored for information only. It failed two of five task checks (duplicate
IDs, and three invalid ID types) and passed all 38 regression tests. This does not change the
primary score. More tokens might have allowed completion, but this run cannot show that.

## The accepted repair: M04

[The patch](MAINTENANCE_V4_SECOND_LIVE_CAMPAIGN_20261228/M04_solo/changed_sources/evolutionary_lab/evidence.py)
makes `verify_ledger` raise `FileNotFoundError` for a missing file. An existing empty file is still
a valid zero-record chain. This changes what callers see, so review them before adopting it.

The model also added a test file, but the runner's test scope did not let it run that file. Run
separately after the campaign, both of its tests passed.

## All five known bugs under v4

| Bug | Result | Calls | Tokens | Cost |
|---|---|---:|---:|---:|
| M05 | Accepted | 9 | 22,587 | $0.0645990 |
| M03 | Accepted | 13 | 36,788 | $0.1010180 |
| M04 | Accepted | 14 | 49,946 | $0.1380365 |
| M02 | Submitted, rejected | 14 | 49,588 | $0.1347940 |
| M01 | Not submitted | 15 | 51,835 | $0.1394950 |

V4 accepted three of five for $0.5779425 in total. V3 accepted none in ten attempts for $1.0130459.
All paid maintenance pilots together (v2, v3 and v4) have cost about $1.87.

The three accepted repairs each needed one production file changed. M01 and M02 involve both the
client and the code that replays or analyzes its records. That pattern fits a small-fix limit, but
five related tasks cannot establish it.

The simulations before launch predicted M04 at 30,820 tokens and M01 stopping with no edits. M04
actually used 49,946, and M01 did make edits. They were a rough guide, not a forecast.

## Decision

V4 development stops here. No further v4 test is proposed. The M03, M04 and M05 repairs can be
reviewed for adoption as a separate piece of work.

## Integrity

All 43 provider responses match their settled charges by identity and amount, with none
unresolved. The 356-record journal's hash chain verifies, and all 68 bound source files are
unchanged. The API key does not appear in the runner package, gate, release or campaign files.
This release is consumed and must not be run again.

| File | SHA-256 |
|---|---|
| `events.jsonl` | `2bef0702ae86745a5b52baa4c22b8adab4c2fe810eed885937e465767dfcaa57` |
| `result.json` | `ac266a2fd638b07f6a8d98560ec8d754772a842b84ba58278648c22261fed3c9` |
