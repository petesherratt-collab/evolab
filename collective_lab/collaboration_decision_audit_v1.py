"""Offline action-value diagnostic for a prospective proposal/review experiment.

Scores the next action with an optimal public continuation, not a model's entire
future policy. Archived pilot first actions are diagnostics, not independent
proposals generated under the new review design. No provider calls or seeds.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path

from .acquisition_pilot_v2 import analyze as replay_pilot, decision, load_plan
from .acquisition_revision_v2 import PublicPlanner
from .pilot_v16 import _sha256_file, within_root

OUTPUT = "collective_runs/COLLABORATION_DECISION_AUDIT_20261208.json"


class ActionValue:
    def __init__(self, spec, wallet):
        self.planner = PublicPlanner(spec)
        self.wallet = wallet
        self.best = lru_cache(None)(self._best)

    def _best(self, state):
        p = self.planner
        spent = sum(p.costs[i] for i, _ in state)
        options = [(p.belief(state)[1], float(spent))]
        for bundle in p.choices(state, self.wallet-spent, "public_optimal"):
            options.append(self.after(state, bundle))
        return min(options, key=lambda x: (round(x[0], 12), round(x[1], 12)))

    def after(self, state, bundle):
        values = [(probability, self.best(child)) for child, probability in self.planner.transitions(state, bundle)]
        return tuple(sum(probability*value[i] for probability, value in values) for i in (0, 1))

    def score(self, proposal, state=()):
        state = tuple(sorted(tuple(pair) for pair in state))
        spent = sum(self.planner.costs[i] for i, _ in state)
        optimum = self.best(state)
        try:
            value, new = decision(json.dumps(proposal), self.planner.spec, state, self.wallet-spent)
            if value["action"] == "buy" and not new:
                raise ValueError("NO_NEW_OBSERVATION")
        except ValueError as exc:
            return {"valid": False, "error": str(exc), "decision_regret": 2.0,
                    "expected_gap": None, "expected_total_spend": None,
                    "excess_spend_at_equal_quality": None}
        chosen = (self.planner.belief(state)[1], float(spent)) if value["action"] == "finish" else self.after(state, new)
        regret = max(0.0, chosen[0]-optimum[0])
        return {"valid": True, "error": None, "decision_regret": regret,
                "expected_gap": chosen[0], "expected_total_spend": chosen[1],
                "optimal_gap": optimum[0], "optimal_expected_spend": optimum[1],
                "excess_spend_at_equal_quality": max(0.0, chosen[1]-optimum[1]) if regret <= 1e-10 else None}


def proposal_views(first, second, visible_index, display_order):
    """Blinded primary contrast; control's visible draft fixed before outputs.

    Returns just proposal objects, never oracle scores or author/condition labels.
    JSON copies prevent downstream mutation from changing the original drafts.
    """
    if type(visible_index) is not int or visible_index not in (0, 1):
        raise ValueError("INVALID_VISIBLE_INDEX")
    if (not isinstance(display_order, (tuple, list)) or len(display_order) != 2
            or any(type(i) is not int for i in display_order) or set(display_order) != {0, 1}):
        raise ValueError("INVALID_DISPLAY_ORDER")
    drafts = [first, second]
    return json.loads(json.dumps({"one_proposal_review": [drafts[visible_index]],
                                 "two_proposal_review": [drafts[i] for i in display_order]}))


def analyze():
    plan = load_plan()
    prior = replay_pilot(plan)
    if not prior["complete"] or prior["unresolved_requests"]:
        raise ValueError("RECONCILED_PILOT_REQUIRED")
    pairs = []
    for task in plan["tasks"]:
        score = ActionValue(task["spec"], task["wallet"])
        episodes = {r["arm"]: r["result"] for r in prior["episode_table"] if r["task_index"] == task["task_index"]}
        first = {arm: value["history"][0]["decision"] for arm, value in episodes.items()}
        key = lambda p: (p["action"], tuple(sorted(p["items"])))
        pairs.append({"task_index": task["task_index"], "task_class": task["spec"]["task_class"],
                      "wallet": task["wallet"], "same_first_purchase": key(first["single"]) == key(first["team"]),
                      "first_decisions": first,
                      "scores": {arm: score.score(proposal) for arm, proposal in first.items()},
                      "team_requests": episodes["team"]["requests"],
                      "team_last_action": episodes["team"]["history"][-1]["decision"]["action"]})
    all_scores = [s for pair in pairs for s in pair["scores"].values()]
    summary = {"archived_pairs": len(pairs), "first_decisions": len(all_scores),
               "purchase_disagreements": sum(not r["same_first_purchase"] for r in pairs),
               "quality_suboptimal_first_decisions": sum(s["decision_regret"] > 1e-10 for s in all_scores),
               "cost_suboptimal_at_equal_quality": sum((s["excess_spend_at_equal_quality"] or 0) > 1e-10 for s in all_scores),
               "team_episodes_reaching_second_participant": sum(r["team_requests"] > 1 for r in pairs)}
    sources = ["COLLABORATION_REVIEW_DESIGN_20261208.md", "collective_lab/collaboration_decision_audit_v1.py",
               "tests/test_collaboration_decision_audit_v1.py"]
    return {"schema": "collaboration-decision-audit-v1", "summary": summary, "pairs": pairs,
            "prior_ledger_sha256": prior["ledger_sha256"], "prior_release_sha256": prior["release_sha256"],
            "sources": {p: _sha256_file(within_root(p)) for p in sources},
            "new_paid_requests": 0, "new_cost_usd": "0", "execution_authorized": False,
            "evaluation_seeds": None, "automatic_promotion": False,
            "limitations": ["Archived solo/team first calls were not produced under the new independent-proposal protocol.",
                            "Scores assume an optimal public continuation; they assess the next decision, not the actual model's future policy.",
                            "No new model proposal, critique, or peer-informed revision has been generated.",
                            "Zero observed quality regret here is not a guarantee for other profiles or model draws."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=within_root(OUTPUT))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("OUTPUT_EXISTS")
    result = analyze()
    with args.output.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps(result["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
