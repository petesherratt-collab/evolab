# Long-run line: closing summary

**Status:** CLOSED by Peter on 2026-12-28. Reopening conditions are below.

## Question

Can a small local model, proposing strategies that deterministic code checks,
scores and selects, beat simple mutate/crossover operators in a long run?

## Answer

**Not reliably, on this grammar.** Gemma 3 4B did better on one market of three
and worse or no better on the other two. None of its 12 cloud runs beat all 21
operator runs on test return. Adding random newcomers to the operators, with no
model, met its frozen test on 12 new markets.

## What was run

| Stage | Dates | Main result |
|---|---|---|
| Pilots | 13 Dec | Gemma 3 1B repeated itself on 79% to 90% of attempts; replaced by 4B |
| v1: 4B against operators | 13–18 Dec | 1 helps, 1 adds nothing, 2 mixed; 37% to 91% of attempts invalid |
| v2: telling the model why it was rejected | 20–25 Dec | Invalid rate 75.3% → 40.5%, short of the frozen half; search not improved under the rule |
| Operator spread | 26 Dec | Neither model arm separated from 21 operator runs per seed; direction depends on the market |
| Random newcomers | 26 Dec | Help on new markets (training p = 0.035, test p = 0.008); 16 of 21 escape where the model had |

## What was learned

1. **Check the baseline's own spread first.** The single operator run used on
   seed 20260927 turned out to be the worst of 21 and flattered the model.
2. **Try the cheap non-model explanation before a bigger model.** Random
   newcomers did the job a model was being considered for.
3. **Feedback fixed limits on one number, not a relation between two.**
   Position-cap errors fell from 32.1% to 4.6% of attempts. Window-order errors
   went from 26.0% to 27.6%.
4. **Exploring more is not finding more.** The model tried many times more
   distinct strategies than the operators, usually without a better result.
5. **Better training fitness from the model did not carry to test.**

## Mistakes and repairs

- Two copies of the v2 script ran at once. Seven ledgers were repaired from
  their hash chains by a rule fixed before outcomes were seen, and the script
  now takes a lock.
- The v2 outcome table left a gap between a quarter and a half, where the
  result landed.
- The spread plan said "not separated" would mean luck. The data showed a
  market-dependent effect instead.

## Cost

About 110 hours on the ProDesk for the v1 model run, and a few hours for the
CPU-only work. RunPod: roughly $30 to $35, estimated from hours and balances,
not from billing records.

## Bounds

One five-field grammar, synthetic markets, one model family at 1B and 4B, two
model runs per arm and seed in the cloud. Nothing here says that larger models,
other models or richer grammars would fail, and nothing bears on real markets.

## Conditions for reopening

A successor should meet all of these:

1. A richer grammar, such as small rule sets, where proposals have structure a
   model could use. Changing only the model size is not enough.
2. Operators plus newcomers as the baseline, with its spread measured first.
3. New seeds, several model runs per seed, and rules frozen before any run.
4. An outcome table that covers every possible result.
5. A comparison at equal compute as well as equal generations.

## Records

`LONG_RUN_V1_PLAN.md`, `LONG_RUN_V1_RESULTS.md`, `LONG_RUN_V2_PLAN.md`,
`LONG_RUN_V2_RESULTS.md`, `OPERATOR_SPREAD_PLAN.md`,
`OPERATOR_SPREAD_RESULTS.md`, `NEWCOMERS_PLAN.md`, `NEWCOMERS_RESULTS.md`.
