# Sharper fixed-sample inference candidate

Prepared 3 December 2026 after the conservative Bernstein validation, before
this candidate's fresh validation grid. This records a prospective alternative;
it does not change historical sources or authorize model calls/evaluation seeds.
The primary target, score range, equal cell weights, confidence level, practical
effect and completeness/failure policy remain those of the original plan.

## Construction and fixed-sample proof

Betting-based bounded-mean inference is established in
[Waudby-Smith and Ramdas (2024)](https://academic.oup.com/jrsssb/article/86/1/1/7043257).
The construction below uses fixed mixtures. Its non-identical-distribution
justification is the explicit fixed-N argument here, not an invocation of that
paper's sequential guarantees. No anytime-valid claim is made.

As in the Bernstein amendment, set Y_hi = N D_hi/(9 n_h), so the arithmetic
mean estimates the equal-cell contrast. Write M = 2 max_h N/(9 n_h); every
transformed observation lies in [-M,M]. The target mean remains in [-2,2].

For a fixed hypothesized mean m, test the null that the average expectation
of the independent Y_i is at most m. Fix the fractions
`q = (0.01, 0.03, 0.1, 0.2, 0.4, 0.6, 0.8, 0.95)` with equal weights.
For each q define `lambda_q(m) = q/(M+m)` and
`E_q(m) = product_i [1 + lambda_q(m) (Y_i-m)]`.

When m > -M every factor is positive, since its minimum is 1-q. Independence
gives `E[E_q(m)] = product_i [1 + lambda_q(m) (E[Y_i]-m)]`.
By the arithmetic–geometric mean inequality this is at most
`[1 + lambda_q(m) (average_i E[Y_i]-m)]^N <= 1` under the null.
This permits different cell distributions and different means. It requires a
common deterministic lambda within each product and a sample size fixed before
data; adaptive bets or stopping do not inherit this proof.

The equal-weight mixture `E_plus(m) = average_q E_q(m)` therefore also has
expectation at most one. Markov's inequality makes rejection at
`E_plus(m) > 2/alpha` a test with false-rejection probability at most alpha/2.
Apply the same construction to -Y at -m to obtain E_minus(m). With alpha=0.05,
the two rejection thresholds are 40. Retain means for which both e-values are
at most 40, and intersect with [-2,2]. A union bound gives at least 95% coverage
at the single fixed N. There is no union penalty over hypothesized means: for
coverage, only rejection of the one true mean matters.

Each positive factor is `(1-q) + q (Y_i+M)/(m+M)`, hence nonincreasing in m.
This gives an interval by monotonic inversion. At m=-M the null forces all Y_i
to equal -M; the implementation handles that endpoint explicitly. Computation
uses log products and log-sum-exp, with 48 bisection steps and outward rounding.
No realized-score-dependent mixture tuning is allowed.

The interval always contains the point estimate: at that mean, AM-GM applied
to the observed factors bounds each product by one. Report the maximum distance
from the estimate to either endpoint as the conservative precision measure.
For the 0.05 target, require both endpoints within ±0.05 and do not give credit
when either target boundary lies outside [-2,2]. In simulation, monotonic tests
at the estimate ±0.05 certify the same property without per-replicate inversion.
These data-dependent candidate values locate the already-defined confidence
set; they are not separate hypothesis tests with their own false-positive claim.

## Restrictions and validation

Retain all fixed-N, independence, completeness, failure, multiplicity and
signed-release requirements in the Bernstein amendment. Never report the
narrower of this interval and the Bernstein interval on evaluation data. A
future release must name one primary rule before task seeds. The other can be
a labeled sensitivity analysis. Neither primitive validates signed task IDs.

This candidate is specified after the first candidate's validation, while all
real evaluation data are still absent. It is evaluated on fresh streams for
the same 34 synthetic distributions, with 2,000 repetitions at each of
30, 126, 288, 504, 792, 1260 and 1800 tasks. This lower replication count has
a maximum Monte Carlo standard error of 1.12 percentage points; it supports
implementation and rough power checks, not precise 80% sample-size selection.
All 238 combinations are retained; no retries to obtain favorable outcomes.

Tests compare direct products with stable log calculations, exactly enumerate
small independent non-identical null distributions to verify expected e-values
do not exceed one, check monotonicity/boundaries/sign symmetry, compare endpoint
inversion with the simulation precision certificate, and reject incomplete or
out-of-range samples. The original Bernstein candidate remains intact as a
separate fully reported conservative comparison. No simulations prove coverage
universally; the finite-sample argument and its assumptions provide the basis.
