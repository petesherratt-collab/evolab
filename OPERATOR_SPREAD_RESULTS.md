# Operator spread: results

**Status:** complete, 2026-12-26. 63 operator runs on the ProDesk. Plan:
`OPERATOR_SPREAD_PLAN.md`. Full output: `runs/operator_spread/score.txt`.

## Verdict

**Arm A: NOT SEPARATED. Arm B: NOT SEPARATED**, on training fitness (2 of 6
runs above the operator median in each arm) and on test return (2 of 6 and
1 of 6).

**The plan's reading of that verdict was wrong.** It said "not separated" would
mean the wins and losses were within what luck could produce. On training
fitness, 9 of the 12 cloud model runs lie outside all 21 operator runs on
their seed. The arms are not separated because the direction depends on the
seed.

## Training fitness (primary)

| Seed | Operators min / median / max | A r0 | A r1 | B r0 | B r1 |
|---|---|---|---|---|---|
| 20260927 | 0.0301 / 0.0602 / 0.0796 | 0.0039 below all | 0.0296 below all | 0.0445 within (beats 7) | 0.0450 within (beats 7) |
| 20261215 | −0.0077 / 0.0072 / 0.0072 | −0.0215 below all | −0.0343 below all | −0.0007 within (beats 3) | −0.0305 below all |
| 20261216 | −0.0156 / −0.0156 / −0.0090 | 0.0168 above all | 0.0232 above all | 0.0038 above all | −0.0078 above all |

The older-build ProDesk run (0.0156, seed 20260927) is below all 21.

## Test return (secondary)

No cloud model run is above all 21 operator runs. Four are below all 21: A r1
and B r1 on seed 20261215, A r1 and B r0 on seed 20261216. These returns rest
on 0 to 4 trades each.

## Other findings (observed)

1. The operator run used in v1 and v2 on seed 20260927 was the worst of 21.
2. On seeds 20261215 and 20261216 the operator median equals one end of the
   range, so at least half the runs ended on the same score.
3. The model's training wins on seed 20261216 did not carry to test. Two of
   the four runs made no trades and returned zero; two were below all 21.

## Interpretation

*Interpretation:* the model did better only where the operators got stuck on a
poor score. This idea came from looking at these results, so they cannot test
it. `NEWCOMERS_PLAN.md` asks whether random newcomers escape as well, with no
model.

## Limits

Retrospective: the model results were known when the rules were written. Equal
generations, not equal compute. Three markets, two model runs per arm and seed.
