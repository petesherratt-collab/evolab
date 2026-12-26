# Long run v1: plan

**Status:** DRAFT. Fill in the generation count after the pilot, before the real run starts.

## Question

Over a long run on the same synthetic market, does a local model proposing
children find better strategies than the existing mutate/crossover operators,
for the same number of generations?

A result can answer no.

## Arms

All arms use seed 20260927, 360 bars, population 24, 4 elites, and the same
random initial population. They differ only in where children come from.

| Arm | Children from | Output |
|---|---|---|
| Model | `gemma3:4b` via Ollama, temperature 0.8 | `runs/long-ollama-4b.jsonl` |
| Operators | existing `mutate` / `crossover` | `runs/long-random.jsonl` |
| Grid ceiling | none: every strategy in the random generator's ranges is scored once | `runs/grid-ceiling.jsonl` |

The model sees the elites and their training fitness only. Deterministic code
decides admission, backtest, fitness and selection. A proposal is rejected if
it isn't valid JSON for the five fields, breaks the grammar, or has a slow
window too long for the shortest split.

## Stop rule

Both runs stop at **N = 400 generations** (set from the pilot). Pauses and
restarts don't change N. The pilot run is excluded from the results.

## What gets recorded

Every generation: all candidates with training fitness, the champion's
validation result, how many proposals were accepted, rejected, repeated or new,
model time, and machine telemetry. The test split is evaluated once, in the
final record of each run.

## Reading the result

- **Model adds nothing:** the model arm's final training fitness and test
  return are no better than the operator arm's.
- **Model helps:** better training fitness than the operators with no worse a
  test return. Compare both with the grid ceiling.
- **Overfitting:** in either arm, training fitness keeps rising while the
  champion's validation return stalls or falls.
- **Model runs dry:** the share of new strategies among accepted children
  falls over time, or unfilled slots appear.

One seed and one market make this exploratory. A positive result would need
fresh seeds before it means anything.

## Pilot findings (2026-12-13, excluded from results)

- gemma3:1b, temperature 0.8: 88-90% of proposals repeated; 10-12 of 20 places filled.
- gemma3:1b, temperature 1.2: 79-87% repeated; 13-19 of 20 filled.
- gemma3:4b, temperature 0.8: no repeats; 20 of 20 filled; about 10 minutes per generation.
- Model changed to gemma3:4b so the model arm fills every place, as the operator arm does.

## Pilot findings (2026-12-13, excluded from results)

- gemma3:1b, temperature 0.8: 88-90% of proposals repeated; 10-12 of 20 places filled.
- gemma3:1b, temperature 1.2: 79-87% repeated; 13-19 of 20 filled.
- gemma3:4b, temperature 0.8: no repeats; 20 of 20 filled; about 10 minutes per generation.
- Model changed to gemma3:4b so the model arm fills every place, as the operator arm does.

## Cloud replication (2026-12-15)

Copied on 2026-12-26 from the pod's copy of this plan, where it was recorded before the runs.

- Card: RunPod RTX PRO 4500 (32 GB). Model: gemma3:4b build 68ceab7e468a (ProDesk run used a2af6cc3eb7f).
- Model arm, 400 generations, temperature 0.8, seeds 20260927, 20261215, 20261216.
- Random arm and grid ceiling for the new seeds run on CPU; they do not depend on hardware.
- Cloud pilot (3 generations) excluded from results. Pod stops itself when the model runs end.
