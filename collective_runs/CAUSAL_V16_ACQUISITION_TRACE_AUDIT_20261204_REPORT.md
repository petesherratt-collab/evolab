# Acquisition trace audit — 4 December 2026

The eight acquisition interpretation errors share a concrete candidate-set
mapping mistake. They first appear when sufficient observations become available,
and the final reports repeat them. The saved traces do **not** establish that
communication or prior history caused the mistakes.

This audit made **zero paid requests and spent $0**. The completed study remains
36 tasks, 216 conditions and $7.1690692 in confirmed total charges.

## What was checked

The signed release, frozen source hashes and 3,626-record ledger chain verified.
All 72 acquisition episodes were replayed through the original harness using
their 285 saved responses. Every replayed event matched the saved event, including
prompt estimates, completion ceilings, evidence visible at each call, decisions,
wallet changes, stopping, final reports and scores. All 72 acquired packets had
the same oracle posterior as the full reference packet.

Reconstructed requests are derived from frozen code and saved responses. They
are not original outgoing wire captures, which the old ledger did not save.
The replay validates acquisition timing: observations bought by a decision become
visible to the next call, not retrospectively to the purchasing call.

Detailed manual interpretation of the histories covers the five tasks containing
errors, including both successful solo counterparts: ten episodes in total.
The machine-readable audit includes the verbatim terminal-decision explanations,
annotated first explicit regime claims and independent public set calculations.

## Where the errors entered

The task indexes below are the original zero-based ledger indexes.

| Task index | Correct observed regime | Solo first claim / final | Team first claim / final |
|---|---|---|---|
| 6 | circulation_loss | sensor_bias / same | sensor_bias / same |
| 15 | controller_timing_fault | correct / correct | actuator_stiction / same |
| 17 | controller_timing_fault | correct / correct | circulation_loss / same |
| 25 | sensor_bias | none_of_the_above / same | none_of_the_above / same |
| 34 | circulation_loss | sensor_bias / same | sensor_bias / same |

In every one of these ten episodes, the first explicit unique-regime claim is
in the finish decision, which is also the first decision whose input contains
sufficient evidence. Earlier decisions describe acquisition plans or unresolved
uncertainty. No earlier erroneous diagnosis is present in those histories.

For task 6, the team claim comes from participant 1; for the other four error
tasks it comes from participant 2. The final reporting call repeats the claim.
There is no observed chain of multiple later acquisition participants adopting
an earlier participant's wrong diagnosis: acquisition ends at that claim.

Thus the traces show **initial misinterpretation followed by retention in the
final answer**. Retention is consistent with anchoring, but also with the final
call independently making the same mapping mistake. Only a controlled comparison
can separate these possibilities. Three solo and five team reports were wrong;
the team-only errors occurred on tasks 15 and 17.

## The exact mapping mistake

Each physical observation prints a raw bit and the candidate set associated with
that raw value. When calibration is inverted, every such set must be complemented
within the five-candidate universe, including sets printed beside raw zeros.
Then the corrected sets are intersected.

An alternative, erroneous rule reproduces **all eight wrong final leaders**:
treat each printed list as though it always meant “bit = 1,” then retain or
complement it according to the corrected bit. Under inverted calibration this
complements raw-one lists but incorrectly retains raw-zero lists. This is a
descriptive match to the outputs, not direct access to the model's internal
reasoning. Several explanations explicitly exhibit that calculation.

For example, task 25 has inverted calibration:

| Observation | Raw bit | Printed raw-value set | Correct calibrated set |
|---|---:|---|---|
| E18 | 0 | actuator, controller, none | circulation, sensor |
| E13 | 1 | actuator, circulation | controller, none, sensor |
| E10 | 1 | circulation, controller | actuator, none, sensor |

Candidate names are shortened in this table. The correct intersection is sensor.
Keeping E18's printed set instead yields none, exactly the answer in both failed
reports. The solo explanation says that after inversion “E18 therefore permits
actuator_stiction, controller_timing_fault or none_of_the_above”: it retained the
raw-zero set while complementing the other two.

Task 17 is especially clear: all three raw bits are zero. The team says it has
inverted them to 111, but its selected regime is the intersection of the three
**uncorrected** printed sets. The solo explicitly complements all three sets and
gets the correct regime. The solo also explicitly complements every set on task
15 and succeeds there.

Inversion alone does not guarantee failure. Both acquisition conditions on task
24 correctly interpret an inverted 000 packet. This successful example is
included in the broader regression fixtures, alongside the two successful solo
counterparts in the table and all remaining trap episodes.

All eight errors happened in the five worlds with both stale caches and inverted
calibration. That is a descriptive subgroup, not an identified causal interaction.
Several failing episodes did not buy a freshness check at all, and task 24
succeeded using physical evidence despite inverted calibration. The underlying
staleness label must not be treated as information necessarily seen by the model.

## Implications for the experiment

This is not an evidence-affordability failure: all acquired packets were
sufficient. Nor does the audit reveal an arithmetic mismatch between the public
decoder and the generated oracle. It does identify a presentation hazard: the
phrase “compatible candidates” is attached to a raw value, while the task asks
for calibration correction. The prompt did not explicitly spell out the
raw-zero set-complement step. A model can state the polarity rule correctly yet
apply the lists using the wrong convention.

Task 34 illustrates why latent-fault accuracy alone is a poor repair target:
the wrong observed regime happens to equal the true fault. Both wrong reports
there improve realized Brier loss by luck, despite moving away from the correct
posterior. Repair assessment should primarily measure distance from the
acquired-evidence posterior.

Historical data and generator wording have not been changed. The proposed
instruction clarifies the convention and requests a concise set check; this
audit does not claim that the instruction already fixes model behavior.

## Prepared next comparison

The [prospective comparison plan](../CAUSAL_1_6_ACQUISITION_REPAIR_COMPARISON.md)
crosses history present/removed with original/explicit calibration instructions.
It uses all 24 trap acquisition episodes, including all 16 originally correct
controls, for 96 new final calls. Evidence and completion ceilings remain fixed;
input length and realized compute do not. A fresh original-prompt control is
included, rather than comparing new variants only against historical outputs.

The historical final-call receipts suggest about $0.81 at the same average cost;
the recommendation is a separately enforced $2 ceiling after checking current
pricing. **Nothing has been launched.** A separate source-bound execution release
is still required. This is development diagnosis on known cases, with no automatic
promotion or evaluation seed generation.

## Artifacts and reproduction

- [Audit results and trace annotations](CAUSAL_V16_ACQUISITION_TRACE_AUDIT_20261204.json).
- [All 24 public final-request fixtures and separate audit labels](CAUSAL_V16_ACQUISITION_TRACE_AUDIT_20261204_FIXTURES.json).
- [Offline audit and two-factor prompt builder](../collective_lab/acquisition_trace_audit_v16.py).
- [Regression checks](../tests/test_acquisition_trace_audit_v16.py).

Reproduce without provider access into an empty output directory:

```sh
python3 -m collective_lab.acquisition_trace_audit_v16 --output-dir /tmp/evolab-trace-audit
python3 -m unittest tests.test_acquisition_trace_audit_v16 -v
```

The audit refuses to overwrite existing outputs. Fixtures deliberately separate
`public_request` from `audit_only_labels`; only the former may enter a future
model request. Seven regression tests passed, alongside the complete 72-episode
replay. The existing private preflight file is excluded from published changes.
