"""Offline raw-response provenance and narrowly scoped public-evidence audit."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from evolutionary_lab.evidence import verify_ledger
from . import acquisition_repair_v16 as known, fresh_repair_v16 as fresh
from .fresh_repair_lower_cap_v16 import load_permission
from .pilot_v16 import _sha256_file, within_root
from .relational_report_guard_candidate import public_calculation, verify_and_build

OUTPUT = "collective_runs/CAUSAL_V16_OUTPUT_CONSISTENCY_AUDIT_20261204.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def scan(path, kind):
    chain = verify_ledger(path)
    records = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    request, body, findings = None, None, []
    for row in records:
        if row["kind"] == "wire_request": request = row["payload"]
        elif row["kind"] == "wire_response": body = row["body"]
        elif row["kind"] == kind:
            completion, report = row["completion"], row["result"]["report"]
            require(body["id"] == completion["request_id"] and body["choices"][0]["message"] == completion["message"], "RAW_RESPONSE_CHANGED")
            raw = json.loads(body["choices"][0]["message"]["content"])
            public = json.loads(request["messages"][1]["content"])
            probabilities = raw["probabilities"]
            total = sum(probabilities.values())
            require(raw["diagnosis"] == report["diagnosis"] and all(
                abs(probabilities[c]/total-report["probabilities"][c]) < 1e-12 for c in probabilities), "PARSER_LABEL_OR_VECTOR_CHANGED")
            leaders = [c for c,p in report["probabilities"].items() if abs(p-max(report["probabilities"].values())) <= 1e-12]
            finding = {"task_index": row["task_index"], "condition": row["condition"], "variant": row["variant"],
                "request_id": completion["request_id"], "raw_response_preserved": True,
                "diagnosis_agrees_with_probability_leader": report["diagnosis"] in leaders,
                "original_loss": row["result"]["loss"], "public_guard_status": "unsupported",
                "finish_reason": body["choices"][0]["finish_reason"]}
            task = public["task"]
            if task["task_class"] == "relational" and task["difficulty"] in {"easy", "moderate"}:
                calc = public_calculation(task, public["evidence_packet"])
                loss = sum((report["probabilities"][c]-calc["posterior"][c])**2 for c in calc["posterior"])
                require(abs(loss-row["result"]["loss"]) < 1e-12, "PUBLIC_CHECK_DISAGREES_WITH_FROZEN_SCORE")
                finding.update(public_guard_status="resolved", public_posterior_matches_report=loss <= 1e-12)
            if kind == "fresh_final_complete" and (row["task_index"],row["condition"],row["variant"]) == (16,"acquisition_collective","C"):
                calc = public_calculation(task, public["evidence_packet"])
                certificate = {"pairs": calc["pairs"], "observed_regime": calc["observed_regime"]}
                generated = verify_and_build(task,public["evidence_packet"],certificate)
                conflicting = deepcopy(certificate); conflicting["observed_regime"] = raw["diagnosis"]
                try:
                    verify_and_build(task,public["evidence_packet"],conflicting)
                except ValueError as exc:
                    rejected = str(exc)
                else:
                    raise ValueError("CONTRADICTORY_REGIME_ACCEPTED")
                finding["target_trace"] = {
                    "raw_report": raw, "raw_field_order": list(raw), "raw_probability_order": list(probabilities),
                    "public_candidate_order": task["candidates"], "completion_tokens": completion["usage"]["completion_tokens"],
                    "completion_cap": request["max_tokens"],
                    "terminal_acquisition_decision": public["history"][-1]["decision"],
                    "public_calculation": calc, "offline_constructed_certificate": certificate,
                    "certificate_origin": "constructed_offline_not_a_model_response",
                    "prototype_generated_report": generated, "conflicting_regime_rejected": rejected,
                    "historical_score_preserved": True}
            findings.append(finding)
    return {"path": str(path.relative_to(within_root('.'))), "sha256": _sha256_file(path),
            "chain": chain, "reports": findings}


def analyze():
    fresh_plan = load_permission()
    known_plan, _ = known.load_plan()
    studies = [scan(within_root(fresh_plan["ledger_path"]),"fresh_final_complete"),
               scan(within_root(known_plan["ledger_path"]),"repair_call_complete")]
    reports = [r for study in studies for r in study["reports"]]
    resolved = [r for r in reports if r["public_guard_status"] == "resolved"]
    mismatches = [r for r in resolved if not r["public_posterior_matches_report"]]
    require(len(reports) == 312 and len(resolved) == 48 and len(mismatches) == 1, "AUDIT_COVERAGE_CHANGED")
    require(all(r["diagnosis_agrees_with_probability_leader"] for r in reports), "NEW_STRUCTURED_FIELD_DISAGREEMENT")
    return {"schema":"v16-output-consistency-audit-v1","paid_requests":0,"new_cost_usd":"0",
        "studies":studies,"summary":{"raw_reports_verified":312,"diagnosis_probability_disagreements":0,
            "historical_posterior_mismatches":sum(r["original_loss"] > 1e-12 for r in reports),
            "public_relational_reports_checked":48,"public_relational_mismatches":1,"unsupported_reports":264},
        "limitations":["No general free-text rationale contradiction detector was used.",
            "The verifier is a separate hybrid method; its certificate was constructed offline, not generated by a model.",
            "Hard, additive, trap and unresolved packets are outside the prototype's scope.",
            "No historical scores, prompts, seeds or execution policies were changed."],
        "automatic_promotion":False,"execution_authorized":False,
        "audit_source_sha256":_sha256_file(Path(__file__)),
        "guard_source_sha256":_sha256_file(within_root("collective_lab/relational_report_guard_candidate.py"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=within_root(OUTPUT))
    args = parser.parse_args()
    require(not args.output.exists(),"OUTPUT_EXISTS")
    result = analyze()
    with args.output.open("x") as stream: stream.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result["summary"],sort_keys=True))


if __name__ == "__main__": main()
