"""Offline design diagnostic on the completed fresh-repair acquisition episodes.

The public complete-route comparator is deliberately simple, not an optimum.
Oracle checks happen after purchases and never choose an action for the planner.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
from statistics import mean

from . import fresh_repair_v16 as fresh
from .causal_audit_v16 import public_diagnostic_ids
from .fresh_repair_lower_cap_v16 import load_permission
from .oracle import ExactOracle
from .pilot_v16 import _sha256_file, within_root

OUTPUT = "collective_runs/CAUSAL_V16_ACQUISITION_HEADROOM_20261205.json"


def next_route_bundle(public_task, packet):
    """Buy the public router first, then the complete active diagnostic route."""
    return sorted(set(public_diagnostic_ids(public_task, packet)) - packet.keys())


def replay_route(public_task, reveal, budget):
    """The environment reveals only requested observations, after charging them."""
    packet, spent, purchases = {}, 0, []
    costs = {e["evidence_id"]: e["cost"] for e in public_task["evidence_catalogue"]}
    for _ in range(len(costs)+1):
        bundle = next_route_bundle(public_task, packet)
        if not bundle:
            return {"packet": packet, "spent": spent, "purchases": purchases}
        cost = sum(costs[eid] for eid in bundle)
        if spent + cost > budget:
            raise ValueError("COMPLETE_ROUTE_EXCEEDS_BUDGET")
        spent += cost
        for eid in bundle:
            packet[eid] = reveal(eid)
        purchases.append({"evidence_ids": bundle, "cost": cost})
    raise ValueError("PUBLIC_ROUTE_DID_NOT_TERMINATE")


def posterior_gap(left, right):
    if left.keys() != right.keys():
        raise ValueError("CANDIDATE_MISMATCH")
    return sum((left[c]-right[c])**2 for c in left)


def analyze():
    plan = load_permission()
    _, cases = fresh.load_prepared()
    historical = fresh.analyze(plan, cases)
    if not historical["complete"] or historical["unresolved_requests"]:
        raise ValueError("COMPLETE_RECONCILED_HISTORY_REQUIRED")
    path = within_root(plan["ledger_path"])
    records = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    episodes = [r for r in records if r["kind"] == "fresh_acquisition_complete"]
    rows = []
    for episode in episodes:
        case = cases[episode["task_index"]]
        task, evidence = case.task.public(), case.task.evidence_map()
        public = json.loads(episode["public_request"]["messages"][1]["content"])
        if task != public["task"]:
            raise ValueError("PUBLIC_TASK_CHANGED")
        oracle = ExactOracle(case.causal_task)
        full = oracle.observed_posterior(case.packet_ids)
        # Verify the reference packet is also sufficient relative to the catalogue.
        if posterior_gap(full, oracle.observed_posterior(evidence)) > 1e-12:
            raise ValueError("REFERENCE_NOT_FULL_INFORMATION")
        route = replay_route(task, lambda eid: evidence[eid].result, case.acquisition_budget)
        route_gap = posterior_gap(oracle.observed_posterior(route["packet"]), full)
        if route_gap > 1e-12:
            raise ValueError("PUBLIC_COMPLETE_ROUTE_NOT_SUFFICIENT")
        bought, spent, first_sufficient_spend = set(), 0, None
        trajectory = []
        for i, event in enumerate(public["history"]):
            if event["status"] != "purchased":
                continue
            new = set(event["decision"]["evidence_ids"]) - bought
            bought.update(new)
            spent += sum(evidence[eid].cost for eid in new)
            gap = posterior_gap(oracle.observed_posterior(bought), full)
            if first_sufficient_spend is None and gap <= 1e-12:
                first_sufficient_spend = spent
            trajectory.append({"decision_index": i, "new_ids": sorted(new),
                               "cumulative_spend": spent, "posterior_gap": gap})
        if bought != set(episode["evidence_ids"]) or spent != episode["evidence_spent"]:
            raise ValueError("PURCHASE_REPLAY_CHANGED")
        calls = [r for r in records if r["kind"] == "causal_v16_completion"
                 and (r["task_id"], r["condition"]) == (episode["task_id"], episode["condition"])]
        rows.append({"task_index": episode["task_index"], "condition": episode["condition"],
                     "task_class": task["task_class"], "difficulty": task["difficulty"],
                     "wallet": case.acquisition_budget, "actual_evidence_spend": spent,
                     "actual_final_posterior_gap": posterior_gap(oracle.observed_posterior(bought), full),
                     "first_sufficient_prefix_spend": first_sufficient_spend,
                     "spend_after_sufficient_prefix": spent-first_sufficient_spend if first_sufficient_spend is not None else None,
                     "purchase_trajectory": trajectory, "decision_calls": len(calls),
                     "acquisition_cost_usd": str(sum((Decimal(str(r["usage"]["cost"])) for r in calls), Decimal(0))),
                     "acquisition_tokens": sum(r["usage"]["total_tokens"] for r in calls),
                     "public_complete_route": route["purchases"], "complete_route_spend": route["spent"],
                     "complete_route_posterior_gap": route_gap,
                     "actual_minus_complete_route_spend": spent-route["spent"]})
    if len(rows) != 72 or len({(r["task_index"], r["condition"]) for r in rows}) != 72:
        raise ValueError("EPISODE_COVERAGE_CHANGED")
    summaries = {}
    for condition in ("acquisition_single", "acquisition_collective"):
        subset = [r for r in rows if r["condition"] == condition]
        summaries[condition] = {
            "episodes": len(subset), "sufficient": sum(r["actual_final_posterior_gap"] <= 1e-12 for r in subset),
            "mean_evidence_spend": mean(r["actual_evidence_spend"] for r in subset),
            "mean_complete_route_spend": mean(r["complete_route_spend"] for r in subset),
            "cheaper_than_complete_route": sum(r["actual_minus_complete_route_spend"] < 0 for r in subset),
            "equal_to_complete_route": sum(r["actual_minus_complete_route_spend"] == 0 for r in subset),
            "dearer_than_complete_route": sum(r["actual_minus_complete_route_spend"] > 0 for r in subset),
            "episodes_buying_after_sufficiency": sum((r["spend_after_sufficient_prefix"] or 0) > 0 for r in subset),
            "decision_calls": sum(r["decision_calls"] for r in subset),
            "acquisition_tokens": sum(r["acquisition_tokens"] for r in subset),
            "acquisition_cost_usd": str(sum((Decimal(r["acquisition_cost_usd"]) for r in subset), Decimal(0)))}
    paired = []
    for index in range(36):
        pair = {r["condition"]: r for r in rows if r["task_index"] == index}
        solo, team = pair["acquisition_single"], pair["acquisition_collective"]
        paired.append({"task_index": index, "single_minus_team_evidence_spend": solo["actual_evidence_spend"]-team["actual_evidence_spend"]})
    signs = Counter("team_cheaper" if r["single_minus_team_evidence_spend"] > 0 else
                    "single_cheaper" if r["single_minus_team_evidence_spend"] < 0 else "tie" for r in paired)
    sources = ["collective_lab/acquisition_headroom_v16.py", "collective_lab/causal_audit_v16.py",
               "tests/test_acquisition_headroom_v16.py"]
    return {"schema": "v16-acquisition-headroom-v1", "scope": "known_development_data_only",
            "new_paid_requests": 0, "new_cost_usd": "0", "execution_authorized": False,
            "evaluation_seeds": None, "automatic_promotion": False,
            "historical_sources_and_acquisition_replay_verified": True,
            "ledger_sha256": _sha256_file(path),
            "sources": {p: _sha256_file(within_root(p)) for p in sources},
            "conditions": summaries, "paired_spend_counts": dict(signs),
            "mean_single_minus_team_evidence_spend": mean(r["single_minus_team_evidence_spend"] for r in paired),
            "pairs": paired, "episodes": rows,
            "limitations": ["Complete route is a feasible public policy, not a minimum-cost bound.",
                            "First sufficient prefix is hindsight analysis, not a deployable stopping policy.",
                            "Atomic bundles are not split using unobserved within-bundle outcomes.",
                            "No prediction of how either model would behave under a smaller wallet.",
                            "No inferential significance claim on these known development cases."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=within_root(OUTPUT))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("OUTPUT_EXISTS")
    result = analyze()
    with args.output.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k: result[k] for k in ("conditions", "paired_spend_counts", "mean_single_minus_team_evidence_spend")}, sort_keys=True))


if __name__ == "__main__":
    main()
