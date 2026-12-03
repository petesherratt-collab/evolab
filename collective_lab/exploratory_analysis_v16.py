"""Reconcile and rescore the signed exploratory campaign without provider calls."""
import json
import math
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import mean, variance

from evolutionary_lab.evidence import verify_ledger
from . import exploratory_v16 as study
from .betting_precision_v16 import fixed_sample_interval
from .core import parse_report
from .pilot_analysis_v16 import close_tree
from .pilot_v16 import _sha256_file, within_root
from .precision_v16 import CELLS
from .protocol_v16 import ACQUISITION_CONDITIONS, REASONING_CONDITIONS
from .runner_v16 import score_diagnostics

OUTPUT = "collective_runs/CAUSAL_V16_EXPLORATORY_36_RESULTS_20261203.json"


def analyze(release, public_key):
    plan, cases = study.load_release(release, public_key)
    path = within_root(plan["ledger_path"])
    chain = verify_ledger(path)
    records = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    check = study.require
    check(records and records[0] == {"kind": "exploratory_started", "permission_sha256": _sha256_file(release)}, "CAMPAIGN_PERMISSION_CHANGED")
    expected = [(t["task_id"], c) for t in plan["tasks"] for c in t["reasoning_order"]+t["acquisition_order"]]
    starts = [r for r in records if r["kind"] == "causal_v16_condition_started"]
    finals = [r for r in records if r["kind"] == "causal_v16_condition_complete"]
    done = [(r["task_id"], r["condition"]) for r in finals]
    check(done == expected[:len(done)], "CONDITION_IDENTITY_OR_ORDER_MISMATCH")
    begun = [(r["task_id"], r["condition"]) for r in starts]
    check(begun == expected[:len(begun)] and len(done) <= len(begun) <= len(done)+1, "CONDITION_START_MISMATCH")
    terminals = [r for r in records if r["kind"] == "exploratory_complete"]
    complete = len(finals) == 216 and len(terminals) == 1 and records[-1]["kind"] == "exploratory_complete"
    check(not terminals or complete, "INVALID_COMPLETION_RECORD")
    pending, settled, completions = {}, {}, {}
    spent = Decimal(0)
    requests = 0
    for r in records:
        if r["kind"] == "request_reserved":
            requests += 1
            check(r["request_number"] == requests and not pending, "RESERVATION_SEQUENCE_INVALID")
            check(Decimal(r["confirmed_spent_usd"]) == spent, "RESERVATION_BALANCE_INVALID")
            pending[requests] = Decimal(r["reserved_usd"])
            check(spent+sum(pending.values()) <= Decimal(plan["ceiling_usd"]), "DOLLAR_CEILING_EXCEEDED")
        elif r["kind"] == "request_settled":
            number, amount, rid = r["request_number"], Decimal(r["cost_usd"]), r["request_id"]
            check(number in pending and rid not in settled and 0 <= amount <= pending[number], "INVALID_SETTLEMENT")
            del pending[number]
            spent += amount
            settled[rid] = amount
        elif r["kind"] == "causal_v16_completion":
            rid = r["request_id"]
            check(rid in settled and rid not in completions, "COMPLETION_RECEIPT_MISMATCH")
            check(math.isclose(float(settled[rid]), float(r["usage"]["cost"]), abs_tol=1e-12), "USAGE_COST_MISMATCH")
            completions[rid] = r
    check(requests <= plan["max_requests"], "REQUEST_LIMIT_EXCEEDED")
    if complete:
        check(not pending and completions.keys() == settled.keys() and terminals[0]["requests"] == requests
              and Decimal(terminals[0]["confirmed_cost_usd"]) == spent, "FINAL_ACCOUNTING_INCOMPLETE")
    case_by_id = {case.task.task_id: case for case in cases}
    spec_by_id = {t["task_id"]: t for t in plan["tasks"]}
    for start in starts:
        check(start["task_fingerprint"] == spec_by_id[start["task_id"]]["task_fingerprint"]
              and start["compute_plan"] == plan["compute_plan"], "START_CONTRACT_CHANGED")
    details = []
    for row in finals:
        case, spec = case_by_id[row["task_id"]], spec_by_id[row["task_id"]]
        report = parse_report(row["report"], case.task) if row["report"] is not None else None
        score = score_diagnostics(case, report, row["evidence_ids"])
        # JSON canonicalization reorders probability keys; tied leader order
        # has no scoring meaning. Preserve the recorded score, compare the set.
        checked_score = {**score, "probability_leaders": sorted(score["probability_leaders"])}
        recorded_score = {**row["score"], "probability_leaders": sorted(row["score"]["probability_leaders"])}
        check(close_tree(checked_score, recorded_score), "SCORE_MISMATCH")
        check(row["eligible"] == (report is not None and not row["errors"]), "ELIGIBILITY_FLAG_MISMATCH")
        calls = [r for r in completions.values() if (r["task_id"], r["condition"]) == (row["task_id"], row["condition"])]
        check(len(calls) == row["api_requests"] <= plan["compute_plan"]["max_condition_requests"], "CONDITION_CALL_COUNT_INVALID")
        for field in ("total_tokens", "prompt_tokens", "completion_tokens"):
            check(math.isclose(sum(float(c["usage"][field]) for c in calls), row["usage"][field], abs_tol=1e-9), "CONDITION_USAGE_MISMATCH")
        # The frozen harness aggregates only numeric usage fields. A provider
        # cost supplied as a decimal string is still settled by the wallet;
        # those receipts, checked above, remain the authoritative cost record.
        if "cost" in row["usage"]:
            numeric_cost = sum(c["usage"]["cost"] for c in calls if isinstance(c["usage"]["cost"], (int, float)))
            check(math.isclose(numeric_cost, row["usage"]["cost"], abs_tol=1e-9), "CONDITION_COST_MISMATCH")
        check(row["usage"]["total_tokens"] <= plan["compute_plan"]["upper_bound"], "CONDITION_TOKEN_LIMIT_EXCEEDED")
        check(len(row["evidence_ids"]) == len(set(row["evidence_ids"])), "DUPLICATE_EVIDENCE")
        if row["condition"] in REASONING_CONDITIONS:
            check(row["evidence_ids"] == list(case.packet_ids) and all(c["visible_evidence_ids"] == list(case.packet_ids) for c in calls), "REASONING_PACKET_MISMATCH")
        else:
            cost = sum(case.task.evidence_map()[eid].cost for eid in row["evidence_ids"])
            check(cost == row["evidence_spent"] <= case.acquisition_budget, "ACQUISITION_ACCOUNTING_MISMATCH")
        details.append({"task_index": spec["task_index"], "task_id": row["task_id"],
                       "task_class": spec["task_class"], "difficulty": spec["difficulty"], **row})
    summaries = {}
    for condition in REASONING_CONDITIONS+ACQUISITION_CONDITIONS:
        rows = [r for r in finals if r["condition"] == condition]
        valid_oracles = [r["score"]["squared_distance_from_acquired_oracle"] for r in rows
                         if r["score"]["squared_distance_from_acquired_oracle"] is not None]
        summaries[condition] = {"completed_tasks": len(rows),
            "mean_brier": mean(r["score"]["brier_loss"] for r in rows) if rows else None,
            "mean_integrity_adjusted_loss": mean(r["score"]["integrity_adjusted_loss"] for r in rows) if rows else None,
            "unique_correct": sum(r["score"]["unique_correct_leader"] for r in rows),
            "tied_lead": sum(r["score"]["tied_lead"] for r in rows), "ineligible": sum(not r["eligible"] for r in rows),
            "malformed_finals": sum(r["score"]["malformed"] for r in rows),
            "oracle_diagnostic_count": len(valid_oracles), "oracle_mismatches": sum(v > 1e-12 for v in valid_oracles),
            "mean_squared_distance_from_acquired_oracle": mean(valid_oracles) if valid_oracles else None,
            "tokens": int(sum(r["usage"]["total_tokens"] for r in rows)),
            "paid_cost_usd": str(sum((settled[rid] for rid, r in completions.items() if r["condition"] == condition), Decimal(0)))}
    contrasts = {}
    by_key = {(r["task_id"], r["condition"]): r for r in finals}
    for name, baseline, treatment in (("primary", "independent_synthesizer", "communicating_collective"),
            ("team_vs_single", "single_agent", "communicating_collective"), ("acquisition", "acquisition_single", "acquisition_collective")):
        pairs = []
        for task in plan["tasks"]:
            a, b = by_key.get((task["task_id"], baseline)), by_key.get((task["task_id"], treatment))
            if a is not None and b is not None:
                pairs.append({"task_index": task["task_index"], "cell": [task["task_class"], task["difficulty"]],
                              "difference": a["score"]["brier_loss"]-b["score"]["brier_loss"]})
        differences = [p["difference"] for p in pairs]
        contrasts[name] = {"positive_favors": treatment, "paired_tasks": len(pairs), "pairs": pairs,
            "mean_difference": mean(differences) if differences else None,
            "wins": sum(d > 1e-12 for d in differences), "ties": sum(abs(d) <= 1e-12 for d in differences),
            "losses": sum(d < -1e-12 for d in differences)}
    interval, cell_variances = None, None
    if complete:
        cells = {cell: [p["difference"] for p in contrasts["primary"]["pairs"] if tuple(p["cell"]) == cell] for cell in CELLS}
        interval = fixed_sample_interval(cells, planned_counts={cell: 4 for cell in CELLS})
        cell_variances = [{"cell": list(cell), "n": 4, "variance": variance(values)} for cell, values in cells.items()]
    return {"schema": "v16-exploratory-36-results-v1", "scope": "exploratory_development_only",
        "complete": complete, "planned_tasks": 36, "planned_conditions": 216, "completed_conditions": len(finals),
        "requests_reserved": requests, "requests_settled": len(settled), "confirmed_cost_usd": str(spent),
        "unresolved_reserved_usd": str(sum(pending.values())), "unresolved_requests": len(pending),
        "ceiling_usd": plan["ceiling_usd"], "ledger_verification": chain, "ledger_sha256": _sha256_file(path),
        "release_sha256": _sha256_file(release), "analyzer_sha256": _sha256_file(Path(__file__)),
        "conditions": summaries, "contrasts": contrasts, "primary_exploratory_interval": interval,
        "primary_cell_variances": cell_variances, "condition_details": details,
        "acquisition_status_counts": dict(Counter(r["status"] for r in records if r["kind"] == "causal_v16_acquisition_decision")),
        "stops": [r for r in records if r["kind"] == "exploratory_stopped"],
        "confirmatory_claim": False, "automatic_promotion": False, "evaluation_seeds": None}


if __name__ == "__main__":
    result = analyze(within_root(study.RELEASE), within_root(study.PUBLIC_KEY))
    with within_root(OUTPUT).open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k: result[k] for k in ("complete", "completed_conditions", "confirmed_cost_usd", "unresolved_requests")}))
