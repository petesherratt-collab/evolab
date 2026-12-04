"""Offline development audit, one deterministic result per acquired episode.

Private labels are used only here for scoring, never passed into the solver.
Existing signatures and the complete frozen acquisition replay are checked first.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from time import perf_counter, process_time

from . import fresh_repair_v16 as fresh
from .fresh_repair_lower_cap_v16 import load_permission
from .oracle import ExactOracle
from .pilot_v16 import _sha256_file, within_root
from .relational_proof_contract_v1 import deterministic_only

OUTPUT = "collective_runs/CAUSAL_V16_RELATIONAL_PROOF_CONTRACT_AUDIT_20261204.json"


def analyze():
    plan = load_permission()
    _, cases = fresh.load_prepared()
    historical = fresh.analyze(plan, cases)
    if not historical["complete"] or historical["unresolved_requests"]:
        raise ValueError("HISTORICAL_RUN_NOT_COMPLETE")
    path = within_root(plan["ledger_path"])
    records = (json.loads(line)["payload"] for line in path.read_text().splitlines())
    episodes = [r for r in records if r["kind"] == "fresh_acquisition_complete"]
    rows = []
    for episode in episodes:
        public = json.loads(episode["public_request"]["messages"][1]["content"])
        task, packet = public["task"], public["evidence_packet"]
        # The replay above verifies these exact inputs against the frozen tasks.
        wall_start, cpu_start = perf_counter(), process_time()
        result = deterministic_only(task, packet)
        wall_seconds, cpu_seconds = perf_counter()-wall_start, process_time()-cpu_start
        loss = None
        if result["status"] == "accepted":
            q = ExactOracle(cases[episode["task_index"]].causal_task).observed_posterior(episode["evidence_ids"])
            loss = sum((result["report"]["probabilities"][c]-q[c])**2 for c in q)
            if loss > 1e-12:
                raise ValueError("BASELINE_DISAGREES_WITH_INDEPENDENT_ORACLE")
        input_bytes = json.dumps({"task": task, "evidence_packet": packet},
                                sort_keys=True, separators=(",", ":")).encode("utf-8")
        rows.append({"episode_index": episode["episode_index"], "task_id": task["task_id"],
                     "task_index": episode["task_index"], "condition": episode["condition"],
                     "method": "deterministic_only", "public_input_sha256": hashlib.sha256(input_bytes).hexdigest(),
                     "solver_wall_seconds": wall_seconds, "solver_cpu_seconds": cpu_seconds,
                     "task_class": task["task_class"], "difficulty": task["difficulty"],
                     "outcome": result, "accepted_posterior_loss": loss,
                     "all_assigned_decision_loss": loss if loss is not None else 2.0})
    accepted = [r for r in rows if r["outcome"]["status"] == "accepted"]
    if len(rows) != 72 or len(accepted) != 16:
        raise ValueError("DEVELOPMENT_COVERAGE_CHANGED")
    sources = ["collective_lab/relational_proof_contract_v1.py",
               "collective_lab/relational_report_guard_candidate.py",
               "collective_lab/relational_proof_contract_audit_v1.py",
               "tests/test_relational_proof_contract_v1.py",
               "CAUSAL_1_6_RELATIONAL_PROOF_CONTRACT.md"]
    return {"schema": "relational-proof-contract-audit-v1", "new_paid_requests": 0,
            "new_cost_usd": "0", "paid_execution_authorized": False, "automatic_promotion": False,
            "scope": "known_development_packets_not_fresh_evaluation",
            "ledger_sha256": _sha256_file(path),
            "historical_source_and_acquisition_replay_verified": True,
            "sources": {p: _sha256_file(within_root(p)) for p in sources},
            "summary": {"episodes": len(rows), "task_blocks": len({r["task_index"] for r in rows}),
                        "status_counts": dict(Counter(r["outcome"]["status"] for r in rows)),
                        "accepted_task_blocks": len({r["task_index"] for r in accepted}),
                        "accepted_correct": len(accepted), "acceptance_coverage": len(accepted)/len(rows),
                        "accepted_mean_posterior_loss": sum(r["accepted_posterior_loss"] for r in accepted)/len(accepted),
                        "all_assigned_mean_decision_loss": sum(r["all_assigned_decision_loss"] for r in rows)/len(rows),
                        "solver_wall_seconds": sum(r["solver_wall_seconds"] for r in rows),
                        "solver_cpu_seconds": sum(r["solver_cpu_seconds"] for r in rows),
                        "model_certificates_evaluated": 0},
            "episodes": rows,
            "limitations": ["Known development cases; no new statistical generalization claim.",
                            "Zero model certificates: deterministic baseline only.",
                            "No inference spend; existing evidence acquisition was not free.",
                            "Non-answer penalty 2 is a prospective decision convention, not a historical rescore."]}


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
