# Completed 36-task exploratory study

Reviewed 4 December 2026. The paid run took place on 3 December, with request
starts spanning approximately 20:01–22:12 UTC. **All 36 tasks and 216 conditions
completed for $7.1690692**, below the $7.30 planning estimate and $10 campaign
ceiling. All **969 paid requests** have settled charges; none remains unresolved.
Every completed condition is protocol-eligible, with no malformed final reports.

**Main finding: the communicating team, independent synthesis and single agent
tied on every fixed-evidence task.** Voting agreed to numerical precision.
All four approaches recovered the exact posterior implied by the supplied
evidence. The separate acquisition experiment exposed a repeatable interpretation
problem, with more mistakes in the team condition. A larger unchanged
fixed-evidence evaluation is not the recommended next use of funds.

This is the prospectively designated exploratory study, not a powered
confirmation. It contains four fresh tasks per class/difficulty cell. The prior
nine-task pilot is retained separately and is not pooled into the primary result.

## Results

Brier loss scores the entire probability distribution; lower is better. Unique
correct counts require the true fault to be the sole highest-probability candidate.
There were no tied leaders in this run. Acquisition rows belong to the separate
evidence-selection experiment and are not matched-packet primary comparisons.

| Condition | Mean Brier | Unique correct | Interpretation mismatches with acquired-evidence oracle | Requests | Tokens | Cost |
|---|---:|---:|---:|---:|---:|---:|
| Single agent | 0.636755 | 21/36 | 0 | 180 | 450,153 | $1.4967150 |
| Independent vote | 0.636755 | 21/36 | 0 | 144 | 313,290 | $0.9978504 |
| Independent synthesis | 0.636755 | 21/36 | 0 | 180 | 416,370 | $1.0380132 |
| Communicating team | 0.636755 | 21/36 | 0 | 180 | 459,133 | $1.4307556 |
| Acquisition: single | 0.680233 | 20/36 | 3 | 143 | 333,945 | $1.1235855 |
| Acquisition: team | 0.748403 | 18/36 | 5 | 142 | 325,524 | $1.0821495 |

The primary contrast is independent-synthesis Brier minus communicating-team
Brier. It is **exactly 0 on all 36 tasks**: no wins, 36 ties, no losses. The
secondary team-versus-single contrast also ties on all 36 tasks. Voting's tiny
floating-point differences do not constitute substantive performance differences.
The oracle mismatch tolerance is 1e-12 squared probability distance.

The predeclared fixed-mixture **95% exploratory interval is
[−0.282736, +0.282736]**. It includes zero and both signs of practically meaningful
effects. The 0.05 precision target is not met. Observed paired variance is zero
in all nine cells; the revised method correctly retains uncertainty about unseen
rare differences. This does not establish equivalence or prove no population
advantage exists.

The fixed-packet conditions reached an observed interpretation ceiling on this
sample. That is compatible with only 21 correct leaders: **15 sampled worlds
had an observation regime different from their true latent fault** under the
declared noisy generator. An exact posterior is calibrated to the available
information, not guaranteed to guess each hidden fault. Those worlds were
retained without replacement or exclusion.

All conditions had equal token ceilings, not equal realized token usage or
cost. The table reports actual differences; lower observed cost does not change
the predeclared primary comparison or establish general cost superiority.

## Acquisition: enough information, incorrect interpretation

All **72 acquisition episodes** obtained evidence whose exact conditional
posterior equals the full reference packet posterior. Thus the recorded
interpretation errors cannot be explained by missing diagnostic information
in these episodes. This does not imply every possible acquisition policy or
future task has sufficient information.

There were 141 successful purchase decisions and 72 explicit finish decisions,
with no denied or malformed acquisition decisions. Both conditions spent an
average of **14.5 simulator evidence units** per task. These units are not API
dollars. The single agent deliberately accepted an early stop on four tasks;
its evidence was nevertheless sufficient on all four. The remaining episodes
used the ordinary explicit-finish status.

The team-minus-single performance difference is unfavorable: single Brier minus
team Brier averages **−0.068170**, with zero team wins, 34 score ties and two
team losses. Those losses are task 15, easy coordination trap, with a difference
of −1.565217, and task 17, hard coordination trap, with −0.888889. Indices are
the frozen manifest's zero-based indices.

## The recurring error pattern

All eight erroneous acquisition reports occurred in five coordination-trap
tasks combining **stale cached information and inverted physical calibration**.
Those were all five tasks with that joint setting in this sample. The team
misinterpreted all five; the single agent misinterpreted three. Neither made
an interpretation error on the other 31 tasks.

| Task | Band | True latent fault | Correct observation regime | Incorrect reported regime | Conditions affected |
|---|---|---|---|---|---|
| 6 | Easy | circulation_loss | circulation_loss | sensor_bias | Single and team |
| 15 | Easy | controller_timing_fault | controller_timing_fault | actuator_stiction | Team |
| 17 | Hard | controller_timing_fault | controller_timing_fault | circulation_loss | Team |
| 25 | Moderate | sensor_bias | sensor_bias | none_of_the_above | Single and team |
| 34 | Moderate | sensor_bias | circulation_loss | sensor_bias | Single and team |

The final explanations said they had corrected the physical bit polarity but
mapped the resulting signature to the wrong candidate. The frozen public
decoder, applied to their actual acquired evidence, recovers the correct regime
in every listed case. On task 17, the reported candidate is the intersection of
the uncorrected physical candidate sets; their complements identify the correct
regime. Other cases establish incorrect mapping without identifying a unique
internal reasoning cause.

The subgroup association is a post-hoc diagnostic, not a randomized causal
estimate of staleness, inversion, communication or history. Only five task
instances carry that joint setting. Fixed-packet reasoning and acquisition
differ in visible context and conversation history, even when the information
is mathematically sufficient. A controlled comparison is needed to distinguish
those explanations.

**Task 34 illustrates why final accuracy alone can mislead.** Its observation
regime was circulation_loss while its sampled true fault was sensor_bias.
Both acquisition conditions misdecoded the evidence as sensor_bias, accidentally
putting the largest probability on the true fault. Their realized Brier improved
by 1.090909 relative to the correctly interpreted fixed packet, despite the
interpretation being wrong. There were six harmful and two such lucky erroneous
reports across the eight cases.

The secondary oracle diagnostics retain that distinction. Mean squared distance
from the acquired-evidence posterior was 0.067084 for acquisition single and
0.112085 for acquisition team. Expected Brier given the full reference packet
was 0.571744 and 0.616744 respectively. These diagnostics explain errors; they
do not replace realized Brier as the primary outcome after seeing results.

## Verification and operational record

The signed design preceded the signed seed commitment, which preceded task
construction. All 36 frozen cases passed the offline population/public-decoding
and resource-feasibility audit. The reasoning order rotates across the four
blocks, and acquisition order is balanced within each cell. The generator,
prompts, model/provider and six conditions were unchanged from v1.6.

A pre-seed design revision corrected offline reporting compatibility before
any task seeds or paid calls existed. The signed V2 design is the active design;
the unused V1 record is retained for provenance. No scientific target or task
selection was changed. The launcher rehearsal exercised all 216 conditions,
including retention of a completed constituent failure, cost reconciliation,
and a completed restart that makes no additional paid calls. It also checked
budget, signature/source and interrupted-run guards.

The frozen analyzer verified the **3,626-record ledger hash chain**, signed
release/source bindings, task identities and order, request reservations and
settlements, token/evidence budgets and the fixed-packet evidence contract.
It regenerated the frozen cases and reproduced **all 216 final scores**.
The complete sample contains no exclusions, replacement tasks or paid retries.

The $10 cap remained in force throughout. Analysis and diagnostics used only
saved local evidence and made no provider requests. The original confirmatory
evaluation manifest was verified to still have no seeds or task instances.
The completed exploratory run authorizes no further spending or promotion.

## Recommended next step

Focus on the acquisition interpretation failure before purchasing a larger
unchanged evaluation. First use these five cases as explicitly labeled
development regression examples, recording the required calibration, candidate
set complements and expected observation regime. Then prepare a controlled
comparison that holds the acquired evidence and compute budget fixed while
varying the presence of prior interpretation history and the final reporting
instructions. Such a comparison would require a new bounded release before
paid execution; no additional run is launched here.

Any later claim of improved generalization needs fresh tasks and a separate
frozen analysis/sample-size decision. These results neither demonstrate a
collective advantage nor justify scaling the current fixed-packet comparison
just to search for one.

## Evidence and reproduction

- [Machine-readable results, scores and interval](CAUSAL_V16_EXPLORATORY_36_RESULTS_20261203.json)
- [Post-hoc diagnostics and the eight acquired evidence packets](CAUSAL_V16_EXPLORATORY_36_DIAGNOSTICS_20261204.json)
- [Complete append-only ledger](exploratory-v16-36-20261203.jsonl)
- [Signed execution release](CAUSAL_V16_EXPLORATORY_36_RELEASE_20261203.json)
- [Active signed pre-seed design](CAUSAL_V16_EXPLORATORY_36_DESIGN_20261203_V2.json)
- [Signed seed commitment](CAUSAL_V16_EXPLORATORY_36_SEEDS_20261203.json)
- [All 36 offline task audits](CAUSAL_V16_EXPLORATORY_36_AUDIT_20261203.json)
- [Study design and failure policy](../CAUSAL_1_6_EXPLORATORY_36_DESIGN.md)
- [Frozen offline analyzer](../collective_lab/exploratory_analysis_v16.py)

Campaign artifacts retain their 3 December start-date names; this report and the
post-hoc diagnostics are dated 4 December. To reproduce the analysis in a separate
checkout, preserve and move aside that checkout's existing results JSON, then
run `python3 -m collective_lab.exploratory_analysis_v16`. It verifies the signed
release and saved ledger without contacting a provider and refuses to overwrite
an existing result. Do not rerun model requests to reproduce the report.
