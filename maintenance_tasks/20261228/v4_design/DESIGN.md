# Maintenance runner v4 — offline design

Prepared 28 December 2026. Design only: no v4 runner exists yet, no paid call was made,
and nothing here authorizes one. V3 sources, releases and results are unchanged.

## Answer first

- **The reserve alone would have bought about 5–6 more calls** per attempt. The seven
  attempts that saw the target code had already made 93 calls after seeing it, without
  one edit. More calls of the same kind are therefore weak grounds for expecting a repair.
- **Memory alone would have saved more on solo, but not enough everywhere.** M05 solo
  would have learned everything it learned in 6 calls instead of 20. Four of ten attempts
  would then have had room for a minimal repair.
- **Both together** leave room in all six M03–M05 attempts. M01 and M02 remain doubtful:
  three of those four attempts never saw all the code they needed.

V4 therefore changes both. Room to repair is not proof of repair: the logs contain no edits.

## Method

`analyze_v3_logs.py` replays the 202 paid calls, changing one cause at a time.

- **Reserve only:** the same calls and forgetting, continued at that attempt's average
  cost, with the new token reserve. A zero reserve gives the best possible case.
- **Memory only:** v3's reserve, dropping calls that returned nothing new to that role and
  carrying all distinct evidence in the prompt. The extra prompt tokens are charged.
- **Room for a repair:** the known reference edits, plus one test and one finish.
- **Control:** with v3's own reserve, the method predicts zero extra calls for all ten.

## Evidence

"Seen" is the call at which one role had been shown all the code the reference fix changes.
"Used" and "left" are calls. The reserve column shows new reserve / zero reserve.

| Attempt | V3 calls | Seen | Calls after | Repair needs | Reserve only: extra | Memory only: used, left | Both: left |
|---|---:|---:|---:|---:|---:|---:|---:|
| M01 solo | 19 | never | – | 7 | 5 / 6 | 12, 0 | 5 |
| M01 team | 19 | 16 | 3 | 7 | 6 / 8 | 18, 0 | 3 |
| M02 solo | 19 | never | – | 7 | 5 / 7 | 9, 5 | 10 |
| M02 team | 20 | never | – | 7 | 6 / 7 | 18, 0 | 5 |
| M03 solo | 21 | 2 | 19 | 3 | 5 / 7 | 11, 3 | 8 |
| M03 team | 22 | 4 | 18 | 3 | 6 / 8 | 16, 4 | 9 |
| M04 solo | 20 | 11 | 9 | 3 | 5 / 7 | 7, 6 | 11 |
| M04 team | 21 | 8 | 13 | 3 | 6 / 7 | 16, 2 | 7 |
| M05 solo | 20 | 3 | 17 | 4 | 5 / 6 | 6, 10 | 16 |
| M05 team | 21 | 7 | 14 | 4 | 6 / 7 | 16, 3 | 9 |

**Reserve.** V3 set aside about seven times the prompt tokens actually used, plus 4,096
output tokens; the largest reply was 380. Even a zero reserve adds only 6–8 calls.

**Memory.** Only 123 of 202 calls returned anything new to that role. Solo M05 read the same
file seven times. The model never used the optional note action.

**V2 as a cross-check.** V2 kept full history but had the same kind of reserve. Three of its
ten attempts edited code, and M05 solo finished in 8 calls; the other nine were stopped by
the reserve. This fits the view that each version left one problem in place. It is not a
clean comparison, because v2 also allowed much larger reads.

## What the logs cannot settle

- **What the model would do next.** The replay assumes it would look up the same things.
- **A possible third cause: reluctance to edit.** In 38 requests, all the reference-fix code
  was on screen and the model still did not edit. It often went to check callers, which
  pushed the code out of view again. That fits lost memory, but also fits a model that keeps
  looking. If v4 fails with its evidence intact, this becomes the leading explanation.
- **Other valid fixes** may need different code from the reference fix.

## Design

### 1. Evidence that stays

- Keep one evidence store per role: file ranges already read, merged so no byte appears
  twice, with search results and completed queries.
- Include the store in every request, up to 10,000 encoded bytes. Evict the least recently
  used range first, but always list its path and range in an index.
- Raise the request cap from 16,000 to 20,000 bytes. The largest replayed request that kept
  everything was 18,239 bytes, before the new plan field.
- After an edit, discard stored text for that file and insert the new text around the edit.
- If a lookup is already fully in the store, return a short "already shown" notice. It still
  counts as a call. Evicted text is always served again.
- Replace the optional note with a `plan` field of up to 300 bytes on every action, shown on
  the next turn. A missing plan is blank, not an error.

### 2. A token reserve based on measurements

- Reserve `request bytes / 3 + 2,048` tokens, and lower maximum output to 2,048.
- None of the 202 v3 calls would have exceeded this. The highest prompt rate was 0.211
  tokens per byte, against 0.333 reserved. The largest reply in v2 or v3 was 502 tokens.
- This is an estimate, not a guarantee. If a call exceeds it, settle the known charge and
  stop the attempt if it is over 60,000. A small token overshoot is possible.
- **The dollar guard does not loosen.** It keeps v3's byte-based worst case for the prompt,
  the full output maximum and the hard $0.30 limit. Unknown charges still halt the campaign.

### 3. Small supporting changes

- Show tokens used, tokens left and roughly how many calls remain on every turn.
- Report token, dollar, size, call and time stops with different messages.
- If a reply contains several valid actions, run the first and say the rest were ignored.
  All six rejected v3 replies had extra content after the first object.

Model, reasoning effort, tasks, checks, isolation, read size and the limits of $0.30, 60,000
tokens, 40 calls, 60 actions and 900 seconds stay the same. There is no forced edit deadline,
since that could produce edits made only to satisfy the runner. V4 is solo only at first.

## Offline gates

All must pass before a release is prepared. No gate may use the paid API.

1. **Money and isolation:** the v3 accounting, isolation and approval checks pass for v4.
2. **Store:** no duplicate bytes, correct eviction and index, no stale text after edits.
3. **Reserve:** replay all v2 and v3 receipts, and simulate a call that exceeds the estimate.
4. **Forgetful simulated model:** it chooses only from what is in its current prompt, and looks
   up whatever is missing. It knows the fixes, so it tests the runner, not repair skill.
5. **Two-by-two check:** run that model with old and new memory, and old and new reserve, on
   M03, M04 and M05 solo. Old/old must fail as v3 did, or the simulation is not a valid test.
   New/new must submit passing repairs on all three.
6. **Bad behavior:** repeated searches, several actions in one reply, oversized reads and
   failed edits all end with the correct stop message.

## First paid test

One release, solo only, at most **two attempts and $0.60**, needing its own approval.

1. **M05 solo.** V2 already solved it, so it is the fairest minimum test.
2. **M03 solo,** only if M05 is accepted. V2 made a partial edit; no version has solved it.

Two attempts can show whether v4 lets a model finish. They cannot show which change helped
(that is what the replay and gate 5 are for), estimate a success rate, or compare solo and team.

## Stopping rule, fixed in advance

Peter accepted this rule on 28 December 2026, before any v4 code was written.

"Accepted" means submitted and passing every task check and all 38 regression tests.

| Result | Decision |
|---|---|
| Any offline gate still fails after one round of fixes | Stop. No paid test. |
| M05 not accepted | Stop. Do not run M03. |
| M05 accepted, M03 not submitted | Stop. |
| M05 accepted, M03 submitted | The runner works. One larger test may be proposed. |

M03 needs only a submission because the question is whether the runner lets the model finish.
A submitted but rejected fix is reported as a failed repair, not a success.

- **Stop means no v5:** no new prompt, limits, model, task swap or retry for this runner.
- **No excuses:** token, dollar, size, call and time stops, invalid replies and repeated
  searching all count as failures.
- **One exception:** a provider outage, a failed price check or a local crash before the
  attempt ends voids it. One replacement is allowed, with new approval. A second void means stop.
- An unfinished passing patch is reported separately and does not change the decision.

The rule accepts that one unlucky attempt could end a sound runner. That is deliberate: v2 and
v3 cost $1.30 in total for one accepted repair, and v2 already passed M05. After a stop, the
alternative is an established coding agent run on the same workspaces and checks, which would
be a separate decision.

## Reproduce

```sh
python3 -B maintenance_tasks/20261228/v4_design/analyze_v3_logs.py --output /tmp/v4-counterfactuals.json
```

Full figures: [counterfactuals.json](counterfactuals.json).
