"""Offline stress tests of the frozen v1.6 interval, never experimental task seeds."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

import numpy as np
import scipy
from scipy.stats import t

from .precision_v16 import CELLS

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "collective_runs"
PLAN = RUNS / "CAUSAL_V16_PRECISION_SIMULATION_PLAN_20261203.json"
OUTPUT = RUNS / "CAUSAL_V16_PRECISION_REVIEW_20261203.json"
SIZES = (30, 36, 63, 126, 288, 792)
REPLICATES = 20_000
SEED_DOMAIN = "evolab/offline-precision-v16/2026-12-03/synthetic-scores-only"


def allocation(n):
    if n == 30:
        return [4 if i in (0, 4, 8) else 3 for i in range(9)]
    if n < 18 or n % 9:
        raise ValueError("BALANCED_ALLOCATION_OR_PLANNED_THIRTY_REQUIRED")
    return [n // 9] * 9


def moments(law):
    mu = law["mean"]
    if law["kind"] == "uniform":
        sd = law["sd"]
        return mu, sd**2, [mu - math.sqrt(3)*sd, mu + math.sqrt(3)*sd]
    if law["kind"] == "rare":
        p, jump, h = law["probability"], law["jump"], law["noise_halfwidth"]
        ends = [mu - jump*p, mu + jump*(1-p)]
        return mu, jump**2*p*(1-p)+h*h/3, [min(ends)-h, max(ends)+h]
    values, probabilities = law["values"], law["probabilities"]
    actual = sum(x*p for x, p in zip(values, probabilities))
    if not math.isclose(actual, mu, abs_tol=1e-12) or not math.isclose(sum(probabilities), 1):
        raise ValueError("DISCRETE_MOMENTS_INVALID")
    return mu, sum(p*(x-mu)**2 for x, p in zip(values, probabilities)), [min(values), max(values)]


def scenarios(pilot_sd):
    result = []
    for mu in (0.0, 0.05):
        suffix = "null" if mu == 0 else "effect_005"
        for label, sd in (("010", .1), ("020", .2), ("030", .3), ("050", .5),
                          ("pilot", pilot_sd), ("pilot_x15", 1.5*pilot_sd)):
            result.append({"name": f"uniform_sd_{label}_{suffix}",
                           "cells": [{"kind": "uniform", "mean": mu, "sd": sd} for _ in CELLS]})
        for p in (.01, .05):
            for jump in (-1.8, 1.8):
                label = "downside" if jump < 0 else "upside"
                result.append({"name": f"rare_{int(100*p)}pct_{label}_{suffix}",
                    "cells": [{"kind": "rare", "mean": mu, "probability": p,
                               "jump": jump, "noise_halfwidth": .005} for _ in CELLS]})
        sparse = ({"kind": "discrete", "mean": mu, "values": [-.45, 0, .45], "probabilities": [1/18, 8/9, 1/18]}
                  if mu == 0 else {"kind": "discrete", "mean": mu, "values": [0, .45], "probabilities": [8/9, 1/9]})
        result.append({"name": f"sparse_ties_{suffix}", "cells": [sparse.copy() for _ in CELLS]})
        result.append({"name": f"uneven_cells_{suffix}", "cells": [
            {"kind": "uniform", "mean": mu+(.32 if i == 0 else -.04), "sd": (.05, .15, .35)[i % 3]}
            for i in range(9)]})
        result.append({"name": f"one_variable_cell_{suffix}", "cells": [
            {"kind": "uniform", "mean": 9*mu if i == 4 else 0.0, "sd": .45 if i == 4 else 0.0}
            for i in range(9)]})
    return result


def sample(law, rng, shape):
    if law["kind"] == "uniform":
        h = math.sqrt(3)*law["sd"]
        return rng.uniform(law["mean"]-h, law["mean"]+h, shape)
    if law["kind"] == "rare":
        return (law["mean"] + law["jump"]*(rng.binomial(1, law["probability"], shape)-law["probability"])
                + rng.uniform(-law["noise_halfwidth"], law["noise_halfwidth"], shape))
    return rng.choice(law["values"], shape, p=law["probabilities"])


def cell_statistics(samples):
    # Subtract a reference first so constant cells have exactly zero variance,
    # including decimal constants not represented exactly in binary.
    means, variances = [], []
    for values in samples:
        shifted = values-values[:, :1]
        means.append(values[:, 0]+shifted.mean(axis=1))
        variances.append(shifted.var(axis=1, ddof=1))
    return np.column_stack(means), np.column_stack(variances)


def intervals(means, variances, counts):
    counts = np.asarray(counts)
    estimate = means.mean(axis=1)
    components = variances/(81*counts)
    total = components.sum(axis=1)
    available = total > 0
    df = np.full(len(total), np.nan)
    df[available] = total[available]**2 / (components[available]**2/(counts-1)).sum(axis=1)
    margin = t.ppf(.975, df)*np.sqrt(total)
    lower, upper = np.maximum(-2, estimate-margin), np.minimum(2, estimate+margin)
    bound = 4*math.sqrt(math.log(40)*sum(1/(81*counts))/2)
    return {"estimate": estimate, "available": available, "df": df,
            "lower": lower, "upper": upper, "margin": margin,
            "bounded_lower": np.maximum(-2, estimate-bound),
            "bounded_upper": np.minimum(2, estimate+bound), "bounded_margin": bound}


def rate(count, denominator):
    if denominator == 0:
        return {"count": int(count), "denominator": 0, "rate": None, "monte_carlo_se": None}
    p = count/denominator
    return {"count": int(count), "denominator": int(denominator), "rate": float(p),
            "monte_carlo_se": float(math.sqrt(p*(1-p)/denominator))}


def simulate(scenario, n, replicates, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    counts = allocation(n)
    truth = sum(moments(law)[0] for law in scenario["cells"])/9
    counters = {key: 0 for key in ("available", "covered_available", "positive_claim", "negative_claim",
                                   "practical_effect_claim", "precision_met", "bounded_covered", "bounded_positive")}
    margins, estimates, unweighted = [], [], []
    for offset in range(0, replicates, 500):
        batch = min(500, replicates-offset)
        samples = [sample(law, rng, (batch, size)) for law, size in zip(scenario["cells"], counts)]
        means, variances = cell_statistics(samples)
        values = intervals(means, variances, counts)
        masks = {
            "available": values["available"],
            "covered_available": (values["lower"] <= truth) & (truth <= values["upper"]),
            "positive_claim": values["lower"] > 0,
            "negative_claim": values["upper"] < 0,
            "practical_effect_claim": values["lower"] > .05,
            "precision_met": values["available"] & (values["margin"] <= .05),
            "bounded_covered": (values["bounded_lower"] <= truth) & (truth <= values["bounded_upper"]),
            "bounded_positive": values["bounded_lower"] > 0,
        }
        for key, mask in masks.items():
            counters[key] += int(mask.sum())
        margins.extend(values["margin"][values["available"]].tolist())
        estimates.extend(values["estimate"].tolist())
        unweighted.extend((means @ np.asarray(counts)/n).tolist())
    available = counters["available"]
    return {"scenario": scenario["name"], "n": n, "allocation": counts, "simulation_seed": seed,
            "true_equal_cell_mean": truth, "replicates": replicates,
            "interval_available": rate(available, replicates),
            "coverage_conditional_on_available": rate(counters["covered_available"], available),
            "covered_and_available": rate(counters["covered_available"], replicates),
            "coverage_with_full_range_for_unavailable": rate(counters["covered_available"]+replicates-available, replicates),
            "positive_claim": rate(counters["positive_claim"], replicates),
            "two_sided_zero_exclusion": rate(counters["positive_claim"]+counters["negative_claim"], replicates),
            "practical_effect_claim": rate(counters["practical_effect_claim"], replicates),
            "precision_target_met": rate(counters["precision_met"], replicates),
            "median_margin_when_available": float(np.median(margins)) if margins else None,
            "p90_margin_when_available": float(np.quantile(margins, .9)) if margins else None,
            "bounded_coverage": rate(counters["bounded_covered"], replicates),
            "bounded_positive_claim": rate(counters["bounded_positive"], replicates),
            "bounded_margin": values["bounded_margin"],
            "mean_estimate": float(np.mean(estimates)), "estimate_mcse": float(np.std(estimates, ddof=1)/math.sqrt(replicates)),
            "mean_naive_unweighted_estimate": float(np.mean(unweighted))}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def make_plan():
    pilot_path = RUNS / "CAUSAL_V16_PILOT_RESULTS_20261203.json"
    pilot = json.loads(pilot_path.read_text())
    laws = scenarios(pilot["precision"]["overall_pilot_paired_sd"])
    for scenario in laws:
        for law in scenario["cells"]:
            _, _, limits = moments(law)
            if limits[0] < -2 or limits[1] > 2:
                raise ValueError("SYNTHETIC_SCORE_DIFFERENCE_OUT_OF_BOUNDS")
    return {"schema": "v16-offline-precision-plan-v1", "seed_domain": SEED_DOMAIN,
            "replicates_per_scenario_allocation": REPLICATES, "batch_size": 500,
            "sample_sizes": list(SIZES), "cell_order": [list(cell) for cell in CELLS],
            "scenarios": laws, "pilot_results_sha256": sha(pilot_path),
            "source_sha256": {name: sha(ROOT/name) for name in (
                "collective_lab/precision_v16.py", "collective_lab/precision_review_v16.py",
                "tests/test_precision_review_v16.py", "CAUSAL_1_6_EVALUATION_ANALYSIS_PLAN.md")},
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
            "evaluation_seed_generation_allowed": False, "spend_authorized_usd": 0,
            "interpretation": "Synthetic paired score differences, not sampled experimental tasks; fixed scenario grid, no automatic sample-size selection.",
            "undefined_interval_policy": "No t-based claim when variance is zero. Report availability, conditional coverage, and separately a full [-2,2] fallback sensitivity; do not call missing intervals successes.",
            "replication_policy": "Independent seeded stream for each scenario/allocation; no favorable-result reruns."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run"))
    args = parser.parse_args()
    plan = make_plan()
    if args.action == "prepare":
        with PLAN.open("x") as handle:
            handle.write(json.dumps(plan, indent=2, sort_keys=True)+"\n")
        print(f"Prepared {len(plan['scenarios'])} scenarios; no simulation or evaluation tasks run.")
        return
    if json.loads(PLAN.read_text()) != plan:
        raise ValueError("PLAN_SOURCE_INPUT_OR_ENVIRONMENT_CHANGED")
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    from .pilot_analysis_v16 import audit
    checked = audit()
    if checked["ledger_sha256"] != json.loads((RUNS / "CAUSAL_V16_PILOT_RESULTS_20261203.json").read_text())["ledger_sha256"]:
        raise ValueError("PILOT_LEDGER_CHANGED")
    rows = []
    for scenario in plan["scenarios"]:
        for n in plan["sample_sizes"]:
            seed = int.from_bytes(hashlib.sha256(f"{SEED_DOMAIN}|{scenario['name']}|{n}".encode()).digest()[:8], "big")
            rows.append(simulate(scenario, n, REPLICATES, seed))
        print(json.dumps({"completed_scenario": scenario["name"], "allocations": len(SIZES)}), flush=True)
    result = {"schema": "v16-offline-precision-review-v1", "plan_sha256": sha(PLAN),
              "rows": rows, "total_simulated_studies": len(rows)*REPLICATES,
              "pilot_reverified": True, "evaluation_seeds": None, "automatic_promotion": False,
              "provider_requests": 0, "cost_usd": 0}
    with OUTPUT.open("x") as handle:
        handle.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"total_simulated_studies": result["total_simulated_studies"], "provider_requests": 0}))


if __name__ == "__main__":
    main()
