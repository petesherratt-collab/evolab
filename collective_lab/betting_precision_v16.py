"""Fixed-N bounded-mean mixture tests, with an explicit non-iid AM-GM proof.

See CAUSAL_1_6_FIXED_MIXTURE_ANALYSIS.md. This is NOT an anytime-valid procedure.
"""
import math

import numpy as np
from scipy.special import logsumexp

from .precision_v16 import CELLS
from .robust_precision_v16 import fixed_sample_interval as validate_interval

METHOD = "equal-cell-fixed-mixture-evalue-v1"
FRACTIONS = (.01, .03, .1, .2, .4, .6, .8, .95)


def log_evalue(values, hypothesis, support_radius):
    """Rows are independent studies; test average mean <= hypothesis.

The hypothesis may vary by row for numerical inversion, but must be fixed
when interpreting an e-value as a hypothesis test. Data-dependent hypotheses
are used only to locate the endpoints of the already-defined confidence set.
"""
    values = np.asarray(values, dtype=float)
    m = np.broadcast_to(np.asarray(hypothesis, dtype=float), (len(values),))
    denominator = support_radius+m
    if np.any(denominator < 0) or np.any(m > support_radius):
        raise ValueError("HYPOTHESIS_OUTSIDE_SUPPORT")
    boundary = denominator == 0
    safe_denominator = np.where(boundary, 1, denominator)
    centered = (values-m[:, None])/safe_denominator[:, None]
    components = np.stack([np.log1p(fraction*centered).sum(axis=1) for fraction in FRACTIONS])
    result = logsumexp(components, axis=0)-math.log(len(FRACTIONS))
    # At mean=-support_radius the null forces every variable to that boundary.
    result[boundary] = np.where(np.all(values[boundary] == -support_radius, axis=1), 0., np.inf)
    return result


def lower_endpoint(values, support_radius, alpha=.05):
    threshold = math.log(2/alpha)
    lo, hi = -2., 2.
    if log_evalue(values, lo, support_radius)[0] <= threshold:
        return lo
    for _ in range(48):
        mid = (lo+hi)/2
        if log_evalue(values, mid, support_radius)[0] > threshold:
            lo = mid
        else:
            hi = mid
    # Outward rounding: return the rejected lower bracket, never inward hi.
    return lo


def fixed_sample_interval(cells, *, planned_counts, confidence=.95):
    checked = validate_interval(cells, planned_counts=planned_counts, confidence=confidence)
    n = checked["n"]
    factors = {c: n/(9*planned_counts[c]) for c in CELLS}
    values = np.array([[float(d)*factors[c] for c in CELLS for d in cells[c]]])
    support_radius = 2*max(factors.values())
    alpha = 1-confidence
    lower = lower_endpoint(values, support_radius, alpha)
    upper = -lower_endpoint(-values, support_radius, alpha)
    estimate = checked["estimate"]
    threshold = math.log(2/alpha)
    log_at_zero = float(log_evalue(values, 0., support_radius)[0])
    log_at_practical = float(log_evalue(values, .05, support_radius)[0])
    radius = max(estimate-lower, upper-estimate)
    return {"method": METHOD, "n": n, "confidence": confidence, "estimate": estimate,
            "interval": [lower, upper], "max_endpoint_distance": radius,
            "positive_effect_supported": log_at_zero > threshold,
            "effect_above_005_supported": log_at_practical > threshold,
            "precision_target_met": -2 <= estimate-.05 and estimate+.05 <= 2 and radius <= .05,
            "log_evalue_at_zero": log_at_zero, "log_evalue_at_005": log_at_practical,
            "log_rejection_threshold": threshold, "support_radius": support_radius,
            "fractions": list(FRACTIONS), "evaluation_authorized": False,
            "automatic_promotion": False, "anytime_valid": False}
