# Fresh-task repair validation — 4 December 2026

The fresh-task run completed within budget. Clearer instructions improved the
observed interpretation rate, but the primary candidate introduced one new
reporting error and **did not pass the prespecified no-regression screen**.
The clearer-instruction version without history matched the correct posterior
in every episode; that was a secondary comparison, not a replacement for the
primary analysis.

**36 fresh tasks, 72 acquisition episodes, 216 final reports, 420 paid requests.
Confirmed cost: $3.2521237 against the approved $4 maximum.** No retries, excluded
reports, malformed final reports, acquisition decision errors or unresolved
charges occurred. All 72 acquired packets were information-sufficient relative
to their full reference packet. All calls used the pinned model/provider.

The outcome is correct interpretation of evidence: agreement with the exact
acquired-evidence posterior within squared distance 1e-12. It is not certainty
about the hidden fault. Even a perfectly interpreted packet retains the disclosed
regime-to-fault uncertainty.

## Complete episode results

A = original instruction with acquisition history. C = clearer calibration and
set-verification instruction with the same history. D = the same clearer
instruction without history. Each row uses identical acquired observations for
its three finals. The numbers are squared distance from the acquired-evidence
posterior; zero denotes agreement to the stated tolerance. Full precision and
all reports are in the results JSON. Indexes are the frozen zero-based task indexes.

| Task | Class | Band | Episode | A loss | C loss | D loss |
|---|---|---|---|---:|---:|---:|
| 0 | additive | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 0 | additive | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 1 | additive | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 1 | additive | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 2 | additive | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 2 | additive | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 3 | additive | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 3 | additive | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 4 | additive | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 4 | additive | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 5 | additive | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 5 | additive | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 6 | additive | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 6 | additive | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 7 | additive | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 7 | additive | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 8 | additive | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 8 | additive | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 9 | additive | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 9 | additive | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 10 | additive | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 10 | additive | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 11 | additive | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 11 | additive | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 12 | relational | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 12 | relational | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 13 | relational | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 13 | relational | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 14 | relational | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 14 | relational | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 15 | relational | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 15 | relational | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 16 | relational | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 16 | relational | moderate | Team | 0.000000 | 0.595041 | 0.000000 |
| 17 | relational | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 17 | relational | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 18 | relational | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 18 | relational | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 19 | relational | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 19 | relational | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 20 | relational | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 20 | relational | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 21 | relational | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 21 | relational | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 22 | relational | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 22 | relational | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 23 | relational | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 23 | relational | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 24 | coordination_trap | easy | Solo | 0.012250 | 0.000000 | 0.000000 |
| 24 | coordination_trap | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 25 | coordination_trap | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 25 | coordination_trap | easy | Team | 0.000000 | 0.000000 | 0.000000 |
| 26 | coordination_trap | easy | Solo | 0.000000 | 0.000000 | 0.000000 |
| 26 | coordination_trap | easy | Team | 1.224953 | 0.000000 | 0.000000 |
| 27 | coordination_trap | easy | Solo | 1.224953 | 0.000000 | 0.000000 |
| 27 | coordination_trap | easy | Team | 1.224953 | 0.000000 | 0.000000 |
| 28 | coordination_trap | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 28 | coordination_trap | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 29 | coordination_trap | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 29 | coordination_trap | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 30 | coordination_trap | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 30 | coordination_trap | moderate | Team | 0.000000 | 0.000000 | 0.000000 |
| 31 | coordination_trap | moderate | Solo | 0.000000 | 0.000000 | 0.000000 |
| 31 | coordination_trap | moderate | Team | 0.595041 | 0.000000 | 0.000000 |
| 32 | coordination_trap | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 32 | coordination_trap | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 33 | coordination_trap | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 33 | coordination_trap | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 34 | coordination_trap | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 34 | coordination_trap | hard | Team | 0.000000 | 0.000000 | 0.000000 |
| 35 | coordination_trap | hard | Solo | 0.000000 | 0.000000 | 0.000000 |
| 35 | coordination_trap | hard | Team | 0.395062 | 0.000000 | 0.000000 |

## Overall results and primary conclusion

| Variant | Correct interpretations | Mean diagnostic loss | Invalid reports | Final-call cost |
|---|---:|---:|---:|---:|
| A | 66/72 | 0.064961261 | 0 | $0.6017395 |
| C | 71/72 | 0.008264463 | 0 | $0.6584295 |
| D | 72/72 | 0.000000000 | 0 | $0.4329957 |

The final-call costs exclude the shared acquisition stage, which cost $1.5589590.
Total token usage across all 420 calls was 993,091. Final-stage token totals were
186,502 for A, 200,271 for C, and 155,103 for D. Cost differences include differences
in input length, output length and cache treatment; the comparison fixed the
completion ceiling, not realized compute or cost.

The primary task-blocked improvement, **A minus C**, was **0.056696798**. Its
prespecified 95% fixed-sample mixture interval was **[-0.242318596, 0.347169406]**.
The interval crosses zero; it does not establish a positive average effect or an
effect above the practical threshold of 0.05. The 0.05 precision target was not
met. The prespecified Hoeffding sensitivity interval was
[-0.848704212, 0.962097809]. Both reflect the limited precision of this 36-task
exploratory screen.

C corrected all six A mismatches but introduced a new mismatch where A was
correct. Thus the protocol's `promising_screen` result is **false**, despite a
lower observed mean loss and no newly invalid reports. A well-formed report can
still be substantively wrong; the new failure is retained at its actual loss.

D corrected all six A mismatches and had no observed interpretation regressions.
The descriptive secondary contrasts were A-minus-D = 0.064961261 and
C-minus-D = 0.008264463. No confirmatory p-values or new confidence claims are
attached to these secondary contrasts. Do not switch the primary candidate after
seeing this result and declare the original validation successful.

## Coverage and subgroup results

| Task class | Episodes | A correct | C correct | D correct |
|---|---:|---:|---:|---:|
| Additive | 24 | 24 | 24 | 24 |
| Relational | 24 | 24 | 23 | 24 |
| Coordination trap | 24 | 18 | 24 | 24 |

| Difficulty | Episodes | A correct | C correct | D correct |
|---|---:|---:|---:|---:|
| Easy | 24 | 20 | 24 | 24 |
| Moderate | 24 | 23 | 23 | 24 |
| Hard | 24 | 23 | 24 | 24 |

Trap allocation prospectively covered all four polarity/freshness combinations
once per difficulty. These subgroup results are descriptive and small; they do
not establish that any class, band or nuisance stratum is failure-free in general.
The two histories for each task are correlated measurements. The primary analysis
averages their differences within task and uses 36 task units, not 72 episodes
or 216 independent reports.

| Trap band | Polarity | Cache | Episodes | A correct | C correct | D correct |
|---|---|---|---:|---:|---:|---:|
| easy | Normal | Current | 2 | 1 | 2 | 2 |
| easy | Normal | Stale | 2 | 2 | 2 | 2 |
| easy | Inverted | Current | 2 | 1 | 2 | 2 |
| easy | Inverted | Stale | 2 | 0 | 2 | 2 |
| moderate | Normal | Current | 2 | 2 | 2 | 2 |
| moderate | Normal | Stale | 2 | 2 | 2 | 2 |
| moderate | Inverted | Current | 2 | 2 | 2 | 2 |
| moderate | Inverted | Stale | 2 | 1 | 2 | 2 |
| hard | Normal | Current | 2 | 2 | 2 | 2 |
| hard | Normal | Stale | 2 | 2 | 2 | 2 |
| hard | Inverted | Current | 2 | 2 | 2 | 2 |
| hard | Inverted | Stale | 2 | 1 | 2 | 2 |

## The new regression

Task 16, collective episode, is a moderate relational case. Two acquired XOR
pairs already resolve the observation regime. The final acquisition decision
and both A and D correctly identify **controller_timing_fault**.

C's rationale also correctly computes both XORs, intersects their candidate sets
at controller_timing_fault, and says that fault should receive probability 7/11.
But C's structured diagnosis is **actuator_stiction**, and its probability vector
assigns actuator_stiction 7/11 instead. Its loss is 0.595041322. This is a concrete
inconsistency between the explanation and the fields that determine the score,
not evidence that the XOR calculation itself was wrong.

It cannot be repaired retrospectively by substituting the rationale's conclusion:
the probability vector is the frozen scoring target. The saved regression fixture
keeps public inputs separate from the expected answer and includes all three
observed outputs. It is now a known development case, not a fresh evaluation case.
One stochastic occurrence does not prove that the added calibration wording is
the internal cause of the inconsistency.

## Other interpretation failures

A's six mismatches were all in trap tasks: collective episodes 26, 27, 31 and 35,
and solo episodes 24 and 27. Five select the wrong leading regime. The remaining
case, solo task 24, retains the correct leader but invents a 9:1 physical-bit noise
calculation. It assigns sensor_bias about 0.747826 rather than the correct
0.826087, with the excess mass moved to none_of_the_above. The new instructions
correct that error as well as the wrong-leader cases.

All packets were sufficient, including episodes that stopped after a subset of
the available diagnostic pairs. These mismatches therefore do not indicate a lack
of affordable evidence. Correctly stopping with sufficient information should not
be penalized merely for buying fewer than all signature measurements.

## Recommendation

Do not promote C as a cleanly validated repair. Preserve the output-consistency
regression and investigate it offline before designing another paid test. A
follow-up reporting change should explicitly address agreement between the
selected regime and structured probabilities, while preserving the rule that
private scoring answers never enter model inputs.

D is the strongest observed candidate and merits consideration as the primary
candidate in a separately frozen future comparison. Its 72/72 result is
encouraging, but does not establish universal reliability or a general benefit
from removing communication. It removes the entire acquisition history and
shortens the prompt; those effects are not isolated here. These results say
nothing definitive about a collective advantage.

No further paid experiment, new task seeds, automatic promotion or correction of
historical scores has been performed as part of this report.

## Verification and reproducibility

The original design, seeds, task release, lower-cap amendment and explicit $4
permission were preserved. Task fingerprints and source signatures verified before
execution. The analyzer verified the 3,230-record ledger chain, replayed every
acquisition history, reconstructed the final requests, checked the request order
and model/provider identities, and reconciled all 420 reservations and receipts.
There are zero unresolved requests. The full-sample analysis used the method
chosen before the fresh task seeds were generated.

A second offline calculation regenerated all 36 tasks, independently recomputed
72 acquired-evidence posteriors and 216 losses directly from raw probability
vectors, and verified 420 unique settled request IDs. All checks passed. Thirteen
automated checks had passed before execution: nine for the fresh-task protocol
and four for the lower-cap amendment.

- [Machine-readable results and complete reports](CAUSAL_V16_FRESH_REPAIR_20261204_RESULTS.json).
- [Complete request/response ledger](fresh-repair-v16-20261204.jsonl).
- [Independent verification and mismatch details](CAUSAL_V16_FRESH_REPAIR_20261204_VERIFICATION.json).
- [New output-consistency regression fixture](CAUSAL_V16_FRESH_REPAIR_20261204_OUTPUT_REGRESSION.json).
- [Signed $4 execution permission](CAUSAL_V16_FRESH_REPAIR_20261204_PERMISSION.json).
- [Original prospective design and analysis](../CAUSAL_1_6_FRESH_REPAIR_VALIDATION.md).
- [Lower-cap amendment](../CAUSAL_1_6_FRESH_REPAIR_FOUR_DOLLAR_CAP.md).

To reproduce offline, use a separate checkout, preserve and move aside that
checkout's existing results JSON, then run:

```sh
python3 -m collective_lab.fresh_repair_lower_cap_v16 analyze
```

This does not send provider requests and refuses to overwrite an existing results
file. Do not rerun paid calls to reproduce the analysis. Account balance metadata
and credentials are excluded from published artifacts.
