"""Prospective fixed-sample empirical Bernstein interval; no execution authority.

Maurer & Pontil (2009), Theorem 11: https://arxiv.org/abs/0907.3740
Independent bounded observations may have different distributions. Two tails
each use alpha/2. The support is fixed in advance, never estimated from data.
"""
from __future__ import annotations

import math
from numbers import Real
from statistics import mean, variance

from .precision_v16 import CELLS

METHOD = "equal-cell-empirical-bernstein-fixed-n-v1"


def fixed_sample_interval(cells, *, planned_counts, confidence=.95):
    """Count-checked interval primitive, not a signed-manifest/identity validator.

Call only at the complete prespecified sample. Independence is between tasks;
paired conditions within a task can be dependent. No optional stopping or
multiple-comparison authorization is provided by this function.
"""
    if (isinstance(confidence, bool) or not isinstance(confidence, Real)
            or not math.isfinite(confidence) or not .5 < confidence < 1):
        raise ValueError("INVALID_CONFIDENCE")
    if set(cells) != set(CELLS) or set(planned_counts) != set(CELLS):
        raise ValueError("ALL_NINE_CELLS_REQUIRED")
    for cell in CELLS:
        count = planned_counts[cell]
        if type(count) is not int or count < 2 or len(cells[cell]) != count:
            raise ValueError("COMPLETE_FIXED_ALLOCATION_REQUIRED")
        if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v)
               or not -2 <= v <= 2 for v in cells[cell]):
            raise ValueError("FINITE_BOUNDED_TASK_DIFFERENCES_REQUIRED")
    n = sum(planned_counts.values())
    factors = {cell: n/(9*planned_counts[cell]) for cell in CELLS}
    transformed = [float(d)*factors[cell] for cell in CELLS for d in cells[cell]]
    estimate = mean(transformed)
    pooled_variance = variance(transformed)
    support_width = 4*max(factors.values())
    log_term = math.log(4/(1-confidence))
    variance_term = math.sqrt(2*pooled_variance*log_term/n)
    unseen_error_allowance = 7*support_width*log_term/(3*(n-1))
    radius = variance_term+unseen_error_allowance
    lower, upper = max(-2., estimate-radius), min(2., estimate+radius)
    return {"method": METHOD, "n": n, "confidence": confidence, "estimate": estimate,
            "interval": [lower, upper], "unclipped_half_width": radius,
            "transformed_pooled_variance": pooled_variance,
            "transformed_support_width": support_width,
            "variance_term": variance_term, "unseen_error_allowance": unseen_error_allowance,
            "positive_effect_supported": lower > 0,
            "effect_above_005_supported": lower > .05,
            "precision_target_met": radius <= .05,
            "evaluation_authorized": False, "automatic_promotion": False}
