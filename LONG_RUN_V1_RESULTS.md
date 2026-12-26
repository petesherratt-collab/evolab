# Long run v1: results

**Status:** final. Covers the four 400-generation runs with gemma3:4b as
proposer, the mutate/crossover operator arms and the grid ceilings, made
2026-12-13 to 2026-12-18. Plan: `LONG_RUN_V1_PLAN.md` (ProDesk copy, with its
pilot findings and cloud replication sections).

## Summary

Gemma 3 4B did not reliably beat the mutate/crossover operators. On training
fitness, the quantity selection optimises, the operators ended higher in 3 of
4 runs. The model explored far more widely: 2,605 to 5,510 distinct strategies
against 194 to 568. But most of its proposals broke the strategy rules (37% to
91% of attempts), and its champions rarely traded outside the training period.

## What ran

| Run | Machine | Model build | Seed | Generations | Wall time |
|---|---|---|---|---|---|
| ProDesk 4B | HP ProDesk 400 G2.5, CPU only | `a2af6cc3eb7f` | 20260927 | 400 | 109.8 h |
| Cloud 4B ×3 | RunPod RTX PRO 4500 | `68ceab7e468a` | 20260927, 20261215, 20261216 | 400 each | 9.1 h in total |
| Operators ×3 | ProDesk and pod CPU | none | the same three seeds | 400 each | under a minute each |
| Grid ×3 | ProDesk and pod CPU | none | the same three seeds | 42,768 strategies each | 8 minutes each |

All arms: population 24, 4 elites, 360 bars, temperature 0.8 for the model,
at most 5 attempts per place. Pilots are excluded (see the plan's pilot
findings and the cloud pilot `cloud-pilot-a4500.jsonl`).

## Results

| Run | Seed | Training: 4B | Operators | Grid best | Test: 4B | Operators | Validation trades: 4B / operators | Distinct strategies: 4B / operators | Invalid attempts | Places unfilled |
|---|---|---|---|---|---|---|---|---|---|---|
| ProDesk | 20260927 | 0.0156 | **0.0301** | 0.0658 | −0.0128 | −0.0223 | 5 / 3 | 2,605 / 251 | 91.1% | 59.2% |
| Cloud | 20260927 | 0.0039 | **0.0301** | 0.0658 | −0.0052 | −0.0223 | 0 / 3 | 4,811 / 251 | 78.4% | 23.3% |
| Cloud | 20261215 | −0.0215 | **0.0072** | −0.0088 | +0.0099 | +0.0479 | 0 / 2 | 3,287 / 568 | 88.0% | 46.1% |
| Cloud | 20261216 | **0.0168** | −0.0156 | −0.0019 | 0.0000 | −0.0004 | 0 / 3 | 5,510 / 194 | 36.9% | 3.2% |

Training is best training fitness at generation 399. Test is the champion's
net return on the test split, evaluated once. Places unfilled are out of 7,980
(399 generations × 20 places).

## Reading against the plan

The plan named two readings per run:

- **Model helps:** better training fitness than the operators, with no worse
  test return. Met on seed 20261216 only.
- **Model adds nothing:** training fitness and test return no better than the
  operators'. Met on seed 20261215 only.

Both seed-20260927 runs meet neither: training fitness was worse than the
operators', but test return was better. The tally is **1 helps, 1 adds
nothing, 2 mixed**. An earlier informal summary in chat counted the mixed runs
as "adds nothing"; this strict reading replaces it.

## Other findings (observed)

1. **The operators stall; the model keeps moving.** The operators' last
   improvement came at generations 11, 41 and 7, and they produced no new
   strategy in their final 100 generations. The model's last improvements came
   at generations 383 (ProDesk), 294, 198 and 279.
2. **Rule breaking is the largest loss.** Pooled over the three cloud runs,
   76.3% of attempts were invalid. The main reason differs by run:
   `MAX_POSITION_OUT_OF_RANGE` (28,135 on the ProDesk; 29,595 on seed
   20261215), a mix of slow window too long, position cap and fast window too
   small (seed 20260927, cloud), and `SLOW_WINDOW_MUST_EXCEED_FAST_WINDOW`
   (2,960 on seed 20261216).
3. **The model can run dry.** New strategies per 100 generations, first
   against last: ProDesk 1,264 → 500; cloud 20260927 1,286 → 910; 20261215
   1,606 → 281; 20261216 1,652 → 1,247. Unfilled places rose on three of the
   four runs (ProDesk 625 → 1,297; 20261215 321 → 1,300).
4. **Cloud champions did not trade out of sample.** All three made no trades
   in validation and 0 or 1 in test, so their small test returns come from
   not trading. The ProDesk champion made 5 and 3. Operator champions made 2
   to 3 in validation and 2 to 4 in test.
5. **Training gains did not carry to validation.** On seeds 20261215 and
   20261216 the starting champion had validation returns of +0.0060 and
   +0.0195. Every final champion on those seeds, in both arms, had a lower
   validation return, while training fitness rose.
6. **The grid is not a ceiling for the whole space.** It covers the random
   generator's ranges only. On seed 20261215 the operators beat it, and on
   seed 20261216 the model beat it, both with champions outside those ranges.
7. **The same seed gave different model results.** ProDesk and cloud on seed
   20260927 reached 0.0156 and 0.0039. Model build and hardware both differ
   between them, so the cause cannot be separated.
8. **Deterministic arms reproduce exactly.** The seed-20260927 operator arm
   gave identical results on two machines (0.03006 training, −0.0223 test),
   and the grid gave the same answer each time it ran.
9. **Time.** The same 400 generations took 109.8 hours on the ProDesk CPU and
   3.4 hours on the cloud GPU.

## Interpretation

*Interpretation:* a stateless 4B proposer explores much more than the
operators but turns little of that into better training fitness, mainly
because most of its attempts break the grammar. The cloud champions' habit
of not trading out of sample suggests the fitness function rewards high entry
thresholds that fit the training period and then rarely trigger. v2 tests the
first point directly by telling the model why a proposal was rejected.

## Deviations from the plan

- The proposer was changed from gemma3:1b to gemma3:4b after the pilots,
  because 1B repeated itself on 79% to 90% of attempts. This was recorded in
  the plan before the main run started.
- The cloud replication was added on 2026-12-15, after the ProDesk run had
  begun, and recorded in the plan before the cloud runs started.
- The two machines used different builds of gemma3:4b, because Ollama updated
  the tag between downloads. Both are recorded in the ledger headers.
- On 2026-12-13 the ProDesk ran short of memory while other programs were
  open. They were closed. The run did not pause and its ledger verifies.

## Limits

One five-field strategy grammar, three synthetic markets, one model run per
seed per machine, one model family and size. Nothing here bears on real
markets, other grammars or other models.

## Evidence

| File | Contents |
|---|---|
| `runs/long-ollama-4b.jsonl` | ProDesk model run |
| `runs/cloud-4b-seed{20260927,20261215,20261216}.jsonl` | cloud model runs |
| `runs/long-random.jsonl`, `runs/random-seed{20261215,20261216}.jsonl` | operator arms |
| `runs/grid-ceiling.jsonl`, `runs/grid-seed{20261215,20261216}.jsonl` | grid ceilings |

Every ledger is hash-chained. All the model runs, both pod operator arms and
both pod grids pass `verify_ledger`. The ProDesk operator arm and grid for seed
20260927 were checked by reproducing them exactly on a second machine, and
those reproductions pass too; the ProDesk files themselves were not checked.

## Addendum (2026-12-26)

The tables above use one operator run per seed. `OPERATOR_SPREAD_RESULTS.md`
gives 21 per seed. On seed 20260927 the run used here was the worst of the 21
on training fitness (0.0301, against a median of 0.0602), so the gap to the
model there was understated. Which arm ended higher does not change on any
seed.
