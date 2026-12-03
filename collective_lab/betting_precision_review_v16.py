"""Fresh fixed grid for the sharper fixed-N candidate; no provider calls."""
import argparse
import hashlib
import json
import math
import platform

import numpy as np
import scipy

from .betting_precision_v16 import FRACTIONS, METHOD, log_evalue
from .precision_review_v16 import ROOT, RUNS, allocation, moments, rate, sample, sha

PRIOR_PLAN = RUNS / "CAUSAL_V16_ROBUST_ANALYSIS_VALIDATION_PLAN_20261203.json"
PLAN = RUNS / "CAUSAL_V16_FIXED_MIXTURE_VALIDATION_PLAN_20261203.json"
OUTPUT = RUNS / "CAUSAL_V16_FIXED_MIXTURE_VALIDATION_20261203.json"
DOMAIN = "evolab/offline-fixed-mixture-v16/2026-12-03/synthetic-only"
SIZES = (30, 126, 288, 504, 792, 1260, 1800)
REPLICATES = 2000


def simulate(scenario, n, replicates, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    counts = allocation(n)
    factors = n/(9*np.array(counts))
    support_radius = 2*float(factors.max())
    truth = sum(moments(law)[0] for law in scenario["cells"])/9
    threshold = math.log(40)
    counters = {k: 0 for k in ("covered", "positive_claim", "negative_claim", "practical_claim", "precision_met")}
    for offset in range(0, replicates, 100):
        batch = min(100, replicates-offset)
        values = np.concatenate([sample(law, rng, (batch, k))*factor
            for law, k, factor in zip(scenario["cells"], counts, factors)], axis=1)
        estimates = values.mean(axis=1)
        tests = {
            "covered": (log_evalue(values, truth, support_radius) <= threshold) &
                       (log_evalue(-values, -truth, support_radius) <= threshold),
            "positive_claim": log_evalue(values, 0., support_radius) > threshold,
            "negative_claim": log_evalue(-values, 0., support_radius) > threshold,
            "practical_claim": log_evalue(values, .05, support_radius) > threshold,
            # Monotonic inversion certifies both endpoints within +/- .05 of
            # the estimate without running a numerical root search per study.
            "precision_met": (log_evalue(values, np.clip(estimates-.05, -2, 2), support_radius) > threshold) &
                             (log_evalue(-values, np.clip(-estimates-.05, -2, 2), support_radius) > threshold) &
                             (estimates-.05 >= -2) & (estimates+.05 <= 2),
        }
        for key, mask in tests.items():
            counters[key] += int(mask.sum())
    return {"scenario": scenario["name"], "n": n, "allocation": counts,
            "replicates": replicates, "simulation_seed": seed, "true_equal_cell_mean": truth,
            "coverage": rate(counters["covered"], replicates),
            "positive_claim": rate(counters["positive_claim"], replicates),
            "two_sided_zero_exclusion": rate(counters["positive_claim"]+counters["negative_claim"], replicates),
            "practical_claim": rate(counters["practical_claim"], replicates),
            "precision_target_met": rate(counters["precision_met"], replicates)}


def make_plan():
    paths = ("collective_lab/betting_precision_v16.py", "collective_lab/betting_precision_review_v16.py",
             "collective_lab/robust_precision_v16.py", "collective_lab/precision_review_v16.py",
             "collective_lab/precision_v16.py", "tests/test_betting_precision_v16.py",
             "CAUSAL_1_6_FIXED_MIXTURE_ANALYSIS.md", "requirements-precision-review-v16.txt")
    return {"schema": "v16-fixed-mixture-offline-validation-plan-v1", "method": METHOD,
            "prior_plan_sha256": sha(PRIOR_PLAN), "scenarios": json.loads(PRIOR_PLAN.read_text())["scenarios"],
            "sample_sizes": list(SIZES), "replicates": REPLICATES, "batch_size": 100,
            "fractions": list(FRACTIONS), "mixture_weights": [1/len(FRACTIONS)]*len(FRACTIONS),
            "seed_domain": DOMAIN, "source_sha256": {f: sha(ROOT/f) for f in paths},
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
            "confidence": .95, "provider_requests_authorized": 0, "evaluation_seed_generation_allowed": False,
            "selection_policy": "Specify candidate before fresh grid; retain earlier Bernstein results. No narrower-of-two selection on future evaluation data.",
            "precision_definition": "Both CI endpoints within .05 of point estimate, with no boundary-clipping credit; tested by monotonicity, not a post-hoc interval choice."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run"))
    action = parser.parse_args().action
    plan = make_plan()
    if action == "prepare":
        with PLAN.open("x") as stream:
            stream.write(json.dumps(plan, indent=2, sort_keys=True)+"\n")
        print(json.dumps({"scenarios": len(plan["scenarios"]), "replicates": REPLICATES, "sizes": list(SIZES)}))
        return
    if json.loads(PLAN.read_text()) != plan:
        raise ValueError("PLAN_INPUT_SOURCE_OR_ENVIRONMENT_CHANGED")
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    rows = []
    for scenario in plan["scenarios"]:
        for n in SIZES:
            seed = int.from_bytes(hashlib.sha256(f"{DOMAIN}|{scenario['name']}|{n}".encode()).digest()[:8], "big")
            rows.append(simulate(scenario, n, REPLICATES, seed))
        print(json.dumps({"completed_scenario": scenario["name"]}), flush=True)
    result = {"schema": "v16-fixed-mixture-offline-validation-v1", "plan_sha256": sha(PLAN),
              "method": METHOD, "rows": rows, "total_simulated_studies": len(rows)*REPLICATES,
              "provider_requests": 0, "cost_usd": 0, "evaluation_seeds": None, "automatic_promotion": False}
    with OUTPUT.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"total_simulated_studies": result["total_simulated_studies"]}))


if __name__ == "__main__":
    main()
