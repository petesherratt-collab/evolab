"""Offline descriptive audit of the completed v1.6 development pilot; no API calls."""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, stdev

from evolutionary_lab.evidence import verify_ledger
from .core import parse_report
from .pilot_v16 import ROOT, validate_prepared, verified_document
from .causal_generator_v16 import generate_causal_case_v16
from .precision_v16 import planning_scenario
from .protocol_v16 import ACQUISITION_CONDITIONS, REASONING_CONDITIONS
from .runner_v16 import score_diagnostics

RUNS = ROOT / "collective_runs"
LEDGER = RUNS / "development-v16-pilot-20261202.jsonl"
MANIFEST = RUNS / "FROZEN_DEVELOPMENT_MANIFEST_CAUSAL_1_6_PREPARED.json"
PERMISSION = RUNS / "CAUSAL_V16_LOCAL_CAP_PERMISSION_20261202.json"
PUBLIC_KEY = RUNS / "collective-freeze-ed25519-public.pem"
OUTPUT = RUNS / "CAUSAL_V16_PILOT_RESULTS_20261203.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close_tree(actual, expected):
    if isinstance(expected, (list, tuple)):
        return isinstance(actual, (list, tuple)) and len(actual) == len(expected) and all(close_tree(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        return (isinstance(actual, dict) and actual.keys() == expected.keys()
                and all(close_tree(actual[k], v) for k, v in expected.items()))
    if type(expected) is float:
        return isinstance(actual, (int, float)) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    return actual == expected


def audit(ledger_path=LEDGER):
    chain = verify_ledger(ledger_path)
    records = [json.loads(line)["payload"] for line in Path(ledger_path).read_text().splitlines()]
    manifest = verified_document(MANIFEST, PUBLIC_KEY)
    permission = verified_document(PERMISSION, PUBLIC_KEY)
    evaluation = verified_document(RUNS / "FROZEN_EVALUATION_CONFIGURATION_CAUSAL_1_6_PREPARED.json", PUBLIC_KEY)
    analysis_plan = verified_document(RUNS / "CAUSAL_V16_EVALUATION_ANALYSIS_PREPARED_20261119.json", PUBLIC_KEY)
    validate_prepared(manifest)
    digest = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    require(records[0] == {"kind": "pilot_started", "permission_sha256": digest(PERMISSION)}, "PERMISSION_MISMATCH")
    require(permission["prepared_manifest_sha256"] == digest(MANIFEST), "MANIFEST_MISMATCH")
    require(evaluation["tasks"] is None and evaluation["master_seed"] is None, "EVALUATION_UNLOCKED")
    kinds = Counter(r["kind"] for r in records)
    require(kinds["pilot_started"] == kinds["pilot_complete"] == 1 and not kinds["pilot_stopped"], "INCOMPLETE_PILOT")
    require(records[-1]["kind"] == "pilot_complete", "MISSING_TERMINAL_RECORD")
    expected = [(t["task_id"], c) for t in manifest["tasks"] for c in t["reasoning_order"] + t["acquisition_order"]]
    starts = [r for r in records if r["kind"] == "causal_v16_condition_started"]
    finals = [r for r in records if r["kind"] == "causal_v16_condition_complete"]
    for rows in (starts, finals):
        require([(r["task_id"], r["condition"]) for r in rows] == expected, "CONDITION_COVERAGE_OR_ORDER")

    pending, settled, completions = {}, {}, {}
    spent = Decimal(0)
    for r in records:
        if r["kind"] == "request_reserved":
            n = r["request_number"]
            require(n == len(settled) + len(pending) + 1, "REQUEST_SEQUENCE")
            require(Decimal(r["confirmed_spent_usd"]) == spent, "RESERVATION_BALANCE")
            pending[n] = Decimal(r["reserved_usd"])
            require(spent + sum(pending.values()) <= Decimal(permission["ceiling_usd"]), "CEILING_EXCEEDED")
        elif r["kind"] == "request_settled":
            n, amount = r["request_number"], Decimal(r["cost_usd"])
            require(n in pending and 0 <= amount <= pending[n], "UNRESERVED_SETTLEMENT")
            require(r["request_id"] not in settled, "DUPLICATE_RECEIPT")
            pending.pop(n)
            settled[r["request_id"]] = amount
            spent += amount
        elif r["kind"] == "causal_v16_completion":
            rid = r["request_id"]
            require(rid in settled and rid not in completions, "COMPLETION_RECEIPT_MISMATCH")
            require(r["finish_reason"] in ("stop", "end_turn"), "UNFINISHED_COMPLETION")
            require(math.isclose(float(settled[rid]), r["usage"]["cost"], abs_tol=1e-12), "RECEIPT_COST_MISMATCH")
            completions[rid] = r
    require(not pending and settled.keys() == completions.keys(), "UNRESOLVED_REQUESTS")
    require(len(settled) == records[-1]["requests"] <= permission["max_requests"], "REQUEST_TOTAL")
    require(spent == Decimal(records[-1]["confirmed_cost_usd"]), "COST_TOTAL")

    by_key = {(r["task_id"], r["condition"]): r for r in finals}
    task_results = []
    for spec in manifest["tasks"]:
        case = generate_causal_case_v16(spec["layout_seed"], spec["task_class"], spec["difficulty"], world_seed=spec["world_seed"])
        require(case.causal_task.fingerprint() == spec["task_fingerprint"], "TASK_CHANGED")
        require(list(case.packet_ids) == spec["packet_ids"] and case.acquisition_budget == spec["acquisition_budget"], "EVIDENCE_CONTRACT_CHANGED")
        world = case.causal_task.worlds[case.causal_task.true_world_index]
        task = {k: spec[k] for k in ("task_index", "task_id", "task_class", "difficulty")}
        task.update(true_fault=world.fault, observation_regime=dict(world.nuisance)["observation_regime"], conditions={})
        for condition in REASONING_CONDITIONS + ACQUISITION_CONDITIONS:
            row = by_key[spec["task_id"], condition]
            require(row["eligible"] and not row["errors"], "INELIGIBLE_CONDITION")
            require(len(row["evidence_ids"]) == len(set(row["evidence_ids"])), "DUPLICATE_EVIDENCE")
            report = parse_report(row["report"], case.task)
            score = score_diagnostics(case, report, row["evidence_ids"])
            require(close_tree(row["score"], score), "SCORE_MISMATCH")
            calls = [r for r in completions.values() if (r["task_id"], r["condition"]) == (spec["task_id"], condition)]
            require(len(calls) == row["api_requests"] <= manifest["compute_plan"]["max_condition_requests"], "CONDITION_CALL_COUNT")
            for field in ("cost", "total_tokens", "prompt_tokens", "completion_tokens"):
                require(math.isclose(sum(c["usage"][field] for c in calls), row["usage"][field], abs_tol=1e-9), "CONDITION_USAGE_MISMATCH")
            require(row["usage"]["total_tokens"] <= manifest["compute_plan"]["upper_bound"], "TOKEN_CEILING_EXCEEDED")
            if condition in REASONING_CONDITIONS:
                require(row["evidence_ids"] == list(case.packet_ids), "REASONING_PACKET_MISMATCH")
                require(all(c["visible_evidence_ids"] == list(case.packet_ids) for c in calls), "VISIBLE_PACKET_MISMATCH")
            else:
                cost = sum(case.task.evidence_map()[eid].cost for eid in row["evidence_ids"])
                require(cost == row["evidence_spent"] <= case.acquisition_budget, "EVIDENCE_BUDGET_MISMATCH")
                require(row["stop_reason"] == "explicit_finish", "ACQUISITION_NOT_EXPLICITLY_FINISHED")
            task["conditions"][condition] = {"score": score, "diagnosis": report.diagnosis,
                "probabilities": report.probabilities, "evidence_ids": row["evidence_ids"],
                "evidence_spent": row["evidence_spent"], "usage": row["usage"], "api_requests": row["api_requests"]}
        task_results.append(task)

    summaries = {}
    for condition in REASONING_CONDITIONS + ACQUISITION_CONDITIONS:
        rows = [r for r in finals if r["condition"] == condition]
        receipts = [settled[rid] for rid, r in completions.items() if r["condition"] == condition]
        summaries[condition] = {
            "tasks": len(rows), "mean_brier": mean(r["score"]["brier_loss"] for r in rows),
            "unique_correct": sum(r["score"]["unique_correct_leader"] for r in rows),
            "tied_lead": sum(r["score"]["tied_lead"] for r in rows),
            "oracle_mismatches_above_1e_minus_12": sum(r["score"]["squared_distance_from_acquired_oracle"] > 1e-12 for r in rows),
            "mean_squared_distance_from_acquired_oracle": mean(r["score"]["squared_distance_from_acquired_oracle"] for r in rows),
            "mean_expected_brier_given_reference_packet": mean(r["score"]["expected_brier_given_reference_packet"] for r in rows),
            "total_tokens": int(sum(r["usage"]["total_tokens"] for r in rows)),
            "requests": sum(r["api_requests"] for r in rows), "cost_usd": str(sum(receipts)),
            "mean_evidence_spent": mean(r["evidence_spent"] for r in rows),
        }
    contrasts = {}
    for name, baseline, treatment in (
        ("primary", "independent_synthesizer", "communicating_collective"),
        ("collective_vs_single", "single_agent", "communicating_collective"),
        ("acquisition", "acquisition_single", "acquisition_collective"),
    ):
        differences = [t["conditions"][baseline]["score"]["brier_loss"] - t["conditions"][treatment]["score"]["brier_loss"] for t in task_results]
        contrasts[name] = {"positive_favors": treatment, "paired_differences_task_order": differences,
                           "mean_difference": mean(differences), "wins": sum(d > 1e-12 for d in differences),
                           "ties": sum(abs(d) <= 1e-12 for d in differences), "losses": sum(d < -1e-12 for d in differences)}
    sd = stdev(contrasts["primary"]["paired_differences_task_order"])
    return {"schema": "causal-v16-pilot-descriptive-results-v1", "date": "2026-12-03",
            "ledger": str(Path(ledger_path).relative_to(ROOT)) if Path(ledger_path).is_relative_to(ROOT) else str(ledger_path),
            "ledger_sha256": digest(ledger_path), "ledger_verification": chain,
            "analyzer_sha256": digest(__file__), "permission_sha256": digest(PERMISSION),
            "model": manifest["model"], "status": "completed_development_only",
            "verified_condition_count": len(finals), "rescored_conditions": len(finals),
            "requests": len(settled), "confirmed_cost_usd": str(spent), "unresolved_reservations": len(pending),
            "ceiling_usd": permission["ceiling_usd"], "record_kinds": dict(kinds),
            "acquisition_status_counts": dict(Counter(r["status"] for r in records if r["kind"] == "causal_v16_acquisition_decision")),
            "conditions": summaries, "contrasts": contrasts, "tasks": task_results,
            "precision": {"overall_pilot_paired_sd": sd, "within_cell_variance_estimable": False,
                "scenarios": [planning_scenario(x) for x in (.1, .2, .3, .5, sd, 1.5*sd)],
                "synthetic_coverage_power_review_complete": False},
            "evaluation_seeds": None, "automatic_promotion": False, "confirmatory_interval": None,
            "limitations": ["One development task per class/band; no within-cell variance estimate.",
                "Observed differences are concentrated in individual tasks; no confirmatory inference.",
                "Equal token ceilings do not imply equal realized token use or dollar cost.",
                "Oracle diagnostics are secondary and do not replace realized Brier as primary.",
                "Precision scenarios are approximations, not sample-size approval or coverage guarantees."]}


if __name__ == "__main__":
    result = audit()
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("status", "verified_condition_count", "requests", "confirmed_cost_usd", "unresolved_reservations")}))
