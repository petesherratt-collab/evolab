# Evidence-selection comparison: offline development design

5 December 2026. Status: proposed experimental design, not an executable release
or a confirmatory analysis plan. Paid authorization: none. New evaluation seeds:
unset. This is the collective-intelligence strand, not evolutionary selection.
The reporting-contract subproject is complete and is not expanded here.

## Decision from the existing evidence

Do not repeat the current paid comparison unchanged. In the latest 36-task study,
both acquisition methods obtained sufficient evidence on all 36 tasks. Purchase
costs tied on 29 tasks; the team was cheaper on four and the single investigator
on three. The mean team saving was 0.388889 synthetic evidence units per task.
This descriptive development result is not established collective advantage.

A public complete-route policy, using the catalogue and buying the hard router
before the active branch, also obtained sufficient evidence on every task. It
spent 16 units per task on average, versus 14.444444 for the single investigator
and 14.055556 for the team. Both model methods beat that intentionally simple
route cost on 11 tasks. Thus the complete-route policy is a useful correctness
control but too weak to be the only deterministic comparator for efficiency.

The new audit replays 72 acquired episodes from the signed fresh-repair study;
it does not pool that study with the earlier exploratory or known-case studies.
See the [headroom report](collective_runs/CAUSAL_V16_ACQUISITION_HEADROOM_REPORT_20261205.md)
and [episode-level audit](collective_runs/CAUSAL_V16_ACQUISITION_HEADROOM_20261205.json).

## Research question and causal interpretation

Under the same evidence wallet, inference ceiling and decision opportunities,
does rotating a small team through a shared acquisition history select more
informative evidence than one continuing investigator with the same perspectives?
Does any observed gain survive comparison with a strong public-rule selector?

The treatment is a sequential multi-perspective acquisition policy. The current
single-versus-team contrast changes role framing and perspective scheduling;
it does not isolate communication, number of independent minds, or parallelism.
Both methods see the same cumulative evidence and purchase history. Do not call
this a causal test of communication alone. A later isolated communication study
would need its own same-role/same-schedule visibility treatment and cost accounting.

The information-only outcome evaluates purchases with an independent scorer;
it does not ask either model for another final diagnosis. This separates evidence
selection from the interpretation and output-assembly failures already measured.
It also avoids paying to reproduce those final-stage errors. A later end-to-end
diagnostic study is separate and cannot substitute its metric into this one.

## Comparison arms

| Arm | Information and behavior | Role |
|---|---|---|
| Continuing single investigator | All perspectives available each turn; same shared packet and history as team | Primary model comparator |
| Sequential four-perspective team | Rotate perspectives over the same decision slots; all purchases shared | Primary candidate |
| Adaptive public-rule selector | Buy the cheapest feasible dependency-complete bundle; use only acquired mappings to stop when resolved | Mandatory stronger deterministic comparator; implementation pending |
| Public complete-route selector | Buy public router if needed, then all active core diagnostics | Feasibility/correctness control; audited on existing cases |
| Random feasible bundle selector | Sample legal dependency-complete bundles without replacement under a fixed seed schedule | Negative control for whether the task rewards selection |

The adaptive comparator must handle complementary pairs and calibration/router
dependencies as bundles, not rank single observations with zero marginal value.
Tie-breaking must be fixed independently of outcomes. It may stop only from a
verified public information state. It must not use the hidden world table,
unbought mappings, oracle posterior, hindsight minimum route, or task's true fault.
Where it cannot justify a public stopping decision it must say so, not receive
oracle help. All supported classes and pressure levels must be implemented before
a paid model comparison is considered.

Exact expected-information or lookahead optimizers are not automatically fair
baselines: the current public catalogue withholds mappings until purchase. Such
an optimizer may be introduced only if its required distribution over unseen
mappings is explicitly public and available to every arm. A private-world oracle
planner, if used offline as a bound, must be labelled privileged and not called
a deployable baseline.

## Controlled resource pressure

First test the existing causal mechanisms rather than removing descriptions to
make the task obscure. Use additive information, complementary relational pairs,
and calibration/provenance dependencies as distinct structures. Retain the honest
weighted-world sampler and residual latent-fault uncertainty. Preserve all old
source files; a new experiment needs a new version and source commitment.

For the offline development screen, propose wallets at **50%, 75%, and 100%** of
the structural complete-route cost K, rounded down to integer units with minimum
one. K is fixed from the layout and all possible branches before sampling a world;
equal-cost active branches must be verified. No sampled true branch or successful
realized shortcut determines the budget. If branches differ in cost, specify a
public worst-branch normalization before using that generator. For present v1.6,
K equals its structural route cost without the historical reserve.

Pressure is a separate factor from task class and original difficulty band.
Run each policy afresh at each wallet; do not truncate old model histories and
pretend they show how a model would react to a smaller budget. Purchases remain
atomic. Reusing owned items is free, but does not buy more decision slots. All
costs are shared at the condition level, never split into unusable private wallets.

These ratios are candidate development settings, not yet frozen evaluation cells.
Before paid work, screen all class/band/pressure cells for:

- At least one affordable informative bundle and a meaningful feasible choice.
- Complementary dependencies that can actually be completed within the wallet.
- Variation in attainable information across legal policies, measured using
  weighted possible outcomes rather than cherry-picked realized faults.
- A full-budget complete route that is sufficient and affordable in every branch.
- No widespread floor where every policy buys nothing useful, and no ceiling
  where all legal policies obtain identical information.

If a cell fails, record it. Revise or reject the overall development design
before freezing evaluation; do not silently drop disappointing cases afterward.
If all cells reduce to trivial public route following, stop this paid research
direction or propose a new population with genuine cost/information alternatives.
Do not tune descriptions, noise or wallets until the team happens to win.

## Measurement contract

Let q(E) be the exact latent-fault posterior given the purchased observations,
and q(F) the posterior given the complete catalogue. The evaluator must verify
the existing reference packet equals that full-catalogue posterior. Define
selection gap:

**G = sum over candidates of (q(E) - q(F))².** Lower is better; zero means the
packet retains all information relevant to this posterior on that realized case.
It does not mean the latent fault is certain or the most likely label is true.
G lies in [0, 2]. Under the declared model, its expectation measures the excess
Brier risk of the acquired-information Bayes report versus the full-information
Bayes report. A realized intermediate gap need not decrease after every purchase;
do not use that as a monotonic stopping rule.

Only the evaluator computes these posteriors after acquisition. No oracle score,
progress signal or proposed next purchase is returned to a policy. Evaluator
source checks and independent reference calculations are required before use.

Proposed primary estimand: within each task, average **G(single) - G(team)** across
the three frozen pressure levels, then average task blocks with equal class/band
weights. Positive favors the team. The comparison with the adaptive public-rule
selector is a required benchmark reported separately; a team beating only a weak
route policy does not establish a useful multi-agent benefit.

Report the full quality/cost frontier, not a post-hoc dollar conversion of evidence:

- Gap, sufficient-packet fraction and failures for every arm/cell.
- Synthetic evidence spend, unused budget, denied bundles and stop reasons.
- Actual provider dollars, tokens, calls and wall time separately; deterministic
  compute is measured too. Synthetic evidence units are not API dollars.
- First and final purchase states; hindsight sufficient-prefix diagnostics are
  clearly distinguished from a deployable stopping policy.
- All assigned tasks, not just successful or information-sufficient episodes.

Evidence cost is a secondary efficiency outcome. Lower cost with worse information
is a tradeoff, not an unconditional win. Do not condition the primary analysis on
both arms becoming sufficient. A future efficiency claim requires an independently
prespecified quality noninferiority margin as well as a cost advantage; no such
margin or claim is approved by this draft.

For a future primary analysis assign **2** to failed conditions: invalid action,
over-budget attempted purchase, unsupported execution, provider failure or
budget-blocked condition. Preserve the actual packet and raw gap separately for
diagnosis. A valid explicit early stop with little evidence receives its actual
gap, not a hidden correctness penalty. Automatic retries and fallback policies
are zero. A campaign interruption triggers reconciliation and a prespecified
resume policy, not a fresh rerun that discards its first outcome.

## Matching and allocation

Proposed model caps: six acquisition decisions, at most 30,000 total tokens and
1,800 completion tokens per request, using the same pinned model/provider/settings
in both model arms. Unlike the historical runner there is no final-call token
reservation or paid diagnosis. This needs a new acquisition-only implementation;
the existing frozen runner is not changed. Compare equal caps, not claims of
equal realized compute. Stop when finished; no padding calls.

Counterbalance model-arm order, and rotate starting perspectives on the team;
the single investigator receives the same full perspective charter. Independent
runs must not see results from another method or pressure level. Same sampled task
world within a task block, with independent histories. Sample future worlds under
the generator's declared weights without filtering for faithfulness, errors,
team wins, or realized difficulty. Development and evaluation populations must
have explicit distinct seed domains.

## Precision, cost and release gates

This is not permission to generate evaluation seeds or buy more calls. Finish
these sequential gates:

1. **Offline feasibility:** implement the adaptive and random public selectors,
   pressure runner and independent acquisition scorer on existing development
   layouts. Test candidate bundles, budgets, replay and all-outcome correctness.
   Produce class/band/pressure quality/cost tables with no paid model inference.
2. **Design decision:** retain or reject the population based on affordable useful
   choices and discriminating information/cost curves, not on model advantage.
   Freeze public disclosure, failure policy, primary estimand, meaningful effect
   and precision requirements. The proposed mean-gap improvement threshold is
   0.05 with 95% interval half-width target 0.05; these are design proposals,
   not retrospectively applied success rules for the completed studies.
3. **Bounded pilot, only if justified:** prepare a separate signed plan, source
   check, task schedule, request count and explicit dollar ceiling. Estimate cost
   from then-current provider prices and actual prompt sizes; historical dollar
   totals are not a reservation bound. No automatic promotion from this pilot.
4. **Evaluation planning:** use task-blocked precision simulations and sensitivity
   to rare errors before choosing sample size. The three pressures and all arms
   are repeated measurements, not extra independent tasks. The existing bounded
   fixed-sample interval is a candidate requiring validation for this new block
   construction; normal/t intervals alone are insufficient justification for
   rare-event precision. If affordable N cannot resolve the chosen effect, stop
   or label a smaller study exploratory in advance. Do not assume 30 or 36 suffice.
5. **Evaluation release:** freeze the new analysis/precision plan before generating
   evaluation seeds, then separately authorize a bounded launcher. No sequential
   optional stopping for a favorable result, no substitution of a secondary arm
   as primary, and no reuse of completed campaign spending permissions.

The immediate next step is gate 1, **offline feasibility**. This document and the
historical headroom audit complete the design step; they do not implement or
authorize the subsequent pilot or evaluation.
