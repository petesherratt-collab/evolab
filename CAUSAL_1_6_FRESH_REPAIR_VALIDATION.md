# Fresh-task calibration repair validation

Prospective specification, 4 December 2026. Freeze this design and its sources
before generating seeds. This is a new **exploratory validation screen**, not the
older collective-advantage confirmatory evaluation. No automatic promotion.

## Population and fixed allocation

Use 36 new tasks: four in each of the nine task-class/difficulty cells. Classes
are additive, relational and coordination trap; bands are easy, moderate and
hard. Each task receives one solo and one collective acquisition episode under
the original acquisition policy. Episodes are paired within task, not independent
replications. Task layouts and worlds use separately derived, newly committed
seeds; reject collisions with recorded historical layout/world seeds before
constructing any case. Do not replace cases based on answers, difficulty, model
performance, or whether a sampled regime equals the hidden fault.

For each trap difficulty, allocate exactly one task to each of the four
calibration-inverted × source-stale combinations. Draw its world by exact integer
weight within that preassigned stratum, using the existing complete world table.
This is prospective stratification, not searching for a desired model failure.
All four combinations have equal mass under the disclosed generator, so their
equal allocation preserves the target mixture. Other classes retain the existing
unconditional world sampler. Keep the complete original world table and disclosed
probability model for scoring; do not condition the oracle on the private assigned
stratum, which is not disclosed to the model. Give newly sampled tasks new IDs.

The target is the equal mixture of nine class/band cells, marginalizing over the
four equally likely trap nuisance strata. The unit of analysis is a task.
Randomize task execution order with scheduler seed 2026120402; rotate the three
final variants in balanced orders and alternate solo/team acquisition order.

## Paired final-stage intervention

Run acquisition only once per task/episode type, preserving its original shared
wallet, decision schema, six-decision maximum and compute gate. Retain the
original 3,200-token reserve used to protect final reporting when deciding whether
another acquisition call fits. Intercept the original final report before it
calls a model; freeze the public final request and acquired packet at that point.

Then issue one final call for each variant, always using that same acquired packet:

| Variant | History | Final instruction |
|---|---|---|
| A | Retained | Original |
| C | Retained | Exact previously tested calibration/set-verification addition |
| D | Removed | Same calibration/set-verification addition |

The primary contrast is **A minus C**. D is a secondary context/cost comparison.
The tested addition is the unchanged `CALIBRATION_CHECK` from the prior repair
comparison. Do not revise it after seeing fresh cases or responses. It applies
to all classes, allowing detection of harm to additive or relational reasoning.
No fabricated diagnoses or oracle-generated histories are inserted. No final
response becomes input to another variant. Only public observations and actual
acquisition history enter prompts; oracle labels remain scoring-only data.

Each final call gets a separate 1,800 completion-token ceiling and the same
task-derived final seed, response schema, system instruction, model/provider and
medium reasoning effort. The final stage has a fixed three-call allowance,
separate from the original acquisition compute gate. This tests final repair,
not a change to acquisition decisions or equal realized compute. Input lengths,
cache treatment, output lengths and actual costs may differ.

Use `openai/gpt-6.1-sol` through OpenAI with no fallback. Record exact requests,
responses, identities, token usage and receipts. A changed route/model halts the
campaign. No changes to historical code, signed releases or results.

## Outcomes and analysis fixed before seeds

Primary loss is squared distance of the reported probability vector from the
exact posterior given the episode's actually acquired evidence. Invalid final
reports have loss 2. Invalidity follows the existing report contract, including
malformation, truncation, nonfinite/invalid probabilities and unsupported citations.
Retain invalid outcomes and acquisition decision errors; do not silently exclude
tasks. Report errors, information sufficiency and stopping reasons separately.

For task i, average A-minus-C loss differences over its solo and collective
acquisition histories. The primary estimate is the average of these 36 task
differences, equivalently the equally weighted mean of the nine cell means.
Each task difference is bounded by [-2,2]. Use the unchanged fixed-sample mixture
interval from `betting_precision_v16.py` with four planned tasks per cell and 95%
confidence. Its independent, non-identically distributed formulation accommodates
the preassigned nuisance strata; interpretation assumes independent task outcomes
under a stable provider. Do not use this as an anytime-valid stopping rule.

Also report the prespecified Hoeffding bound, clipped to [-2,2], with half-width
`4 * sqrt(log(40)/(2*36))`, approximately 0.9054. The practical effect threshold
remains 0.05 loss. A 36-task screen cannot guarantee a 0.05 half-width: this
worst-case bound alone would require 11,805 independent tasks. This allocation is
chosen for coverage and affordable regression detection, not an asserted power
or equivalence guarantee. Neither the previous 24 known cases nor their perfect
repair rate is used to assert adequate power. No t interval with zero empirical
variance is substituted for the chosen bounded method.

Publish the full 72-episode-by-three-variant table before subgroup summaries.
Report primary interval/contrast, oracle matches at loss <=1e-12, malformed counts,
and new C failures where A is correct. Show class/band and preassigned trap-stratum
results descriptively. Report A-minus-D and C-minus-D contrasts, tokens and costs
as secondary summaries without confirmatory p-values. Do not treat 216 final
reports as 216 independent task samples.

Compare each acquired posterior with its full reference posterior. Information-
insufficient episodes stay in the primary analysis against their acquired oracle;
report their counts so easy agreement with an uninformative posterior cannot be
mistaken for solved diagnosis. Also report distance from the full reference
posterior and realized latent-fault Brier loss as descriptive diagnostics, never
as replacements for the primary outcome after seeing results.

A promising screen requires reduced mean loss, no newly invalid reports, and no
new interpretation failures on episodes where A matches its acquired oracle.
List any exceptions. An interval crossing zero means uncertainty about average
benefit, even if all observed regressions pass. Zero observed regressions is not
proof of a zero regression rate. No result automatically promotes a method or
authorizes further seed generation/spending.

## Cost, authorization and failures

Expected calls are approximately 429: 213 acquisition decisions, based on the
previous 72 acquisition episodes, plus 216 finals. The absolute maximum is 648
(72 episodes × [six decisions + three finals]); there are no padding calls.
The earlier acquisition campaign cost $2.205735 and adding C/D final calls at
the observed average adds approximately $1.104075, giving an estimate of **$3.31**.
Actual acquisition choices and token usage can change this estimate.

Propose a **separate $5 hard campaign ceiling**. The prior $2 permission applies
only to the completed known-case comparison. Offline preparation creates a signed
non-executable task release; paid execution requires a separate signed permission
recording approval of the $5 ceiling. Recheck current availability and rates before
launch and before requests. Preserve local reservations and price ceilings; no
provider key-cap change is required.

If another priced request bound cannot fit, stop and report an incomplete study.
Never silently increase the ceiling, discard failures, resample tasks or retry
requests. A transport/accounting ambiguity stops execution with its reservation
intact; no automatic resume or new paid attempt. Completed malformed finals stay
in the table and execution continues. Infrastructure/provider/source failures
halt the run. Publish partial accounting if halted; do not label it the completed
36-task comparison or calculate its planned fixed-sample interval.

## Offline release checks

Before permission is requested: freeze design/source hashes; commit seed material
before sampling; check historical seed collisions; regenerate task fingerprints;
verify the assigned trap strata have equal population mass; check public decoding,
selected-world reliability/posteriors and affordable public diagnostic routes;
verify all nine cells have four tasks and all 12 trap strata are covered. Test the
launcher with no paid transport, including label isolation, histories held fixed,
final failures retained, budget stops, and refusal to resume an ambiguous request.
Keep account metadata and credentials out of published artifacts.
