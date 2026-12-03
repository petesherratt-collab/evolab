# Offline precision and coverage review

3 December 2026. **Completed 3,120,000 synthetic studies with zero provider
requests and $0 additional API spending.** The completed nine-task pilot was
reverified. No evaluation seeds, tasks, permissions or model runs were created.

**Recommendation: do not release a confirmatory evaluation under the current
approximate interval.** Thirty tasks have inadequate power in plausible smooth
scenarios, and rare-error scenarios expose severe undercoverage that a larger
sample does not reliably cure across the tested grid. The next step is a
prospective revision of the inference/decision rule and another offline
validation. A small paid study could instead be explicitly exploratory, but it
must not be described as meeting the current confirmatory targets.

## What was tested

The frozen primary outcome remains paired realized Brier difference:
independent-synthesis loss minus communicating-team loss. A positive population
mean favors communication. The target is the equal mixture of nine class/band
cells, not a task-weighted mean when cell counts differ.

The scenario plan was written before these simulations, after observing the
development pilot. It is a documented stress review, not a pre-pilot
preregistration or an estimate of the agents' actual error distribution.
There are 26 scenarios, each evaluated at 30, 36, 63, 126, 288 and 792 tasks,
with 20,000 independent repetitions per scenario/allocation: 156 combinations.
Every synthetic paired difference lies in the allowed range [-2,2].

The 30-task allocation has four observations in each diagonal cell and three
in the other six cells, exactly as proposed in the existing plan. Other sample
sizes are balanced. The scenario families include:

- Uniform bounded differences with SD 0.10, 0.20, 0.30, 0.50, the pilot's overall
  paired SD 0.132231, and 1.5 times that SD, 0.198347.
- Rare positive or negative jumps of 1.8 with probabilities 1% and 5%, plus
  independent uniform noise of ±0.005. The centering gives an exact known mean.
- Mostly exact ties with occasional differences of 0.45.
- Different means and variances across cells, and a separate scenario where
  only one cell varies and carries the whole nonzero effect.

Each family includes a zero-effect scenario and a mean effect of +0.05. For
mostly-tied scores, the null uses symmetric rare wins/losses and the alternative
uses rare positive wins; these are separate known distributions, not a location
shift. The fixed targets remain 95% intervals, 0.05 half-width, and approximately
80% power to detect a true +0.05 effect against zero. Proving an effect exceeds
0.05 is a different, stronger claim and is also recorded separately.

The simulator applies the frozen Welch–Satterthwaite stratified t formula. When
all observed within-cell variances are zero, it makes no t-based claim. Results
report interval availability, coverage conditional on availability, and the
proportion both available and covering the truth. A separately labeled sensitivity
uses the full [-2,2] range when the t interval is unavailable; missing intervals
are never silently removed from the power denominator. The existing bounded
Hoeffding interval is also evaluated.

## Sample size under smooth errors

The table shows the chance that the lower endpoint exceeds zero when the true
effect is +0.05. Coverage in these two smooth families stays close to 95%.
These results validate those scenarios only, not the real population.

| Tasks | Power at pilot overall SD | Power at 1.5× pilot SD | Median half-width at pilot SD | Median half-width at 1.5× SD |
|---|---:|---:|---:|---:|
| 30 | 45.8% | 22.0% | 0.0525 | 0.0788 |
| 36 | 57.5% | 28.9% | 0.0457 | 0.0687 |
| 63 | 83.5% | 49.8% | 0.0335 | 0.0502 |
| 126 | 98.9% | 79.4% | 0.0233 | 0.0350 |
| 288 | 100.0% observed | 98.9% | 0.0153 | 0.0230 |
| 792 | 100.0% observed | 100.0% observed | 0.0092 | 0.0138 |

At 30 tasks, only 35.5% of pilot-SD repetitions meet the half-width target;
at 1.5× SD, just 0.24% do. Median half-width alone is not a guarantee that a
particular study will meet the target. At 126 tasks, the 1.5× scenario's 79.4%
power is close to, but does not establish achievement of, 80%.

These small-sample stratified simulations are less optimistic than the earlier
homogeneous normal approximation, which gave 54.4% and 28.2% power at 30. The
earlier calculation was explicitly a planning approximation; its historical
report is retained unchanged.

## Rare errors break the approximate interval

Consider the zero-effect stress distribution
`D = 0.018 - 1.8 × Bernoulli(0.01) + Uniform(-0.005, 0.005)`.
Its true mean is exactly zero and its SD is approximately 0.1791, below the
1.5× pilot-SD stress input. Most scores show a small advantage, counterbalanced
by an infrequent large loss. The small continuous noise prevents the
zero-observed-variance safeguard from catching a study that misses the rare loss.

| Tasks | False positive-benefit claims with true mean zero | Actual coverage of the nominal 95% interval |
|---|---:|---:|
| 30 | 73.76% | 26.25% |
| 36 | 69.47% | 30.53% |
| 63 | 53.09% | 46.90% |
| 126 | 28.27% | 71.69% |
| 288 | 5.50% | 94.19% |
| 792 | 6.74% | 92.46% |

For a 30-task study, the exact chance of missing every rare loss is
`0.99^30 = 73.97%`, independently explaining the simulated 73.76% false-benefit
rate. The analogous checks through 126 tasks agree within Monte Carlo error.
At larger samples, underestimating the frequency and variance of the rare losses
can still produce overconfident conclusions. Coverage is not monotonic on this
grid, so choosing the apparently favorable 288-task point would not establish
a generally valid method.

These figures are deliberately severe synthetic stress results. They are not
claims that our agents have a 1% failure rate or that the true pilot effect is
zero. They demonstrate why estimating sample size from an overall SD is
insufficient without checking the score distribution and interval behavior.
High apparent detection rates in these invalid scenarios are not evidence of
useful power. The mirror-image rare-positive scenarios are retained in the full
results, including erroneous negative conclusions.

Other checks also matter. When all variability is concentrated in one cell,
30-task null coverage is only 92.52%. Under mostly tied scores with occasional
positive wins, 63-task coverage is 91.99% despite an apparent detection rate of
84.74%. Thus neither an 80% detection rate nor a narrow interval is enough on
its own to validate the design.

## The distribution-free check is honest but too wide

The existing Hoeffding interval covered the true mean in all simulated studies
and made no positive-effect claims. That observed 100% does not prove universal
coverage; the bound's guarantee rests on independent tasks and the specified
[-2,2] range. It illustrates how conservative the current bound is.

Its untruncated half-width is 1.0010 at 30 tasks, 0.4840 at 126 and 0.1930 at
792, all far above 0.05. Under the same balanced allocation and range-only bound,
the 0.05 target would require 11,808 tasks. This is a property of this conservative
bound, not a universal minimum sample size or a recommendation to buy that run.
Potentially sharper finite-sample methods need a prospective specification and
validation before use; they cannot be substituted after evaluation outcomes.

## Costs and operational decision

For scale only, multiplying the completed pilot's actual total cost per task
by sample size gives the following historical-cost extrapolation for all six
conditions. These are not current price quotes, reserved budgets or guarantees;
token use and provider prices may differ in a future run.

| Tasks | Approximate cost at pilot usage/prices |
|---|---:|
| 30 | $6.09 |
| 36 | $7.30 |
| 63 | $12.78 |
| 126 | $25.57 |
| 288 | $58.44 |
| 792 | $160.70 |

Spending more under the current approximate rule does not address the rare-error
validity problem. No sample size is approved here. The next useful work is to
specify a defensible inference rule before another paid confirmatory study.
If the immediate purpose instead becomes discovering more failure modes, a
balanced 36-task exploratory study offers four examples per cell; its precision
limitations must be recorded before seed generation. It would not replace or
retroactively validate a confirmatory evaluation.

The completed pilot's interpretation errors remain development findings. No
prompt, generator, primary outcome or historical record was changed by this
review. Evaluation seeds remain unset. A later release still requires a signed
allocation, fixed sample size, analysis code/environment, model/provider settings
and dollar ceiling. No provider account settings were changed.

## Verification and reproduction

Twelve tests passed across the new simulation tests and existing precision tests.
The vectorized computation matches the frozen scalar interval on 36 generated
examples across three allocations. Tests also cover exact zero variance, equal
cell weights, bounded scenario support, known means, missing-interval handling,
and reproducible random streams. An additional output audit checked all 156
combinations, distinct stream seeds, finite results, allocation totals, source
hashes and the analytic rare-event cross-check.

Each reported rate has 20,000 repetitions unless explicitly conditioned on
interval availability. The largest unconditional Monte Carlo standard error is
0.354 percentage points, approximately ±0.69 points for a 95% simulation-error
margin. Counts, denominators and estimated Monte Carlo standard errors are saved
for every rate. This quantifies simulation noise only, not uncertainty about
whether a synthetic scenario describes actual model behavior. Rates observed
as 0% or 100% are finite-simulation observations, not exact probability claims.

The environment was Python 3.12.3, NumPy 1.26.4 and SciPy 1.11.4. Each scenario
and allocation has its own SHA-256-derived seed in an explicit offline namespace,
using PCG64 and fixed batches of 500. These streams generate paired score
differences only; they never call the experimental task generator for evaluation
or contact a provider. Pilot verification regenerates only the already-frozen
development cases.

The committed plan binds the simulation source, tests, original precision code,
analysis-plan document, pilot-results hash and runtime versions. To reproduce
in a separate checkout with the pinned dependencies, move the existing results
JSON aside there and run `python3 -m collective_lab.precision_review_v16 run`.
The runner refuses changed plan inputs and refuses to overwrite existing results.
Historical pilot artifacts are intentionally retained in their original state;
this report and the new review JSON record completion of the previously pending
simulation review.

- [Fixed simulation plan and all 26 distributions](CAUSAL_V16_PRECISION_SIMULATION_PLAN_20261203.json)
- [All 156 simulation results](CAUSAL_V16_PRECISION_REVIEW_20261203.json)
- [Completed pilot report](CAUSAL_V16_PILOT_REPORT_20261203.md)
- [Original prospective analysis plan](../CAUSAL_1_6_EVALUATION_ANALYSIS_PLAN.md)
- [Simulation implementation](../collective_lab/precision_review_v16.py)
- [Simulation tests](../tests/test_precision_review_v16.py)
- [Pinned simulation dependencies](../requirements-precision-review-v16.txt)
