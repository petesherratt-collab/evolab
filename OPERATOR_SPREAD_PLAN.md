# Operator spread: how much do the mutate/crossover operators vary?

**Status:** COMPLETE 2026-12-26. Results: `OPERATOR_SPREAD_RESULTS.md`. The text
below is unchanged from before the run.

## Question

v1 and v2 compared up to two model runs per seed with **one** operator run
per seed. Are the gaps between model and operators larger than the operators'
own run-to-run variation?

A result can answer no.

## This is a retrospective comparison

The model results and the original operator results (replicate 0) were known
when this plan was written. The spread itself was not. The rules below are
fixed before any spread run. This work cannot change the v2 verdict.

## Runs

- Operator arm (`--arm random`), 400 generations, all other settings as v1.
- Seeds 20260927, 20261215, 20261216. Replicates 0 to 20 on each: 63 runs.
- Replicate 0 remakes the original run. Replicates change the search only. The
  market and starting population were checked to be identical.
- Runs on the ProDesk CPU. No model, GPU or provider cost.

## Rules

Training fitness is primary. Test return is secondary.

1. **Single model run:** ABOVE or BELOW if it lies outside all 21 operator
   runs on its seed; otherwise WITHIN. If a model run came from the same
   distribution as the operators, it would land above all 21 about 1 time in
   22, and below all 21 equally often.
2. **Model arm (A no feedback, B feedback):** BETTER than the operators if all
   6 of its runs beat their seed's operator median, WORSE if all 6 fall below
   it, otherwise NOT SEPARATED. By chance alone, each extreme has about a
   1 in 64 probability.

The older-build ProDesk model run is reported under rule 1 only.

| Result | What it changes |
|---|---|
| Arm B BETTER on training | Feedback proposer is worth carrying into v3 against the operators |
| Arm B NOT SEPARATED | v1 and v2 wins and losses against the operators are within what luck could produce; v3 needs more runs per seed |
| Arm B WORSE | Stop using this model as a proposer on this grammar |

## Bounds

Equal generations, not equal compute: the model costs far more per strategy.
Three synthetic markets and one five-field grammar. The model runs vary too,
and there are only two per seed and arm.

## Frozen files

| File | SHA-256 |
|---|---|
| `evolutionary_lab/long_run.py` | `1257778d68518dd73aa429f7a35b7dd77acc06378bfa8f35886ec1e4ee420154` |
| `run_operator_spread.sh` | `82656deae0a03b7a4f2baa0858ad324015b33bda9fd17476ad5a2c05d22ff148` |
| `operator_spread/score.py` | `3422f1d16c4265385466f9812e5497baf3e861322f6ef1db98d08612f11ad8ec` |
| `operator_spread/model_runs.json` | `d9ee0c10c1019cc6777cfea7f85583899c72ad0648ea3058f15f5aa5f8394859` |
