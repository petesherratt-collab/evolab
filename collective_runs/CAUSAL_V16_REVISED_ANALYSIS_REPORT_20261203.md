# Revised analysis method and validation

3 December 2026. **Implemented and validated a new fixed-sample confidence
interval that retains protection against unobserved rare errors.** The recommended
primary candidate is the fixed-mixture method specified in
[CAUSAL_1_6_FIXED_MIXTURE_ANALYSIS.md](../CAUSAL_1_6_FIXED_MIXTURE_ANALYSIS.md).
It preserves the paired realized Brier outcome and equal weighting of the nine
task-class/difficulty cells. No pilot results, generators or historical signed
plans were overwritten. No evaluation seeds or tasks were generated.

This work used **3,536,000 additional simulated studies, 26 passing unit tests,
and 48 exact binomial checks**, with **zero provider requests and $0 API spending**.
The earlier 3.12-million-study review is a separate retained artifact.

## What changed

The old t approximation could become overconfident when rare losses were absent
from a small study. The new rule uses the fixed possible score range, rather
than assuming the observed variance captures every important failure mode.
It returns a confidence interval even for constant observed scores, with a
nonzero allowance for unseen outcomes.

All sample counts must be fixed before the study, and every task must finish
under the frozen failure policy. There is no permission to stop when significant,
extend until significant, replace difficult tasks, or tune the method on evaluation
outcomes. Independent tasks are required; the paired conditions within each task
may be dependent. Neither this code nor the theoretical bound can verify provider
independence or repair an adaptively changing experimental population.

The primary claim remains communication versus independent synthesis. Comparison
with the single agent remains secondary; this revision does not turn the pilot's
nine team/single ties into evidence of a team advantage.

## Two documented candidates

First, an empirical Bernstein interval was implemented using the independent,
not-necessarily-identical case of [Maurer and Pontil, Theorem 11](https://arxiv.org/pdf/0907.3740#page=4).
The two-sided calculation includes an explicit allowance for unseen outcomes.
Our weighting transformation preserves the equal-cell estimand for both balanced
allocations and the original unequal 30-task allocation.

That candidate was validated on 34 distributions, nine sample sizes and 10,000
repetitions each: **3,060,000 simulated studies**. Its minimum observed coverage
was **99.88%**, with a maximum observed null false-benefit rate of **0.08%**.
However, it was expensive in statistical precision: at the pilot's overall
SD it needed 1,260 tasks on the tested grid to exceed 80% power, and at 1.5×
that SD it needed 1,800. Even with zero variance, its 0.05 half-width allowance
cannot be reached below 819 balanced tasks. These are properties of this
conservative bound, not universal lower bounds on safe inference.

A sharper fixed-mixture candidate was then specified, before a fresh validation
grid. Bounded-mean betting inference is established in
[Waudby-Smith and Ramdas (2024)](https://academic.oup.com/jrsssb/article/86/1/1/7043257).
Our fixed-N implementation uses the explicit independence/AM-GM/Markov argument
in the new specification; it does **not** import a sequential guarantee from
that paper for unequal-mean strata. This is a statistical calculation, not a
financial bet or expenditure.

The formula and mixture weights were fixed before its simulations. We retained
the Bernstein method and results instead of editing them. Selection between
these candidates occurs here on synthetic development evidence, before any
real evaluation data. A future evaluation must name one primary rule in its
signed release; it must never report whichever interval looks narrower or more
favorable on evaluation results.

## Recommended fixed-mixture rule

For each task in cell h, transform its paired score difference D into
`Y = N D/(9 n_h)`. The ordinary mean of Y then equals the desired equal-cell
estimate. The known support radius is `M = 2 max_h N/(9 n_h)`.

At a hypothesized mean m, form eight products of positive factors
`1 + q (Y-m)/(M+m)`, using the fixed fractions
`q = (0.01, 0.03, 0.1, 0.2, 0.4, 0.6, 0.8, 0.95)` and average those products.
Under the null that the average expectation is at most m, this mixture has
expectation at most one: independence factors the expectation, and AM-GM bounds
each product by the Nth power of its mean factor. Thus rejection above 40 has
false-rejection probability at most 2.5%. Repeat with -Y and -m for the other
tail. The non-rejected means form a two-sided interval with at least 95% coverage
under these assumptions. The full argument, including unequal cell means,
is in the linked specification.

This argument is for a **single fixed sample size**. No anytime-valid claim is
made. The mixture never adapts to the observed outcomes. Numerical calculations
use log products, log-sum-exp, monotonic inversion and outward rounding. A
zero-variance sample does not automatically produce a benefit claim.

The conservative precision measure is the maximum distance from the estimate
to either endpoint; both must be within 0.05. Boundary clipping does not count
as reaching this target. A lower endpoint above zero supports benefit; a lower
endpoint above 0.05 supports an effect larger than the practical threshold.
An interval crossing zero is not evidence of equivalence.

## Fixed-mixture validation results

The full grid retained all 34 distributions from the Bernstein validation,
including the original 26 scenarios and eight challenges with rarer 0.1% tails,
full-range ±2 outcomes and constant scores. It used fresh independent random
streams, seven sample sizes and 2,000 repetitions each: **476,000 studies**.

Across all 238 combinations, the minimum observed coverage was **99.55%**.
Among zero-effect scenarios, the maximum false-benefit rate was **0.25%**, and
the maximum two-sided false-exclusion rate was **0.30%**. These are simulation
observations, not exact probabilities or proof of universal coverage. The
mathematical argument supplies the coverage basis; simulations check behavior
and implementation under selected distributions.

In the original 1%-rare-loss, zero-effect stress case, the old method falsely
claimed benefit in 73.76% of 30-task studies. The revised method made no such
claims in its 2,000 new 30-task repetitions. At 1,260 tasks the revised observed
false-benefit rate was 0.25%, still below the per-tail error allowance. The old
and new estimates use different simulation streams and replication counts.

The following table reports the probability of a positive-effect claim when
the true mean improvement is +0.05. It does not report the stronger claim that
the effect exceeds +0.05.

| Tasks | Uniform, pilot SD | Uniform, 1.5× pilot SD | Rare 1% downside | Uneven cells | Uniform, SD 0.50 |
|---|---:|---:|---:|---:|---:|
| 30 | 0.0% observed | 0.0% observed | 0.0% observed | 0.0% observed | 0.0% observed |
| 126 | 0.0% observed | 0.25% | 0.0% observed | 0.3% | 1.45% |
| 288 | 82.8% | 59.05% | 46.85% | 42.65% | 8.1% |
| 504 | 100.0% observed | 98.95% | 86.35% | 92.55% | 17.4% |
| 792 | 100.0% observed | 100.0% observed | 98.4% | 99.9% | 33.3% |
| 1,260 | 100.0% observed | 100.0% observed | 100.0% observed | 100.0% observed | 58.75% |
| 1,800 | 100.0% observed | 100.0% observed | 100.0% observed | 100.0% observed | 82.05% |

At 288 tasks, both smooth pilot-SD scenarios met the 0.05 precision target in
all repetitions, but power in the 1.5× scenario was only 59.05%. Narrow intervals
and power are different requirements. In the rare-downside alternative, only
22.05% of 288-task studies met the precision target; at 504 tasks this rose to
99.5%. Higher-variance cases still need substantially more data. In the full-range
±2 alternative, even 1,800 tasks gave only 1% observed power. No sample size
on this grid meets an 80% target uniformly over every allowed distribution.

The pilot's overall SD is a sensitivity input, not an estimate of within-cell
variance from repeated tasks. No claim is made that 288 or 504 tasks is sufficient
for the actual model population. The 2,000-repetition grid has a maximum rate
standard error of 1.12 percentage points, approximately ±2.2 points for a 95%
Monte Carlo margin near a 50% rate. The saved results give rate-specific standard
errors. This does not include uncertainty about which distribution describes
actual model behavior.

## Exact and implementation checks

All **26 unit tests passed**, including:

- Direct product versus stable log-mixture calculations; exact enumeration of
  small independent non-identical nulls with different individual means.
- Monotonicity, boundary hypotheses, sign symmetry, outward numerical inversion,
  and agreement between endpoint inversion and the simulation precision test.
- Preservation of equal cell weights, known support and two-tail error allocation;
  rejection of missing/extra tasks and invalid/out-of-range scores.
- The original scalar/vectorized precision checks and both revised methods'
  zero-variance behavior.

An additional **48 exact binomial checks** enumerate homogeneous two-point null
distributions without simulation, across probabilities 0.1%, 1%, 5% and 50%,
both tail directions, and six balanced sample sizes. The largest exact positive
false-claim probability was **0.1561%**, below the 2.5% one-tail allowance.
Expected e-values were one to within approximately 9.5e-13 in log scale.
These checks exclude continuous jitter and are not presented as exact versions
of the noise-added simulation scenarios.

Every simulation grid is complete, with unique per-combination seeds, its
declared allocation and replication counts, recorded source/runtime hashes,
and no favorable-result reruns. The Bernstein run also reverified the completed
pilot and the original unset evaluation seeds. The fixed-mixture grid and exact
checks are entirely synthetic and have no provider client.

## Practical decision

**Use the fixed-mixture rule for the next prepared analysis release.** Keep
Bernstein as a conservative secondary check. This addresses the statistical
validity defect under the stated assumptions; it does not manufacture power
from a small study or establish an advantage of collective reasoning.

Historical-cost extrapolations for all six conditions, using the completed pilot's
actual cost per task, are $7.30 for 36 tasks, $58.44 for 288, $102.26 for 504,
and $365.22 for 1,800. These are planning arithmetic, not current provider quotes,
guaranteed bills or authorized budgets. No account balance was queried or changed.

The economical next experiment is a **balanced 36-task exploratory study**, four
tasks per cell, to learn more about failure modes and variability. Its purpose
must be declared before new seeds; it cannot be presented as a powered
confirmation. A larger confirmatory study needs an explicit choice of variance
assumptions, fixed sample size and dollar ceiling. The expensive 1,800-task
scenario is not automatically recommended or approved.

No paid run, evaluation seed generation, automatic promotion or change to the
current model-execution launcher occurred. The prepared analysis record has no
chosen sample size and authorizes $0. A future signed campaign release must
bind task identities, allocation, failure/completeness checks, method/settings,
environment and spending ceiling before generating evaluation seeds.

## Artifacts and reproduction

- [Recommended method specification](../CAUSAL_1_6_FIXED_MIXTURE_ANALYSIS.md)
- [Signed prepared analysis record](CAUSAL_V16_FIXED_MIXTURE_ANALYSIS_PREPARED_20261203.json)
- [Recommended interval implementation](../collective_lab/betting_precision_v16.py)
- [Fixed-mixture validation plan](CAUSAL_V16_FIXED_MIXTURE_VALIDATION_PLAN_20261203.json)
- [All fixed-mixture simulation results](CAUSAL_V16_FIXED_MIXTURE_VALIDATION_20261203.json)
- [Exact binomial checks](CAUSAL_V16_FIXED_MIXTURE_EXACT_CHECK_20261203.json)
- [Conservative Bernstein specification](../CAUSAL_1_6_ROBUST_ANALYSIS_AMENDMENT.md)
- [Conservative validation plan](CAUSAL_V16_ROBUST_ANALYSIS_VALIDATION_PLAN_20261203.json)
- [All conservative simulation results](CAUSAL_V16_ROBUST_ANALYSIS_VALIDATION_20261203.json)
- [Pinned dependencies](../requirements-precision-review-v16.txt)

Use Python 3.12.3, NumPy 1.26.4 and SciPy 1.11.4. To reproduce in a separate
checkout, preserve then move aside the relevant output JSON there and run
`python3 -m collective_lab.betting_precision_review_v16 run`,
`python3 -m collective_lab.robust_precision_review_v16 run`, or
`python3 -m collective_lab.betting_exact_check_v16` as appropriate. Runners refuse
to overwrite existing output; simulation runners verify their fixed plans.
Do not rerun real model requests to reproduce these offline calculations.
