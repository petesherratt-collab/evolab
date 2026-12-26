# Long run v2: rejection feedback

**Status:** APPROVED by Peter on 2026-12-18. Frozen at the code fingerprints below.
No generation has run and no budget has been spent.

## Question

When a local model's proposal is rejected, does telling it why on the next
attempt reduce invalid proposals and improve the search, compared with the
same model given no feedback?

A result can answer no on either part.

## Why this, and why now

In all four v1 model runs, invalid proposals were the largest single loss:
78%, 88% and 37% of attempts in the three cloud runs, and 91% on the ProDesk.
The v1 proposer is stateless. It never learns that a proposal broke a rule.
Feedback on rejection is the smallest step from a stateless proposer towards
an agent loop, so it measures what one step of feedback adds.

## Arms

Both arms use the v1 design unchanged except for feedback: gemma3:4b build
`68ceab7e468a`, temperature 0.8, population 24, 4 elites, 400 generations,
360 bars, at most 5 attempts per place.

| Arm | Proposer | Runs |
|---|---|---|
| A: no feedback | v1 proposer as run on 2026-12-15 | 2 per seed |
| B: feedback | v1 proposer plus one feedback block (below) | 2 per seed |
| Operators | existing mutate/crossover results | reused; deterministic and reproduced exactly on two machines |

Seeds: 20260927, 20261215, 20261216 (the v1 markets).

## The feedback block

After a rejected attempt, the next call for the same place adds:

```
Your previous proposal was rejected: {rejected JSON}
Reason: {plain rule}
```

Each rejection code maps to one fixed sentence, for example
`MAX_POSITION_OUT_OF_RANGE` → "max_position_bps must be between 0 and 10000".
Feedback covers grammar and admission rejections only. It never mentions
validation or test results. The model still sees training fitness only.

Feedback is about the immediately preceding attempt only. A repeat of a
strategy already in the generation is not a rule break, so the next attempt
after a repeat gets no feedback. Accepting a proposal clears it. When the
reply was not valid JSON, the feedback quotes the reply itself (whitespace
collapsed, at most 300 characters).

The sentence for each code is fixed in the code (`FEEDBACK_SENTENCES`) and
written into every run header. A run refuses to continue if the sentences
change. Unknown codes get a fixed fallback sentence.

## Replicates

The v1 proposer seeds every model call from the run seed and the generation.
Two runs with the same settings would send identical requests. v2 adds a
`replicate` number that changes the proposal stream only. The market, the
initial population and every deterministic step stay the same.

With feedback off and replicate 0, the v2 code sends the model exactly the
same requests as the v1 code. This was checked on 123 requests, rejections
included, and is pinned by a test.

## Reusing the v1 cloud runs

The three v1 cloud runs count as arm A, replicate 0, **only if** both hold:

1. `ollama list` on the new pod shows gemma3:4b ID `68ceab7e468a`.
2. The pod uses the same card type (RTX PRO 4500).

If either fails, arm A is run fresh in full (2 per seed) on the new card and
build, and the v1 runs are kept as background only.

## Measures

Primary, decided now:

1. **Invalid rate:** invalid attempts ÷ all attempts, per run.
2. **Final training fitness:** best training fitness at generation 399.

Secondary: unfilled places, new strategies per 100 generations, model calls
and GPU hours per run, and the champion's validation and test results
(evaluated once, in the final record) with their trade counts.

## Decision rules (frozen before any generation)

- **Feedback fixes rule-following** if arm B's invalid rate is below arm A's
  in every seed, and the pooled rate falls by at least half.
- **Feedback helps the search** if, in at least 2 of 3 seeds, arm B's mean
  final training fitness beats arm A's, and B's mean test return is no worse
  than A's.
- **Kill result:** if the pooled invalid rate falls by less than a quarter,
  one step of feedback does not fix rule-following for this model. Stop this
  line. The next step is then a richer grammar or a larger model, not more
  feedback.

With two runs per cell these are directional readings, not statistical
tests. State them that way in the results.

## Outcome table

| Result | What it means | What changes in EvoLab |
|---|---|---|
| Invalid rate halves, fitness improves | Feedback fixes the main loss and turns exploration into results | Feedback becomes the default proposer; then the 12B/27B ladder runs with it |
| Invalid rate halves, fitness unchanged | Rule-following was not what held the model back | Stop tuning the proposer; move to a richer grammar |
| Invalid rate falls by less than a quarter | One step of feedback does not help a 4B model | Kill this line; try a larger model or a constrained output format |
| Invalid rate falls, fitness gets worse | Feedback makes the model cautious or narrow | Record it; compare unfilled places and new-strategy counts before deciding |
| Runs fail or stop early | No reading | Fix the cause and rerun; spend counts against the same ceiling |

Every row changes what EvoLab does next. No outcome is unreadable.

## Budget

- Pilot: arm B, 3 generations, one seed, to check the prompt and the code.
  Excluded from results.
- Full runs: 6 (arm B) + 3 (arm A replicate 1) = 9 runs if the v1 runs are
  reused; 12 if not.
- Expected: about 2–4 GPU hours per run at $0.73 an hour, so $15–35.
- **Hard ceiling: $40 of RunPod spend, 50 GPU hours.** Stop at either.
- The pod stops itself after the last run (`runpodctl stop pod $RUNPOD_POD_ID`).

## Bounds on the claim

Any result covers one 4B model build, one five-field strategy grammar, three
synthetic markets, population 24 and 400 generations at temperature 0.8. It
says nothing about other models, other grammars or real markets.

## How the runs are made

`bash run_v2.sh reuse` (9 runs) or `bash run_v2.sh full` (12 runs). The script:

- refuses `reuse` unless the gemma3:4b build is `68ceab7e468a`;
- runs round 1 (arm B replicate 0 on every seed, plus arm A replicate 0 in
  `full`), then round 2 (replicate 1 of both arms on every seed), so a
  budget stop leaves complete rounds;
- names outputs `runs/v2-{A|B}-r{replicate}-seed{seed}.jsonl`;
- skips finished runs and continues an unfinished one after a restart;
- will not start a run once the v2 ledgers record 50 GPU hours;
- stops the pod at the end.

## Frozen code

| File | SHA-256 |
|---|---|
| `evolutionary_lab/long_run.py` | `1257778d68518dd73aa429f7a35b7dd77acc06378bfa8f35886ec1e4ee420154` |
| `tests/test_long_run.py` | `0a817c2474e1deaf2d172c10382a7b47ab95fc29bea7bfac300b7f1610e4c01f` |
| `run_v2.sh` | `2a4c5702881df4b6aa6387f838ae504fc299aa0db833b310a5d7275510067373` |

All 17 long-run tests and the full EvoLab suite pass at these fingerprints.
Each run header also records the SHA-256 of `long_run.py`, so every ledger
can be checked against this table.

Approval, code and freeze are done. The pilot comes next.


## Amendment 1 (2026-12-22): two script copies ran at once

**Written and approved before any v2 outcome was examined.**

### What happened

On 2026-12-20 two copies of `run_v2.sh` started a few minutes apart on the
same pod and wrote into the same ledgers. Each copy kept its own hash chain.
The second copy loaded each ledger partway through and continued it, as a
restart would. Every record still passes its own hash check, but each file
holds two interleaved chains, so the file as a whole fails verification. The
double-counted generation times reached the 50-hour ceiling, so the script
correctly refused to start run 8 and stopped the pod. Runs B-r1 and A-r1 on
seed 20261216 never started.

### Selection rule

For each of the 7 affected files, the chains are separated by following
each record's `previous_hash` link. No record is changed. The run used for
results is **the complete chain (400 generations and a final record) whose
first record after the shared start appears earliest in the file**. In six
files that is the chain that created the file. In `v2-A-r1-seed20261215`, the
chain that created the file stopped at generation 171, so the other, complete
chain is used. The second chains are not extra replicates: they share their
start with the chosen chains.

The extracted chains are written as ledgers under the original file names and
pass the normal ledger check. The damaged originals are kept unchanged in
`runs/incident/`. The extraction script is `incident/split_chains.py`.

### Measures affected

The two copies shared the GPU, so generation times and GPU hours for the 7
affected runs do not measure anything. GPU hours are dropped as a measure for
all v2 runs. Ollama answered one request at a time, so proposals, rejections
and fitness are unaffected. Model calls per run are still reported.

### Changes to the code

`run_v2.sh` now takes a lock (`runs/.run_v2.lock`) and exits if another copy
is already running. Nothing else changes. `long_run.py` is unchanged.

| File | SHA-256 |
|---|---|
| `run_v2.sh` (amended) | `0e22e28853087665c035a6f8abfe2922210042ac8729cf22acd0b75cb26d810c` |
| `evolutionary_lab/long_run.py` (unchanged) | `1257778d68518dd73aa429f7a35b7dd77acc06378bfa8f35886ec1e4ee420154` |
| `incident/split_chains.py` | `4fbe31a9671180452f79d683f4ebc1f8cd78809c046e5f682478c0c4b7c4cb09` |

### Budget

The 50-hour ceiling counts the extracted ledgers only. The $40 spending
ceiling still applies to actual RunPod spend.

## Amendment 2 (2026-12-22): fallback if the last two runs cannot be made

**Written and approved before any v2 outcome was examined.**

No RTX PRO 4500 has been available since the pod stopped. The last two runs
(B-r1 and A-r1 on seed 20261216) are made only on that card type, with model
build `68ceab7e468a`, as planned.

If both are not complete by **23:59 UK time on Sunday 2026-12-27**, v2 is
scored on the complete runs available at that time. Any run not complete by
then is left out. With the two runs missing, that is:

- arm B: 5 runs (replicate 0 on all three seeds; replicate 1 on 20260927 and
  20261215);
- arm A: 5 runs (the v1 cloud runs as replicate 0 on all three seeds;
  replicate 1 on 20260927 and 20261215).

The decision rules apply unchanged, using each seed's mean over the runs
available. Seed 20261216 then rests on one run per arm, and the result is
labelled **incomplete**.

If the missing runs are completed later, v2 is scored again with all 9 runs
and both scorings are reported side by side. Neither scoring replaces the
other.
