# Prospective robust analysis amendment

Prepared 3 December 2026 after the development pilot and initial precision review,
before this candidate's validation grid and before any evaluation seeds.
This is an offline method specification. Execution authorization and spending
remain zero. It does not overwrite the original signed analysis plan; adoption
requires a new signed evaluation release explicitly naming this amendment.

## Reason for the revision

The original stratified t interval undercovered severely for rare, large errors.
A small estimated variance could be evidence of an unobserved tail rather than
proof of precision. Keep the original scientific target and replace that
approximation with a fixed-sample finite-sample bound. No success threshold,
outcome, population weight, score range or failure policy is relaxed.

## Statistical rule

Use the empirical Bernstein inequality for independent, not necessarily
identically distributed bounded variables in Maurer and Pontil (2009),
[Theorem 11](https://arxiv.org/pdf/0907.3740#page=4). Apply it to both tails,
with error allowance alpha/2 for each, after rescaling the known support.
It bounds error using sample variance plus a positive finite-sample term.

The following is our adaptation for the nine-cell estimand. Let n_h be the
prespecified count in cell h, N the total, and D_hi the paired realized Brier
difference in [-2,2]. Define a_h = N/(9 n_h), and Y_hi = a_h D_hi. Then
the ordinary average of all Y values is exactly the equal-cell estimate,
and its expectation is the intended equal-cell population contrast even for
unequal cell counts. The transformed observations remain independent and lie
in the common interval [-2 max(a_h), 2 max(a_h)].

Set R = 4 max(a_h). Let s_Y² be the ordinary sample variance of all N transformed
observations, including differences between cell means. Do not replace it by
the smaller within-cell variance: the cited inequality is applied to the full
transformed vector. For alpha = 0.05, define

`r = sqrt(2 s_Y² log(4/alpha) / N) + 7 R log(4/alpha) / (3 (N-1))`.

The primary interval is `[estimate-r, estimate+r]` intersected with [-2,2].
The two one-sided failures have total probability at most alpha under the
stated assumptions. The log(4/alpha), rather than log(2/alpha), accounts for
both tails. At zero observed variance the second term remains; never produce
a zero-width interval or infer there are no unseen failures. R is determined
by the frozen score range and allocation, never by the observed min/max.

The 30-task allocation retains its original diagonal counts; R is then 40/9.
Balanced allocations have R=4. This method supports both, without changing the
target population to an unweighted mixture of unequal cell counts.

## Decision and operational contract

- Keep the two-sided 95% interval. A lower endpoint above zero supports a positive
  primary average effect; above 0.05 supports an effect exceeding the practical
  threshold. Otherwise report uncertainty, not equivalence or proof of no effect.
- Keep the target of at least approximately 80% power against a true effect of
  +0.05 and a half-width of at most 0.05. Record the unclipped half-width as well
  as interval endpoints; clipping at a boundary does not count as achieving
  the precision target.
- The original t interval can appear as a labeled historical diagnostic. The
  existing Hoeffding interval can remain a separate sensitivity check. Never
  choose a narrower favorable interval after observing data, intersect unadjusted
  95% intervals, or use a secondary comparison to rescue a primary failure.
- Analyze only the complete prespecified sample, once. This is not an anytime
  rule: no stopping when significant, continuing until significant, replacing
  tasks, or selecting N from interim scores. Failures and interrupted/incomplete
  campaigns retain the original policy and cannot silently become complete cases.
- Independence is required across experimental tasks. Pairing within a task
  is allowed. Freeze model/provider/settings and task generation; no cross-task
  shared conversation, adaptive strategy updates or evidence reuse. Provider
  dependence or drift requires explicit review, not an assumption that a bounded
  formula fixes it.
- No claims receive multiplicity coverage beyond the one primary contrast.
  This interval concerns the specified synthetic-task population, not deployment
  performance or all possible agent tasks.

The new implementation checks all nine cells, the exact planned count per cell,
and finite bounded differences. It is an interval primitive, not a validator of
task identities, signed manifests, constituent failures or campaign receipts.
A future evaluation analyzer must perform those checks before calling it.
The caller must supply the signed planned counts, not infer them from whatever
observations happened to finish. No paid launcher is changed by this amendment.

## Validation specified before simulation

Compare scalar and vectorized implementations against a direct transformed
sample calculation, test two-tail constants, unequal allocations, zero variance,
sign reversal, invalid/missing/extra inputs, score boundaries and reproducibility.
Retain all 26 prior synthetic distributions and add eight challenges: 0.1%
positive/negative tails with small noise, full-range ±2 outcomes, and constant
outcomes, each under mean zero and mean +0.05. Use new offline random streams.

Use 10,000 repetitions per distribution/allocation, at fixed sizes
30, 36, 63, 126, 288, 792, 1260, 1800 and 3600. Save a source/environment-bound
plan before running; retain every combination. Report coverage, false claims,
power, half-width distribution and precision attainment, with Monte Carlo error.
The largest rate standard error is 0.5 percentage points. Zero observed errors
are not a proof; finite-sample protection comes from the theorem and assumptions.

The extra sizes assess the cost of the allowance for unobserved tails; they are
not approved study sizes. Do not tune the formula on this grid or launch the
first apparently successful sample size automatically. A sample-size decision
requires the full validation and a separately bounded, signed release. Evaluation
seeds remain unset throughout this work.
