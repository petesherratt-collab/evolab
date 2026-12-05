# Acquisition experiment revision v2 — offline development

This replaces the proposed unchanged v1.6 budget-pressure pilot as the next
candidate design. It does not replace historical experiments or their results.
Status: development specification and finite-model feasibility prototype only.
No live launcher, evaluation seeds, model calls, spending authorization or automatic
promotion. The evolutionary-strategy programme remains a separate strand.

## Revision and question

The previous screen found equal expected information from cheapest-first and
random choices in all 18 additive/relational cells. The revision changes the
available information, dependencies and prices, rather than only the wallet.

The research question remains whether a sequential team selects evidence better
than a continuing single investigator under matched caps. A deterministic exact
planner is now an explicit attainable-quality benchmark. A team cannot beat its
expected quality under this same finite public model and action budget; any claim
to do so signals sampling variation or a bug. The practical questions would be
how closely each model policy approaches that benchmark, whether it beats simpler
public heuristics, and at what evidence and inference cost. No team advantage is
assumed when constructing the tasks.

## Completely disclosed model

Each task has five equally likely latent faults F and one observation regime R.
R agrees with F with probability 0.8, and equals each other candidate with
probability 0.05. All remaining nuisance variables and their probabilities are
public. Every candidate-to-output partition, noise rate, dependency, price and
equation is disclosed before acquisition. Only realized observations cost money
to obtain. This is a deliberate change from v1.6's purchase-only mappings.

The same public specification can be supplied to a single investigator, a team,
the heuristics and the exact planner. The planner enumerates possibilities from
that specification; it receives no selected hidden world or privileged answer.
The runtime must never hand the realized world to any policy. Public code or
equivalent calculation tools must be equally available under a future model-arm
tool policy, which must be fixed before a paid release. A machine-readable model
can make the task easy for deterministic planning; that is a legitimate outcome,
not a reason to withhold rules from competing methods.

## Distinct causal mechanisms

| Family | Purchases and dependencies | Meaningful choice |
|---|---|---|
| Direct | Noisy binary screen, exact binary test, exact three-category test, exact five-category panel; measurements independent conditional on R | Trade cheap uncertain information against more discriminating measurements and adapt to the observed partition |
| Complementary | Three reference/trace pairs with moduli 2, 3 and 5; reference is an independent uniform pad, trace is pad plus category modulo its modulus; binary pair also has noise | Each individual member has zero marginal information; compare the joint value and total cost of pairs, including a complete regime pair |
| Source check | Cheap cached regime, freshness check, physical reading masked by a calibration offset, and calibration measurement | Decide whether to inspect freshness, trust the marginal cache, or preserve money for the reliable physical route |

For direct tests, the public partitions in candidate-index order are:
`[0,0,0,1,1]`, `[0,1,0,1,0]`, `[0,0,1,1,2]`, and `[0,1,2,3,4]`.
Only the first has a bit-flip nuisance. For complementary pairs, the partitions
are the first, third and fourth of those lists. Decode `(trace-reference) mod m`.
The ternary/five-way pairs are a deliberate extension of the previous XOR family;
the defining causal structure remains joint information with uninformative members.

For source checks, freshness S is Bernoulli with the disclosed probability; stale
cache values come from an independent uniform proxy Z. The cache is R if S=1 and
Z otherwise. Calibration C is an independent fair bit, physical output is
`(R+C) mod 5`, and the calibration test reveals C. A physical reading alone can
carry partial information; do not pretend it is useless until calibrated.

## Fixed development profiles, prices and wallets

Use four explicitly enumerated profiles per family; rotate candidate labels by
profile only to avoid relying on one spelling/order. No hidden world is selected
and no evaluation seed is generated for the offline screen. The profiles are
defined before running the new policy comparison; do not resample or silently
change them in response to its results.

| Profile | Direct costs: noisy / binary / ternary / full | Pair costs: noisy / ternary / full | Flip probability | Fresh probability | Source-check cost |
|---|---|---|---:|---:|---:|
| 0 | 1 / 2 / 3 / 6 | 2 / 3 / 6 | 0.25 | 0.25 | 1 |
| 1 | 1 / 2 / 3 / 6 | 2 / 3 / 6 | 0.40 | 0.50 | 1 |
| 2 | 1 / 3 / 2 / 6 | 3 / 2 / 6 | 0.25 | 0.75 | 2 |
| 3 | 1 / 3 / 2 / 6 | 3 / 2 / 6 | 0.40 | 0.50 | 2 |

Pair members cost (1,1)/(1,2)/(3,3) in profiles 0–1 and
(1,2)/(1,1)/(3,3) in profiles 2–3. Cache costs 1, physical 4 and calibration 2.
Flip probability is unused in the source-check family. These are sensitivity
profiles, not independent evidence of model efficacy or difficulty labels.

Wallets are **3, 4 and 6 units**: low, medium and full-reference budgets. The old
75% convention is replaced by an explicitly fixed integer middle budget. A
six-unit reference route always identifies R, while spending all six need not be
optimal. In the direct family two exact partitions together cost five and resolve
R. The reference route is a feasibility control, never called the minimum cost.
Higher wallets are controls for opportunity cost and stopping, not a guarantee
that all policies will achieve full information.

## Comparators and action rules

All purchases reveal only paid observations. Costs add, owned items are free,
and an unaffordable atomic bundle cannot partially execute. At most six purchased
items exist in any task, so an exact sequential planner needs at most six purchase
decisions. A later model runner must explicitly account for a finish response;
the offline `purchase_batches` field is not an LLM request count.

1. **Cheapest package:** buy the cheapest remaining affordable public package,
   breaking ties by the fixed item-index order, until resolved or no package fits.
2. **Random feasible package:** uniformly choose among the same packages, with
   the same stop rule. Integrate this random policy exactly offline, without seeds.
3. **Bundle-aware gain per cost:** compute immediate expected Brier-risk reduction
   per unit cost from public beliefs, considering all affordable pairs of items
   and the standard packages. This prevents a one-item greedy baseline being
   artificially defeated by zero-marginal complementary observations.
4. **Exact public planner:** dynamic programming over every affordable single
   item and stop decision, using the public distribution; optimize expected final
   information, then expected spend, then purchases. Sequential choices can mimic
   any atomic package, with no fewer observations available. This is an expected
   finite-task optimum, not an oracle that sees future outcomes.

Standard packages are single items for direct tests; complete pairs for
complementary tests; and individual source-check items plus cache+freshness and
physical+calibration bundles. They are explicit action-library restrictions for
the two simple controls. No irrelevant evidence is added merely to weaken random
selection. Future model arms may buy any affordable subset; the exact planner
then remains the quality ceiling, while the heuristic restrictions must be
disclosed in interpretation. Local planner compute and provider inference cost
are distinct resources; optimal quality is not a claim of optimal wall time.

## Scoring and scientific claims

Keep the acquisition gap `sum_c (q(E)[c]-q(F)[c])²`, averaged over the declared
worlds, where q(F) is the full-catalogue posterior. The independent noise remaining
between R and F means even complete evidence is not certainty about the fault.
Report quality, sufficient-packet probability, evidence spend and purchases
separately. Do not invent a dollar conversion of evidence units or an arbitrary
weighted quality/cost score after viewing results.

For the proposed future model comparison, the primary direction stays
single-minus-team gap, task-blocked and averaged over frozen wallet cells.
Regret relative to the exact public planner and comparisons to gain-per-cost are
additional prespecified outcomes. A lower spend with worse quality is a tradeoff.
All failures remain in the assigned population; retain the prior proposed
non-answer penalty and explicit operational failure labels in any released plan.

The current twelve profiles and three budgets give **36 development cells**, not
36 fresh evaluation tasks. All public probabilities are integrated, rather than
filtering for a realized mistake, faithful regime or team win. An offline gap
between policies demonstrates a decision opportunity under this model only; it
does not show an LLM can exploit it or that a collective is useful.

## Acceptance and stopping rule

Check probability mass, uniform fault priors, full-reference resolution, posterior
gap identities, complementary zero-singleton/joint information, provenance and
calibration dependencies, atomic budgets and exact planner dominance. Require
some quality distinction between policies in each family, informative affordable
acquisitions, and cost/quality tables that expose full-budget ceilings and losses.
Publish all cells, including ties and cases where the cheapest rule is competitive.
Do not require the proposed team to win: no LLM is called in this screen.

If the model is correct and this neutral screen passes, label it a mechanically
usable development benchmark, not a promoted evaluation. Next prepare a separate
fixed analysis/precision plan and bounded pilot proposal only if the question of
model policy performance remains useful. Freeze tools, model/provider/settings,
failure rules, population sampling, primary contrast, meaningful effect, sample
size rationale and dollar ceiling before generating evaluation seeds. The earlier
completed campaign budgets do not authorize new calls.

If exact planning is the right operational solution, use it. Do not progressively
hide public information or enlarge the problem solely to force an LLM advantage.
No paid experiment follows automatically from this revision.
