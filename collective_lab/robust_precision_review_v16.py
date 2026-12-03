"""Fixed offline validation grid for the prospective bounded inference rule."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform

import numpy as np
import scipy

from .precision_review_v16 import ROOT, RUNS, allocation, cell_statistics, moments, rate, sample, sha
from .precision_v16 import CELLS
from .robust_precision_v16 import METHOD

PLAN = RUNS / "CAUSAL_V16_ROBUST_ANALYSIS_VALIDATION_PLAN_20261203.json"
OUTPUT = RUNS / "CAUSAL_V16_ROBUST_ANALYSIS_VALIDATION_20261203.json"
OLD_PLAN = RUNS / "CAUSAL_V16_PRECISION_SIMULATION_PLAN_20261203.json"
SIZES = (30, 36, 63, 126, 288, 792, 1260, 1800, 3600)
REPLICATES = 10_000
DOMAIN = "evolab/offline-robust-precision-v16/2026-12-03/synthetic-only"


def intervals(means, variances, counts):
    """Vectorized equivalent of the scalar method, using sufficient statistics."""
    counts = np.asarray(counts)
    n = int(counts.sum())
    factors = n/(9*counts)
    estimate = means.mean(axis=1)
    within = ((counts-1)*variances*factors**2).sum(axis=1)
    between = (counts*(means*factors-estimate[:, None])**2).sum(axis=1)
    pooled_variance = (within+between)/(n-1)
    width = 4*float(factors.max())
    log_term = math.log(80)
    allowance = 7*width*log_term/(3*(n-1))
    radius = np.sqrt(2*pooled_variance*log_term/n)+allowance
    return {"estimate": estimate, "variance": pooled_variance, "radius": radius,
            "lower": np.maximum(-2, estimate-radius), "upper": np.minimum(2, estimate+radius),
            "unseen_error_allowance": allowance}


def challenge_scenarios():
    extra = []
    for mu in (0., .05):
        suffix = "null" if mu == 0 else "effect_005"
        for jump in (-1.8, 1.8):
            label = "downside" if jump < 0 else "upside"
            extra.append({"name": f"challenge_rare_0p1pct_{label}_{suffix}", "cells": [
                {"kind": "rare", "mean": mu, "probability": .001, "jump": jump, "noise_halfwidth": .005}
                for _ in CELLS]})
        extra.append({"name": f"challenge_full_range_{suffix}", "cells": [
            {"kind": "discrete", "mean": mu, "values": [-2., 2.],
             "probabilities": [(.5-mu/4), (.5+mu/4)]} for _ in CELLS]})
        extra.append({"name": f"challenge_constant_{suffix}", "cells": [
            {"kind": "uniform", "mean": mu, "sd": 0.} for _ in CELLS]})
    return extra


def simulate(scenario, n, replicates, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    counts = allocation(n)
    truth = sum(moments(law)[0] for law in scenario["cells"])/9
    counters = {key: 0 for key in ("covered", "positive_claim", "negative_claim", "practical_claim", "precision_met")}
    radii, estimates = [], []
    for offset in range(0, replicates, 500):
        batch = min(500, replicates-offset)
        samples = [sample(law, rng, (batch, size)) for law, size in zip(scenario["cells"], counts)]
        got = intervals(*cell_statistics(samples), counts)
        for key, mask in {
            "covered": (got["lower"] <= truth) & (truth <= got["upper"]),
            "positive_claim": got["lower"] > 0,
            "negative_claim": got["upper"] < 0,
            "practical_claim": got["lower"] > .05,
            "precision_met": got["radius"] <= .05,
        }.items():
            counters[key] += int(mask.sum())
        radii.extend(got["radius"].tolist())
        estimates.extend(got["estimate"].tolist())
    return {"scenario": scenario["name"], "n": n, "allocation": counts, "simulation_seed": seed,
            "true_equal_cell_mean": truth, "replicates": replicates,
            "coverage": rate(counters["covered"], replicates),
            "positive_claim": rate(counters["positive_claim"], replicates),
            "two_sided_zero_exclusion": rate(counters["positive_claim"]+counters["negative_claim"], replicates),
            "practical_claim": rate(counters["practical_claim"], replicates),
            "precision_target_met": rate(counters["precision_met"], replicates),
            "median_half_width": float(np.median(radii)), "p90_half_width": float(np.quantile(radii, .9)),
            "unseen_error_allowance": got["unseen_error_allowance"],
            "mean_estimate": float(np.mean(estimates)),
            "estimate_mcse": float(np.std(estimates, ddof=1)/math.sqrt(replicates))}


def make_plan():
    original = json.loads(OLD_PLAN.read_text())
    scenarios = original["scenarios"]+challenge_scenarios()
    for scenario in scenarios:
        for law in scenario["cells"]:
            low, high = moments(law)[2]
            if not -2 <= low <= high <= 2:
                raise ValueError("SCENARIO_SUPPORT_INVALID")
    paths = ("collective_lab/robust_precision_v16.py", "collective_lab/robust_precision_review_v16.py",
             "collective_lab/precision_v16.py", "collective_lab/precision_review_v16.py",
             "tests/test_robust_precision_v16.py", "CAUSAL_1_6_ROBUST_ANALYSIS_AMENDMENT.md",
             "requirements-precision-review-v16.txt")
    return {"schema": "v16-robust-analysis-offline-validation-plan-v1", "method": METHOD,
            "seed_domain": DOMAIN, "replicates": REPLICATES, "batch_size": 500,
            "sample_sizes": list(SIZES), "cell_order": [list(c) for c in CELLS], "scenarios": scenarios,
            "original_simulation_plan_sha256": sha(OLD_PLAN),
            "source_sha256": {name: sha(ROOT/name) for name in paths},
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
            "confidence": .95, "spend_authorized_usd": 0, "evaluation_seed_generation_allowed": False,
            "method_selection": "Theorem-backed candidate specified before this grid; no choosing a narrower interval after results.",
            "validation_rule": "Report all coverage, power and width results; simulation supports implementation checks, not a proof or automatic sample-size release."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run"))
    args = parser.parse_args()
    plan = make_plan()
    if args.action == "prepare":
        with PLAN.open("x") as stream:
            stream.write(json.dumps(plan, indent=2, sort_keys=True)+"\n")
        print(json.dumps({"prepared_scenarios": len(plan["scenarios"]), "sizes": list(SIZES)}))
        return
    if json.loads(PLAN.read_text()) != plan:
        raise ValueError("PLAN_SOURCE_OR_ENVIRONMENT_CHANGED")
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    from .pilot_analysis_v16 import audit
    audit()  # Verify prior evidence and confirm real evaluation seeds remain unset.
    rows = []
    for scenario in plan["scenarios"]:
        for n in SIZES:
            seed = int.from_bytes(hashlib.sha256(f"{DOMAIN}|{scenario['name']}|{n}".encode()).digest()[:8], "big")
            rows.append(simulate(scenario, n, REPLICATES, seed))
        print(json.dumps({"completed_scenario": scenario["name"], "allocations": len(SIZES)}), flush=True)
    result = {"schema": "v16-robust-analysis-offline-validation-v1", "plan_sha256": sha(PLAN),
              "method": METHOD, "rows": rows, "total_simulated_studies": len(rows)*REPLICATES,
              "evaluation_seeds": None, "automatic_promotion": False, "provider_requests": 0,
              "cost_usd": 0, "pilot_reverified": True}
    with OUTPUT.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"total_simulated_studies": result["total_simulated_studies"], "provider_requests": 0}))


if __name__ == "__main__":
    main()
