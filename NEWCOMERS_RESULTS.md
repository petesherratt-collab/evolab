# Random newcomers: results

**Status:** complete, 2026-12-26. 231 runs on the ProDesk. Plan:
`NEWCOMERS_PLAN.md`. Full output: `runs/newcomers/score.txt`.

## Verdict

| Question | Frozen rule | Observed | Result |
|---|---|---|---|
| 1. Do newcomers improve the operators on new markets? | sign test p ≤ 0.05 on training fitness | 7 better, 1 worse, 4 tied; p = 0.035 | **HELPS** |
| 1, secondary: test return | the same | 7 better, 0 worse, 5 tied; p = 0.008 | **HELPS** |
| 2. Do they escape on seed 20261216? | at least 11 of 21 above all 21 operator runs | 16 of 21 | **MODEL NOT NEEDED TO ESCAPE** |

## Question 1: medians of 7 runs per arm

| Seed | Training: operators | Newcomers | Test: operators | Newcomers |
|---|---|---|---|---|
| 20270101 | 0.0140 | 0.0653 | 0.0014 | 0.0351 |
| 20270102 | −0.0070 | −0.0070 | 0.0000 | 0.0000 |
| 20270103 | −0.0089 | −0.0118 | 0.0000 | 0.0000 |
| 20270104 | −0.0111 | −0.0111 | −0.0014 | −0.0014 |
| 20270105 | −0.0201 | −0.0119 | −0.0029 | 0.0000 |
| 20270106 | −0.0050 | 0.0157 | 0.0000 | 0.0061 |
| 20270107 | −0.0103 | −0.0053 | −0.0002 | 0.0000 |
| 20270108 | −0.0106 | 0.0162 | 0.0000 | 0.0000 |
| 20270109 | 0.1170 | 0.1266 | 0.0355 | 0.0645 |
| 20270110 | 0.0271 | 0.0271 | 0.0030 | 0.0030 |
| 20270111 | 0.2606 | 0.2606 | −0.0297 | −0.0210 |
| 20270112 | 0.0187 | 0.0209 | −0.0422 | 0.0185 |

## Question 2: training fitness, 21 runs per arm

| Seed | Operators median / max | Newcomers min / median / max |
|---|---|---|
| 20260927 | 0.0602 / 0.0796 | 0.0301 / 0.0602 / 0.0796 |
| 20261215 | 0.0072 / 0.0072 | −0.0086 / 0.0072 / 0.0072 |
| 20261216 | −0.0156 / −0.0090 | −0.0118 / −0.0081 / −0.0018 |

## What the rule did not capture

The rule asked whether newcomers escape, not how far they get. On seed
20261216, three of the four model runs (0.0168, 0.0232, 0.0038) scored above
all 21 newcomer runs on training fitness. Their test returns were 0.0000,
−0.0304 and −0.0440. The model reached training scores that newcomers did not,
with no gain on unseen data. This does not change the frozen verdict.

## Consequences

As the plan set out: operators plus newcomers are the baseline any model must
beat, and the model-as-escape idea is dropped for this grammar.

## Limits

The primary result is close to its threshold: 6 to 1 would have given p = 0.063.
Training and test gains on a seed are not independent. One newcomer share
(0.2) was tried. Question 2 is exploratory. One grammar, synthetic markets.
