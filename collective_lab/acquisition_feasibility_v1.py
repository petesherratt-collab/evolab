"""Exact offline policy-tree integration on existing development layouts.

Public policies receive only their acquired text. World enumeration is confined
to this evaluator. Random actions are integrated exactly, not sampled as seeds.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from . import fresh_repair_v16 as fresh
from .causal_audit_v16 import public_diagnostic_ids
from .fresh_repair_lower_cap_v16 import load_permission
from .pilot_v16 import _sha256_file, within_root
from .public_acquisition_selectors_v1 import actions, public_state

OUTPUT = "collective_runs/ACQUISITION_FEASIBILITY_20261205.json"
PRESSURES = (50, 75, 100)
POLICIES = ("adaptive_cheapest", "random_feasible", "complete_route")


def structural_cost(public):
    catalogue = {e["evidence_id"]: e for e in public["evidence_catalogue"]}
    routers = [eid for eid, e in catalogue.items() if "Routing check selecting" in e["description"]]
    if len(routers) > 1:
        raise ValueError("MULTIPLE_ROUTERS")
    costs = []
    for branch in ("A", "B") if routers else (None,):
        packet = {routers[0]: f"Routing result: branch {branch} is active."} if routers else {}
        ids = set(public_diagnostic_ids(public, packet)) | set(routers)
        costs.append(sum(catalogue[eid]["cost"] for eid in ids))
    if len(set(costs)) != 1:
        raise ValueError("UNEQUAL_STRUCTURAL_BRANCH_COSTS")
    return costs[0]


class PopulationEvaluator:
    def __init__(self, case):
        self.task = task = case.causal_task
        self.public = case.task.public()
        self.index = task.evidence_index()
        self.costs = {e.evidence_id: e.cost for e in task.evidence}
        self.worlds = task.worlds
        self.candidates = task.candidates
        self.total_weight = sum(w.weight for w in self.worlds)
        self.states = {(): tuple(range(len(self.worlds)))}
        self.full = {}
        groups = defaultdict(list)
        for i, world in enumerate(self.worlds):
            groups[world.outcomes].append(i)
        for indices in groups.values():
            q = self.posterior(indices)
            for i in indices:
                self.full[i] = q
        # Check full-reference equality across ALL outcomes, not just selected truth.
        references = defaultdict(list)
        for i, w in enumerate(self.worlds):
            references[tuple(w.outcomes[self.index[eid]] for eid in case.packet_ids)].append(i)
        for indices in references.values():
            q = self.posterior(indices)
            if any(max(abs(q[c]-self.full[i][c]) for c in self.candidates) > 1e-12 for i in indices):
                raise ValueError("REFERENCE_NOT_FULL_INFORMATION")

    def posterior(self, indices):
        masses = dict.fromkeys(self.candidates, 0.0)
        for i in indices:
            w = self.worlds[i]
            masses[w.fault] += w.weight
        total = sum(masses.values())
        return {c: value/total for c, value in masses.items()}

    def packet(self, state):
        return {eid: self.task.evidence[self.index[eid]].outcome_text[value] for eid, value in state}

    def evaluate(self, budget, policy):
        counter = {"terminal_states": 0, "checked_resolved_states": 0}

        @lru_cache(None)
        def visit(state, decisions):
            indices = self.states[state]
            packet = self.packet(state)
            spent = sum(self.costs[eid] for eid in packet)
            regime = public_state(self.public, packet)
            if policy == "complete_route":
                bundle = tuple(sorted(set(public_diagnostic_ids(self.public, packet))-packet.keys()))
                choices = [(bundle, 1.0)] if bundle and sum(self.costs[e] for e in bundle) <= budget-spent else []
            else:
                choices = actions(self.public, packet, budget-spent, policy)
            resolved = len(regime) == 1
            if not choices or decisions == 6:
                counter["terminal_states"] += 1
                q = self.posterior(indices)
                total = sum(self.worlds[i].weight for i in indices)
                gaps = [sum((q[c]-self.full[i][c])**2 for c in self.candidates) for i in indices]
                if resolved:
                    counter["checked_resolved_states"] += 1
                    if max(gaps) > 1e-12:
                        raise ValueError("FALSE_PUBLIC_SUFFICIENCY_STOP")
                gap = sum(self.worlds[i].weight*g for i, g in zip(indices, gaps))/total
                sufficient = sum(self.worlds[i].weight for i, g in zip(indices, gaps) if g <= 1e-12)/total
                reason = "resolved" if resolved else "decision_limit" if decisions == 6 else "no_affordable_supported_bundle"
                return {"gap": gap, "sufficient_probability": sufficient, "spend": float(spent),
                        "purchases": float(decisions), "stop_probabilities": {reason: 1.0}}
            result = {"gap": 0.0, "sufficient_probability": 0.0, "spend": 0.0,
                      "purchases": 0.0, "stop_probabilities": {}}
            if abs(sum(p for _, p in choices)-1) > 1e-12:
                raise ValueError("ACTION_PROBABILITIES_INVALID")
            total = sum(self.worlds[i].weight for i in indices)
            for bundle, action_probability in choices:
                if not bundle or set(bundle) & packet.keys() or spent+sum(self.costs[e] for e in bundle) > budget:
                    raise ValueError("ILLEGAL_PURCHASE")
                groups = defaultdict(list)
                for i in indices:
                    values = tuple(self.worlds[i].outcomes[self.index[eid]] for eid in bundle)
                    groups[values].append(i)
                for values, child_indices in groups.items():
                    child = tuple(sorted((*state, *zip(bundle, values))))
                    child_indices = tuple(child_indices)
                    if child in self.states and self.states[child] != child_indices:
                        raise ValueError("INFORMATION_STATE_DEPENDS_ON_PATH")
                    self.states[child] = child_indices
                    probability = action_probability*sum(self.worlds[i].weight for i in child_indices)/total
                    sub = visit(child, decisions+1)
                    for key in ("gap", "sufficient_probability", "spend", "purchases"):
                        result[key] += probability*sub[key]
                    for reason, value in sub["stop_probabilities"].items():
                        result["stop_probabilities"][reason] = result["stop_probabilities"].get(reason, 0)+probability*value
            return result

        result = visit((), 0)
        if abs(sum(result["stop_probabilities"].values())-1) > 1e-10:
            raise ValueError("PROBABILITY_MASS_LOST")
        if policy == "complete_route" and budget >= structural_cost(self.public) and result["sufficient_probability"] < 1-1e-10:
            raise ValueError("FULL_BUDGET_ROUTE_NOT_SUFFICIENT")
        return {**result, **counter, "evaluated_states": visit.cache_info().currsize}


def analyze():
    start = perf_counter()
    load_permission()  # Verify frozen signed source commitments; never execute calls.
    _, cases = fresh.load_prepared()
    rows = []
    for index, case in enumerate(cases):
        evaluator = PopulationEvaluator(case)
        k = structural_cost(evaluator.public)
        if k != case.acquisition_budget-{"easy": 2, "moderate": 1, "hard": 2}[case.task.difficulty]:
            raise ValueError("STRUCTURAL_NORMALIZATION_CHANGED")
        for pressure in PRESSURES:
            budget = max(1, k*pressure//100)
            for policy in POLICIES:
                rows.append({"task_index": index, "task_class": evaluator.public["task_class"],
                             "difficulty": evaluator.public["difficulty"], "pressure_percent": pressure,
                             "structural_route_cost": k, "wallet": budget, "policy": policy,
                             "worlds": len(evaluator.worlds), **evaluator.evaluate(budget, policy)})
        print(json.dumps({"layouts_completed": index+1, "of": len(cases), "paid_requests": 0}), flush=True)
    cells = []
    for cls in ("additive", "relational", "coordination_trap"):
        for difficulty in ("easy", "moderate", "hard"):
            for pressure in PRESSURES:
                cell = {"task_class": cls, "difficulty": difficulty, "pressure_percent": pressure, "policies": {}}
                for policy in POLICIES:
                    subset = [r for r in rows if (r["task_class"], r["difficulty"], r["pressure_percent"], r["policy"]) == (cls, difficulty, pressure, policy)]
                    if len(subset) != 4:
                        raise ValueError("CELL_LAYOUT_COUNT_CHANGED")
                    cell["policies"][policy] = {key: mean(r[key] for r in subset) for key in ("gap", "sufficient_probability", "spend", "purchases")}
                cells.append(cell)
    sources = ["collective_lab/public_acquisition_selectors_v1.py", "collective_lab/acquisition_feasibility_v1.py",
               "tests/test_acquisition_feasibility_v1.py"]
    return {"schema": "acquisition-feasibility-v1", "scope": "full_weighted_populations_of_36_existing_development_layouts",
            "new_paid_requests": 0, "new_cost_usd": "0", "execution_authorized": False,
            "automatic_promotion": False, "evaluation_seeds": None,
            "random_policy": "exact_uniform_action_integration_no_sampling_seeds",
            "world_sampling": "all_declared_weights_including_all_trap_nuisance_strata_not_selected_world",
            "sources": {p: _sha256_file(within_root(p)) for p in sources},
            "prepared_sha256": _sha256_file(within_root(fresh.PREPARED)),
            "elapsed_seconds": perf_counter()-start, "cells": cells, "layouts": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=within_root(OUTPUT))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("OUTPUT_EXISTS")
    result = analyze()
    with args.output.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"complete": True, "cells": len(result["cells"]), "rows": len(result["layouts"]), "elapsed_seconds": result["elapsed_seconds"]}))


if __name__ == "__main__":
    main()
