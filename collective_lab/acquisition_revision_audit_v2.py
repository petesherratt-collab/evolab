"""Offline neutral screen of the fixed public acquisition v2 development model."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .acquisition_revision_v2 import CLASSES, POLICIES, WALLETS, PublicPlanner, specification

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/"collective_runs/ACQUISITION_REVISION_V2_AUDIT_20261205.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze():
    started = perf_counter()
    rows, specifications, checks = [], [], []
    for cls in CLASSES:
        for profile in range(4):
            spec = specification(cls, profile)
            planner = PublicPlanner(spec)
            specifications.append(spec)
            checks.append({"task_class": cls, "profile": profile, **planner.check_full_model()})
            for wallet in WALLETS:
                results = {}
                for policy in POLICIES:
                    begin = perf_counter()
                    results[policy] = {**planner.evaluate(wallet, policy), "elapsed_seconds": perf_counter()-begin}
                optimal = results["public_optimal"]
                if any(optimal["gap"] > value["gap"]+1e-10 for value in results.values()):
                    raise ValueError("POLICY_BEATS_EXACT_PUBLIC_OPTIMUM")
                if wallet == 6 and optimal["gap"] > 1e-10:
                    raise ValueError("FULL_BUDGET_NOT_RESOLVING")
                if optimal["gap"] >= .45-1e-10:
                    raise ValueError("NO_AFFORDABLE_INFORMATION")
                for value in results.values():
                    value["gap_above_public_optimum"] = max(0, value["gap"]-optimal["gap"])
                rows.append({"task_class": cls, "profile": profile, "wallet": wallet, "policies": results})
            print(json.dumps({"development_profiles_completed": len(specifications), "of": 12, "paid_requests": 0}), flush=True)
    summary = []
    for cls in CLASSES:
        cells = [r for r in rows if r["task_class"] == cls]
        entry = {"task_class": cls, "cells": len(cells),
                 "cheapest_random_quality_differences": sum(abs(r["policies"]["cheapest"]["gap"]-r["policies"]["random_bundle"]["gap"]) > 1e-10 for r in cells),
                 "heuristic_quality_differences": sum(max(r["policies"][p]["gap"] for p in POLICIES[:-1])-min(r["policies"][p]["gap"] for p in POLICIES[:-1]) > 1e-10 for r in cells),
                 "gain_per_cost_above_optimum": sum(r["policies"]["gain_per_cost"]["gap_above_public_optimum"] > 1e-10 for r in cells)}
        summary.append(entry)
    usable = all(s["heuristic_quality_differences"] > 0 for s in summary)
    sources = ["CAUSAL_ACQUISITION_REVISION_V2.md", "collective_lab/acquisition_revision_v2.py",
               "collective_lab/acquisition_revision_audit_v2.py", "tests/test_acquisition_revision_v2.py"]
    return {"schema": "public-acquisition-v2-offline-screen", "development_only": True,
            "new_paid_requests": 0, "new_cost_usd": "0", "evaluation_seeds": None,
            "execution_authorized": False, "automatic_promotion": False,
            "mechanically_usable_development_benchmark": usable,
            "sources": {p: digest(ROOT/p) for p in sources}, "public_specifications": specifications,
            "model_checks": checks, "family_summary": summary, "cells": rows,
            "elapsed_seconds": perf_counter()-started,
            "limitations": ["All generative rules and distributions are public; no selected hidden world reaches a policy.",
                            "Fixed illustrative development profiles, not a sampled evaluation population.",
                            "The exact planner is a quality ceiling; it has more local computation and a broader action library than the two simple controls.",
                            "No model or team performance has been measured.",
                            "Equations and analytic checks share model assumptions; this is not empirical validation of a real-world process."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("OUTPUT_EXISTS")
    result = analyze()
    with args.output.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"usable": result["mechanically_usable_development_benchmark"], "summary": result["family_summary"], "elapsed_seconds": result["elapsed_seconds"]}))


if __name__ == "__main__":
    main()
