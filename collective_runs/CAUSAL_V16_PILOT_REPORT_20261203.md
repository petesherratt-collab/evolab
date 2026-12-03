# Completed v1.6 development pilot

3 December 2026. Campaign ledger opened 2 December. **Nine tasks, 54 conditions,
245 requests completed for $1.8261239, within the $5 campaign ceiling.** All
conditions are protocol-eligible. Every request has a settled charge; no unknown
charge or outstanding reservation remains. These are development results, not
a confirmatory evaluation or a promotion decision.

## What the pilot found

The communicating team and the single agent produced the exact evidence-based
posterior on all nine fixed-packet tasks, within floating-point tolerance. They
tied on every task. Independent synthesis made one interpretation error; the
team's entire primary advantage comes from that one case. This pilot provides
no observed advantage over the strong single-agent baseline.

In the separate acquisition experiment, all episodes finished explicitly and
all purchased evidence stayed within budget. However, buying sufficient evidence
did not guarantee correct interpretation: the single agent misread two calibrated
signatures, and the team misread three. These are interpretation failures in the
observed episodes, not evidence that wallets were too small.

## Results

Brier loss scores the full probability distribution; lower is better. Each row
contains nine tasks, one from each class/difficulty cell. Acquisition rows belong
to a separate evidence-selection experiment and are not matched-packet primary
comparisons. Unique correct counts require the true fault to be the sole highest
probability candidate; a tied diagnosis label does not count as a unique success.

| Condition | Mean Brier | Unique correct | Tied leaders | Requests | Total tokens | Cost |
|---|---:|---:|---:|---:|---:|---:|
| Single agent | 0.468746 | 6/9 | 0 | 45 | 112,109 | $0.3731450 |
| Independent vote | 0.476666 | 6/9 | 0 | 36 | 78,159 | $0.2513304 |
| Independent synthesis | 0.512823 | 5/9 | 1 | 45 | 104,256 | $0.2575596 |
| Communicating team | 0.468746 | 6/9 | 0 | 45 | 113,805 | $0.3500274 |
| Acquisition: single | 0.468746 | 6/9 | 0 | 36 | 85,299 | $0.2907660 |
| Acquisition: team | 0.642659 | 5/9 | 0 | 38 | 90,153 | $0.3032955 |

The primary contrast, synthesis loss minus communicating-team loss, is
**+0.044077**: one team win, eight exact score ties, no losses. The secondary
team-versus-single contrast is zero on every task. Equal token ceilings do not
mean equal realized compute or dollar cost; the usage differences above remain
part of the result.

The acquisition contrast, single loss minus team loss, is **−0.173913**: one team
loss and eight exact score ties. There were 38 successful purchase decisions and
18 explicit finish decisions, with no denied or malformed acquisition decisions.
Average evidence spending was 16.111 units for the single agent and 15.000 for
the team. These units are simulator resources, not API dollars.

## Error diagnosis

Task indices below are the frozen manifest's zero-based indices.

**Relational/moderate, task 4:** independent synthesis incorrectly retained
`none_of_the_above` alongside `actuator_stiction`. The three observed XOR-zero
candidate sets intersect only at `actuator_stiction`: E14's set excludes
`none_of_the_above`. Synthesis assigned 4/11 to each of those two candidates
instead of the exact 7/11 to `actuator_stiction` and 1/11 to each alternative.
That raised realized Brier by 0.396694 on this task and explains the entire
primary mean difference. Independent voting also deviated on this task, by a
smaller amount. These are observed errors, not proof of a general mechanism by
which communication prevents them.

**Coordination-trap/easy, task 6:** both acquisition conditions bought the same
four-item physical/calibration bundle, costing 4 of 6 units. E06 said polarity
was inverted. The single agent complemented the physical compatibility sets
and correctly identified the `actuator_stiction` observation regime. The team
said the bits were inverted but selected `circulation_loss`, the intersection
of the uncorrected sets, and carried that interpretation into its final report.
It had the necessary evidence; the failure was interpreting that evidence.

**Coordination-trap/moderate and hard, tasks 7 and 8:** both acquisition conditions
selected the wrong observation regime despite having enough evidence to recover
the same posterior as the full packet. Both reported `sensor_bias` instead of
`circulation_loss` on task 7, and `none_of_the_above` instead of `circulation_loss`
on task 8. Their explanations claimed to apply inversion but mapped the corrected
signatures to the wrong candidates. On task 8, the reported candidate is exactly
the intersection of the uncorrected sets; task 7 establishes a mapping error
without isolating the model's internal cause.

Those last two mistakes do not change realized Brier relative to the fixed-packet
baseline: the sampled latent fault differs from both proposed regimes, and the
two probability vectors merely exchange equal-sized masses on other candidates.
Thus a score tie conceals an interpretation error. The exact acquired-evidence
posterior exposes it. The primary metric remains realized Brier; these diagnostics
do not replace it after observing the results.

| Condition | Tasks differing from acquired-evidence oracle | Mean squared distance from that oracle | Expected Brier given full reference packet |
|---|---:|---:|---:|
| Single agent | 0 | 0.000000 | 0.504659 |
| Independent vote | 1 | 0.001033 | 0.505692 |
| Independent synthesis | 1 | 0.016529 | 0.521188 |
| Communicating team | 0 | 0.000000 | 0.504659 |
| Acquisition: single | 2 | 0.110011 | 0.614671 |
| Acquisition: team | 3 | 0.246117 | 0.750777 |

An exact posterior is not a guarantee that its leading candidate is the true
latent fault. Tasks 2, 7 and 8 sampled misleading observation regimes under the
declared generator; they were retained. This explains why the fixed-packet single
agent and team can match the oracle on all tasks yet have only six correct leaders.

## Precision and limits

There is only one development task per cell. Within-cell variances cannot be
estimated, and no confirmatory interval or statistical-significance claim is
reported. The primary improvement is concentrated in one case. It is below the
prospectively proposed 0.05 practical effect, but that comparison is descriptive,
not a newly invented pilot promotion threshold.

The frozen analysis plan requested sensitivity calculations using overall pilot
dispersion and 1.5 times that dispersion. The overall paired SD is 0.132231;
it is not an unbiased estimate of within-cell variation. For detecting a true
0.05 improvement, the existing homogeneous normal approximation gives:

| Planning SD | Approximate 95% half-width at 30 | Approximate power at 30 | Balanced task count to review |
|---|---:|---:|---:|
| Pilot overall SD: 0.132231 | 0.0473 | 54.4% | 63 |
| 1.5× pilot SD: 0.198347 | 0.0710 | 28.2% | 126 |

These are planning scenarios, not sample-size approvals or guarantees. The
original SD grid is retained in the results JSON. A synthetic coverage/power
review for skewness and rare failures remains outstanding. The pilot does not
establish that 30 evaluation tasks meet the predeclared precision/power targets.

## Verification and next step

The offline analyzer verified all 919 ledger records and their hash chain,
signed permissions/source hashes, frozen task fingerprints, exact 54-condition
coverage/order, paid-request reconciliation, token/evidence ceilings and matching
fixed evidence packets. It independently regenerated the frozen development
cases and recomputed all 54 final scores from their reports and acquired evidence.
All checks passed. Four analyzer tests cover the real completed pilot and rejection
of missing conditions, altered scores and excessive reservations, including
alterations with a newly valid hash chain.

The operational amendment allowed the user's uncapped provider key while keeping
the local $5 campaign ceiling. No provider account setting was changed. Frozen
scientific sources and historical manifests/results were not edited. The result
analyzer is a new post-pilot descriptive tool, not a pre-registered evaluation
analyzer. No further paid requests were made for this analysis.

**Evaluation remains locked:** seeds and task instances are unset, and there is
no automatic promotion. The next step is an offline precision/coverage review,
with the observed calibration mistakes documented as development findings. Any
prompt or generator revision must be a new version, retaining this pilot intact.
A future evaluation needs a separately signed allocation, fixed sample size,
analysis environment and dollar ceiling before its task seeds are generated.

## Reproduce and inspect

Run `python3 -m collective_lab.pilot_analysis_v16` from the repository root. It
uses only local files and exact enumeration; it does not contact the model
provider or generate evaluation seeds.

- [Machine-readable results](CAUSAL_V16_PILOT_RESULTS_20261203.json)
- [Complete append-only ledger](development-v16-pilot-20261202.jsonl)
- [Frozen development manifest](FROZEN_DEVELOPMENT_MANIFEST_CAUSAL_1_6_PREPARED.json)
- [Signed operational amendment](CAUSAL_V16_LOCAL_CAP_PERMISSION_20261202.json)
- [Prospective analysis plan](../CAUSAL_1_6_EVALUATION_ANALYSIS_PLAN.md)
- [Offline analyzer](../collective_lab/pilot_analysis_v16.py)
