# Maintenance v3 paid pilot — 28 December 2026

**Official result: solo 0/5 accepted; team 0/5 accepted.** All ten attempts ran.
Each stopped at the token allowance without editing code or submitting a repair.
The run made 202 model calls costing **$1.0130459**, below the $3.00 ceiling.

This does not show whether solo or team is better: neither reached the repair stage.
It is a descriptive engineering pilot on five related, public, previously seen tasks,
with no significance or superiority claim.

## Release

The 10 December release expired unused on 17 December. A 20 December refresh, on
`codex/maintenance-v3-refresh-20261220`, expired on 27 December. The release used here
differs from the 10 December release only in preparation time, expiry and output path.
Protocol, tasks, model, limits, order and frozen sources are unchanged.

- Release: [MAINTENANCE_V3_LIVE_20261228_RELEASE.json](MAINTENANCE_V3_LIVE_20261228_RELEASE.json)
- SHA-256: `90cd90b72e1ff7f1e46c2e94b97b569aa480082e5f2b36a9b749989f73ec28ef`
- Approval: Peter approved this exact digest before launch.

The ten workspaces were missing from `/tmp` and were rebuilt with the existing setup
script. Their manifest is byte-identical to the original. Before launch, all eight
launcher checks and the complete ten-attempt simulation passed. That validation output
was temporary and is not retained in the repository.

## Outcomes

All ten attempts have the same outcome: resource stop, no edits, no submission.
"Next" is the reservation that was refused; every "Total" exceeds 60,000 tokens.

| Attempt | Calls | Input | Output | Used | Next | Total | Cost | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M01 solo | 19 | 43,409 | 746 | 44,155 | 17,233 | 61,388 | $0.1079332 | 56 |
| M01 team | 19 | 41,074 | 831 | 41,905 | 19,177 | 61,082 | $0.0858865 | 61 |
| M02 team | 20 | 41,867 | 1,180 | 43,047 | 18,760 | 61,807 | $0.0919767 | 63 |
| M02 solo | 19 | 42,261 | 891 | 43,152 | 16,993 | 60,145 | $0.1065996 | 55 |
| M03 solo | 21 | 43,429 | 1,526 | 44,955 | 16,615 | 61,570 | $0.1162674 | 82 |
| M03 team | 22 | 42,925 | 869 | 43,794 | 17,904 | 61,698 | $0.0933495 | 59 |
| M04 team | 21 | 43,029 | 762 | 43,791 | 16,562 | 60,353 | $0.0914586 | 57 |
| M04 solo | 20 | 43,028 | 749 | 43,777 | 18,428 | 62,205 | $0.1069564 | 54 |
| M05 solo | 20 | 43,094 | 1,704 | 44,798 | 18,550 | 63,348 | $0.1171442 | 86 |
| M05 team | 21 | 42,469 | 1,214 | 43,683 | 18,657 | 62,340 | $0.0954738 | 72 |

| Condition | Calls | Input | Output | Billed tokens | Cost | Accepted |
|---|---:|---:|---:|---:|---:|---:|
| Solo | 99 | 215,221 | 5,616 | 220,837 | $0.5549008 | 0/5 |
| Team | 103 | 211,364 | 4,856 | 216,220 | $0.4581451 | 0/5 |
| Total | 202 | 426,585 | 10,472 | 437,057 | $1.0130459 | 0/10 |

Cost per accepted repair is undefined for both conditions. No acceptance or regression
tests were run on repairs because nothing was submitted. The predeclared secondary
diagnostic labelled all ten attempts `no_edits`, so it found no useful unfinished work.

## Why every attempt stopped

The runner reported `CONTEXT_CANNOT_FIT_WITH_REQUIRED_EVIDENCE`. That one message covers
the request-size, token and dollar limits. After the run, the refused request was
reconstructed from the journal for each attempt using the frozen context and quote code.
All ten stops were reproduced. In every case the request-size and dollar limits still
fitted, and **only the 60,000-token limit was exceeded**. The reservation is conservative:
one token per request byte, plus 4,096 for framing and 4,096 for output.

## What the model did

| Action | Count |
|---|---:|
| Search | 96 |
| Read | 94 |
| Message | 4 |
| List | 2 |
| Edit, test, note or finish | 0 |

- Six further responses were charged but rejected as invalid JSON actions: one solo, five team.
- 87 of the 196 valid actions exactly repeated an earlier action in the same attempt.
  Team repeats can come from different roles, which have separate contexts.
- Older turns had been removed from context in 142 of the 202 calls. The largest request
  was 13,282 bytes, against a 16,000-byte limit.
- All four messages were in M05 team.

The likely explanation is that the model lost earlier findings when old turns were
removed, did not use the note action to keep them, and looked them up again. This is an
inference, not a tested cause. M01 had few exact repeats (one solo, three team) but also
never reached an edit, so repetition alone does not explain every attempt.

The offline validation could not reveal this. Its scripted trajectories already knew the
fixes, so it tested the runner's controls rather than whether a model could finish.

## Comparison with v2

The v2 pilot accepted solo 1/5 and team 0/5 for $0.2857655. V3 accepted none for
$1.0130459. V3 used more of its token allowance but produced no edits. The runners differ
and there is one attempt per cell, so this is descriptive only and the runs are not pooled.

## Integrity

- All 202 provider responses have unique receipts that match the settled charges by
  identity and amount. No charge is unresolved.
- The 1,636-record journal's hash chain verifies, and the frozen sources are unchanged.
- The retained results matched the `/tmp` originals when copied. The empty
  `campaign.lock` file is excluded by the repository's ignore rules.

| File | SHA-256 |
|---|---|
| `events.jsonl` | `6e0a1c4693517ece26db7f87ca208581b938c03ff1e50c175778b8264921dcb4` |
| `result.json` | `a68ccb73dcf1b02d52c40414eef0e7dfeccd0db407bb5e52f4aec44dc3becaff` |

## Recommendation

This release is consumed and must not be run again. Do not spend more on v3. Build a
separately bound v4 runner and test it offline first:

1. Automatically keep a compact record of what each role has searched and read.
2. Show the remaining allowance and prompt the model to edit and submit in time.
3. Report token, dollar and request-size stops with different messages.
4. Validate with a simulated model that forgets, repeats itself and sends invalid actions.

A later paid check should start with one or two attempts and needs its own approval.

## Artifacts

- [Campaign result](MAINTENANCE_V3_LIVE_CAMPAIGN_20261228/result.json)
- [Campaign journal](MAINTENANCE_V3_LIVE_CAMPAIGN_20261228/events.jsonl)
- [Protocol](../maintenance_tasks/20261210/v3_pilot/PROTOCOL.md)
- [Original release report](MAINTENANCE_V3_LIVE_20261210_REPORT.md)
