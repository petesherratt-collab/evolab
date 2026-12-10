# Repair context and evidence tools revised — 10 December 2026

A separate v3 runner now bounds role histories and supplies file discovery tools.
**No paid model calls were made; actual spend was $0.** The previous paid pilot,
its official score, diagnostic scores and saved patches remain unchanged.

## What changed

The new tools list available source files, search literal text and return precise
byte offsets, and read small continuable chunks. This replaces repeated broad
16000-byte reads and guessed paths. Read chunks default to 1600 bytes and cannot
exceed 1800; UTF-8 boundaries, source scope and symlink restrictions are checked.

Each role retains its task/contract, a small private working note, newly addressed
messages and at most two recent tool turns. Older complete turns are removed with
an explicit omission count. The latest tool evidence cannot be silently dropped.
Large old edit actions are excerpted with a hash; full responses, actions and test
output remain in the journal. Team notes are private, and messages have explicit
size/inbox limits. Notes consume normal model calls/actions rather than free work.

Context selection measures the exact serialized provider request. It must fit a
16000-byte ceiling and the remaining token/dollar allowance. Under pressure it can
discard an older complete turn, but cannot discard pinned instructions, the note,
new messages or the latest result to force a request through.

**The accounting, provider quote and isolation implementations are byte-identical
to v2.** No cheaper tokenizer assumption or larger budget was introduced. The
shared attempt limits remain $0.30, 60000 billed tokens, 40 calls, 60 actions and
900 seconds; the campaign ceiling remains $3. A request reserves at most 24192
tokens under the byte ceiling, including the unchanged framing/output allowances.

## Offline evidence

Eleven unit checks passed: pagination, exact search offsets, UTF-8 continuation,
path/symlink limits, bounded reads, eviction under budget pressure, retention of
required evidence, private notes/messages, large-action digests, role permissions,
and fail-closed receipt/budget behavior. The offline engine also rejects transports
that are not explicitly marked offline. There is no paid launch CLI in this version.

Six scripted workflows completed all their actions, submitted, and passed the
frozen acceptance suite plus all 38 public regression tests:

| Scripted case | Calls | Simulated billed tokens | Largest request, bytes | Passed final checks |
|---|---:|---:|---:|---|
| M01 solo, normal usage scenario | 10 | 30,474 | 11,044 | Yes |
| M01 team, normal usage scenario | 12 | 34,941 | 11,854 | Yes |
| M04 solo, normal usage scenario | 7 | 18,253 | 10,392 | Yes |
| M04 team, normal usage scenario | 6 | 14,668 | 10,016 | Yes |
| M04 solo, high usage scenario | 7 | 34,218 | 10,392 | Yes |
| M04 team, high usage scenario | 6 | 27,373 | 10,016 | Yes |

There were no action errors or unresolved simulated reservations. The unchanged
M04 negative control was still rejected, with its public regression tests passing.
The six positive controls plus that negative control produced 266 passing final
regression-test executions; these repeats are not independent experimental samples.

These scripts exercise listing, searching, reading, private notes, source edits,
team messages, real isolated public tests, explicit submission and final scoring.
They use known evaluator reference corrections in extra disposable copies. They
are **not LLM repairs or evidence of solo/team performance**. Normal prompt usage
is simulated as ceil(serialized request bytes/4)+256; the stress scenarios use
bytes/2+256. Output usage is ceil(scripted action bytes/3)+32. Actual model usage,
reasoning, exploration choices and success remain untested for v3.

This addresses the earlier smoke-test gap: the new calibration tests complete
repair trajectories rather than only submitting unchanged code. It establishes
feasibility for these declared scenarios, not a guarantee that every real attempt
will fit. M02, M03 and M05 do not yet have full scripted v3 repair trajectories.

## State and next decision

Ten fresh paired snapshots have been prepared from the same original commit.
All remain pristine; calibration edits occurred only in separate temporary copies.
The historical artifact freezes verify unchanged. No candidate repair was applied
to production and no result was rescored.

V3 trades unlimited conversational history for bounded recent evidence and an
explicit note. A real model could omit an important fact from its note or need
additional rereads. That tradeoff must be part of the next frozen protocol, not
hidden as an implementation detail. Explicit submission remains required; the
previous team's unfinished M05 patch is not retroactively counted as submitted.

The next step is to review/freeze a revised bounded development pilot using these
tools and context rules. It must use fresh contexts/snapshots, retain an explicit
dollar ceiling, and be labelled as a new experiment. No paid rerun is automatic.

## Artifacts

- [Implementation and reproduction](../maintenance_tasks/20261210/runner_v3/README.md)
- [Revised role prompt](../maintenance_tasks/20261210/runner_v3/PROMPT.txt)
- [Calibration summary and exact source hashes](MAINTENANCE_CONTEXT_V3_VALIDATION_20261210/validation.json)
- [Unit-check log](MAINTENANCE_CONTEXT_V3_VALIDATION_20261210/unit_tests.txt)
- [Unchanged-code negative control](MAINTENANCE_CONTEXT_V3_VALIDATION_20261210/negative_control.json)
- [Fresh workspace provenance](MAINTENANCE_CONTEXT_V3_WORKSPACES_20261210.json)
- [Artifact hashes](MAINTENANCE_CONTEXT_V3_FREEZE_20261210.json)
