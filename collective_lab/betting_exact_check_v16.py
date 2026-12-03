"""Exact binomial cross-checks of fixed-mixture null rejection probabilities."""
import json
import math

import numpy as np
from scipy.special import logsumexp
from scipy.stats import binom

from .betting_precision_v16 import FRACTIONS
from .precision_review_v16 import RUNS, sha

OUTPUT = RUNS / "CAUSAL_V16_FIXED_MIXTURE_EXACT_CHECK_20261203.json"


def check():
    rows = []
    for p in (.001, .01, .05, .5):
        for sign in (-1, 1):
            jump = sign*(4 if p == .5 else 1.8)
            for n in (126, 288, 504, 792, 1260, 1800):
                # Independent identical D=jump*(B-p), so mean is exactly zero.
                k = np.arange(n+1)
                low, high = -jump*p, jump*(1-p)
                components = np.array([(n-k)*np.log1p(q*low/2)+k*np.log1p(q*high/2) for q in FRACTIONS])
                log_e = logsumexp(components, axis=0)-math.log(len(FRACTIONS))
                log_probability = binom.logpmf(k, n, p)
                log_expectation = float(logsumexp(log_probability+log_e))
                rejection = float(binom.pmf(k, n, p)[log_e > math.log(40)].sum())
                if abs(log_expectation) > 1e-9 or rejection > .025+1e-12:
                    raise ValueError("EXACT_NULL_CHECK_FAILED")
                rows.append({"n": n, "probability": p, "jump": jump,
                             "true_mean": 0., "log_expected_evalue": log_expectation,
                             "false_positive_probability": rejection})
    return {"schema": "v16-fixed-mixture-exact-binomial-check-v1", "rows": rows,
            "checks": len(rows), "passed": True, "source_sha256": sha(__file__),
            "limitation": "Exact floating-point binomial summation for no-jitter two-point laws only; not the continuous-noise simulation scenarios.",
            "provider_requests": 0, "evaluation_seeds": None}


if __name__ == "__main__":
    result = check()
    with OUTPUT.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"checks": result["checks"], "passed": result["passed"]}))
