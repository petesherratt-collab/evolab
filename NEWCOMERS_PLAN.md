# Random newcomers: can the operators get unstuck without a model?

**Status:** COMPLETE 2026-12-26. Results: `NEWCOMERS_RESULTS.md`. The text below
is unchanged from before the run. The code was tested on other seeds only.

## Questions

1. Does replacing some mutate/crossover children with random newcomers improve
   the operators on markets nobody has looked at?
2. On seed 20261216, where all four model runs beat all 21 operator runs, do
   newcomers escape too?

A result can answer no to either.

## Arms

| Arm | Children |
|---|---|
| Operators | mutate/crossover, as v1 |
| Newcomers | the same, but each proposal is a random strategy with probability 0.2 (about 4 of 20 places) |

Everything else is as v1: 400 generations, population 24, 4 elites. Newcomers
come from the generator that makes the starting population. The share of 0.2 is
fixed and will not be tuned here.

## Runs: 231, on the ProDesk CPU, no cost

- **New seeds, question 1:** 20270101 to 20270112, both arms, replicates 0 to
  6: 168 runs.
- **Old seeds, question 2:** 20260927, 20261215, 20261216, newcomers only,
  replicates 0 to 20: 63 runs. The operator runs are reused from
  `runs/operator_spread/`.

## Rules

**Question 1 (confirmatory).** On each new seed, compare the two arms' median
training fitness over 7 runs. One-sided sign test across seeds, ties dropped:

- **HELPS** if p ≤ 0.05 in favour of newcomers (for example 9 to 2, or 10 to 2);
- **HURTS** if p ≤ 0.05 against;
- **NO CLEAR EFFECT** otherwise.

Test return is scored the same way and is secondary.

**Question 2 (exploratory, because the idea came from this seed).** Count
newcomer runs on seed 20261216 that end above all 21 operator runs on training
fitness:

- 11 to 21: **MODEL NOT NEEDED TO ESCAPE**
- 3 to 10: **NEWCOMERS ESCAPE SOMETIMES**
- 0 to 2: **NEWCOMERS DO NOT ESCAPE**

Each model run's score is also listed with how many newcomer runs match it.

## What each result changes

| Question | Result | Next |
|---|---|---|
| 1 | HELPS | Newcomers become the baseline any model must beat |
| 1 | NO CLEAR EFFECT | Plain operators stay the baseline |
| 1 | HURTS | Plain operators stay the baseline; newcomers are dropped |
| 2 | MODEL NOT NEEDED TO ESCAPE | Drop the model-as-escape idea for this grammar |
| 2 | ESCAPE SOMETIMES | A hybrid v3 must include newcomers as a control arm |
| 2 | DO NOT ESCAPE | A hybrid of operators and model proposals is worth a v3 plan |

The two questions are read separately, so every combination has a next step.

## Bounds

One five-field grammar, synthetic markets, one newcomer share, 400 generations.
Nothing here bears on real markets.

## Frozen files

| File | SHA-256 |
|---|---|
| `evolutionary_lab/long_run.py` | `1257778d68518dd73aa429f7a35b7dd77acc06378bfa8f35886ec1e4ee420154` |
| `run_newcomers.sh` | `0c8ff27e4ce367639a7e85db3f4a4e16f6d060d85091fe7689f1bbf0e814f545` |
| `newcomers/run_arm.py` | `149286c055b185457284afa0a76316a56636d103faf58b1e4505548f7a063669` |
| `newcomers/score.py` | `e6b5d9fb41dcf777db1fe7dc4a371529ef4f103b3f619f5bb35a7e7dd26233e2` |
| `operator_spread/model_runs.json` | `d9ee0c10c1019cc6777cfea7f85583899c72ad0648ea3058f15f5aa5f8394859` |
