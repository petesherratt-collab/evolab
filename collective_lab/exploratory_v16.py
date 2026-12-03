"""Separately signed 36-task exploratory campaign, with a ten-dollar ceiling."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import secrets

from .causal_audit_v16 import audit_case
from .causal_generator_v16 import generate_causal_case_v16
from .pilot_v16 import (ROOT, DurableLedger, PilotStop, Transport, Wallet, _sha256_file,
                       check_sources, money, verified_document, within_root, write_signed)
from .pilot_v16_local_cap import LocalCapClient
from .precision_v16 import CELLS
from .protocol_v16 import ACQUISITION_CONDITIONS, REASONING_CONDITIONS, ComputePlanV16, source_hashes
from .runner_v16 import HarnessV16

PREFIX = "collective_runs/CAUSAL_V16_EXPLORATORY_36"
BLUEPRINT = f"{PREFIX}_DESIGN_20261203_V2.json"
SEEDS = f"{PREFIX}_SEEDS_20261203.json"
AUDIT = f"{PREFIX}_AUDIT_20261203.json"
RELEASE = f"{PREFIX}_RELEASE_20261203.json"
LEDGER = "collective_runs/exploratory-v16-36-20261203.jsonl"
PUBLIC_KEY = "collective_runs/collective-freeze-ed25519-public.pem"
ANALYSIS = "collective_runs/CAUSAL_V16_FIXED_MIXTURE_ANALYSIS_PREPARED_20261203.json"
DESIGN = "CAUSAL_1_6_EXPLORATORY_36_DESIGN.md"


def require(ok, reason):
    if not ok:
        raise PilotStop(reason)


def schedule(index):
    repeat, cell = divmod(index, 9)
    order = REASONING_CONDITIONS[repeat:]+REASONING_CONDITIONS[:repeat]
    return list(order), list(ACQUISITION_CONDITIONS[::1 if (repeat+cell)%2 == 0 else -1])


def derive(master, domain, index):
    return int.from_bytes(hashlib.sha256(f"exploratory-v16-36|{domain}|{index}|{master}".encode()).digest()[:8], "big")


def make_blueprint(public_key, private_key):
    require(not within_root(SEEDS).exists() and not within_root(RELEASE).exists(), "DESIGN_MUST_PRECEDE_SEEDS")
    prior_path = within_root("collective_runs/CAUSAL_V16_LOCAL_CAP_PERMISSION_20261202.json")
    prior = verified_document(prior_path, public_key)
    analysis = verified_document(within_root(ANALYSIS), public_key)
    for name, digest in analysis["artifact_sha256"].items():
        require(_sha256_file(within_root("collective_runs/"+name)) == digest, "ANALYSIS_ARTIFACT_CHANGED")
    controls = {name: prior[name] for name in (
        "model", "provider", "max_completion_tokens", "max_serialized_prompt_bytes", "framing_token_allowance",
        "timeout_seconds", "prompt_usd_per_million", "completion_usd_per_million",
        "input_including_cache_usd_per_million", "request_fee_usd")}
    payload = {**controls, "schema": "v16-exploratory-36-design-v1", "date": "2026-12-03",
        "purpose": "exploratory_failure_modes_and_variability", "split": "exploratory_development",
        "task_count": 36, "tasks_per_cell": 4, "cell_order": [list(c) for c in CELLS],
        "compute_plan": ComputePlanV16().mapping(), "reasoning_effort": "medium",
        "ceiling_usd": "10", "max_requests": 1188, "require_provider_key_cap": False,
        "execution_authorized_after_signed_task_freeze": True, "exploratory_seed_generation_allowed": True,
        "evaluation_seed_generation_allowed": False, "confirmatory_claims_allowed": False,
        "automatic_promotion": False, "master_seed": None, "tasks": None,
        "authorization": "User accepted the recommended 36-task exploratory run, estimated $7.30; agent applies a $10 maximum campaign guard.",
        "preseed_revision": "V2 corrects offline analyzer handling of decimal-string mock costs; no task seeds or paid requests existed at revision.",
        "replaces_preseed_design_sha256": _sha256_file(within_root(f"{PREFIX}_DESIGN_20261203.json")),
        "completed_semantic_failures": "retain scores and flags and continue; no outcome-based exclusions or retries",
        "infrastructure_failure": "halt with durable reservations; no automatic retry",
        "analysis_path": ANALYSIS, "analysis_sha256": _sha256_file(within_root(ANALYSIS)),
        "prior_permission_sha256": _sha256_file(prior_path),
        "public_key_sha256": _sha256_file(Path(public_key)), "ledger_path": LEDGER,
        "source_sha256": {**source_hashes(), DESIGN: _sha256_file(within_root(DESIGN))},
    }
    write_signed(within_root(BLUEPRINT), payload, private_key)
    return payload


def prepare(public_key, private_key):
    blueprint_path = within_root(BLUEPRINT)
    plan = verified_document(blueprint_path, public_key)
    require(plan["schema"] == "v16-exploratory-36-design-v1" and plan["tasks"] is None
            and plan["exploratory_seed_generation_allowed"] is True, "SIGNED_EXPLORATORY_DESIGN_REQUIRED")
    require(not within_root(RELEASE).exists(), "RELEASE_ALREADY_EXISTS")
    seed_path = within_root(SEEDS)
    if seed_path.exists():
        seed_record = verified_document(seed_path, public_key)
        require(seed_record["design_sha256"] == _sha256_file(blueprint_path), "SEED_DESIGN_MISMATCH")
    else:
        master = secrets.token_hex(32)
        seed_record = {"schema": "v16-exploratory-36-seed-commitment-v1", "master_seed": master,
            "design_sha256": _sha256_file(blueprint_path), "source_sha256": plan["source_sha256"],
            "seeds": [{"task_index": i, "layout_seed": derive(master, "layout", i),
                       "world_seed": derive(master, "world", i)} for i in range(36)]}
        # Persist this before constructing any task; never resample a failed world.
        write_signed(seed_path, seed_record, private_key)
    prior = verified_document(within_root("collective_runs/FROZEN_DEVELOPMENT_MANIFEST_CAUSAL_1_6_PREPARED.json"), public_key)
    prior_seeds = {t[k] for t in prior["tasks"] for k in ("layout_seed", "world_seed")}
    new_seeds = [t[k] for t in seed_record["seeds"] for k in ("layout_seed", "world_seed")]
    require(len(set(new_seeds)) == 72 and not prior_seeds.intersection(new_seeds), "SEED_COLLISION_REQUIRES_REVIEW")
    tasks, audits = [], []
    for index, seeds in enumerate(seed_record["seeds"]):
        kind, band = CELLS[index % 9]
        case = generate_causal_case_v16(seeds["layout_seed"], kind, band, world_seed=seeds["world_seed"])
        reasoning, acquisition = schedule(index)
        tasks.append({**seeds, "task_class": kind, "difficulty": band,
            "task_id": case.task.task_id, "task_fingerprint": case.causal_task.fingerprint(),
            "packet_ids": list(case.packet_ids), "acquisition_budget": case.acquisition_budget,
            "reasoning_order": reasoning, "acquisition_order": acquisition})
        audits.append(audit_case(case))
        print(json.dumps({"audited_task": index, "passed": audits[-1]["passed"]}), flush=True)
    audit = {"scope": "all_frozen_exploratory_tasks_offline", "paid_requests": 0, "cases": audits,
             "design_sha256": _sha256_file(blueprint_path), "seeds_sha256": _sha256_file(seed_path),
             "passed": all(a["passed"] for a in audits)}
    with within_root(AUDIT).open("x") as stream:
        stream.write(json.dumps(audit, indent=2, sort_keys=True)+"\n")
    require(audit["passed"], "FROZEN_TASK_AUDIT_FAILED_NO_RESAMPLING")
    release = {**plan, "schema": "v16-exploratory-36-release-v1", "execution_authorized": True,
        "design_path": BLUEPRINT, "design_sha256": _sha256_file(blueprint_path),
        "seed_path": SEEDS, "seed_sha256": _sha256_file(seed_path),
        "audit_path": AUDIT, "audit_sha256": _sha256_file(within_root(AUDIT)), "tasks": tasks}
    validate_release(release)
    write_signed(within_root(RELEASE), release, private_key)
    return {"prepared_tasks": len(tasks), "audit_passed": True, "paid_requests": 0}


def validate_release(plan):
    require(plan.get("schema") == "v16-exploratory-36-release-v1" and plan.get("execution_authorized") is True
            and plan.get("split") == "exploratory_development" and plan.get("task_count") == 36
            and plan.get("tasks_per_cell") == 4 and money(plan["ceiling_usd"]) == 10
            and plan.get("max_requests") == 1188 and plan.get("require_provider_key_cap") is False
            and plan.get("confirmatory_claims_allowed") is False and plan.get("automatic_promotion") is False
            and plan.get("evaluation_seed_generation_allowed") is False, "SIGNED_BOUNDED_EXPLORATORY_RELEASE_REQUIRED")
    tasks = plan.get("tasks", [])
    require(len(tasks) == 36 and [t["task_index"] for t in tasks] == list(range(36))
            and len({t["task_id"] for t in tasks}) == 36, "EXACT_TASK_IDENTITIES_REQUIRED")
    require(Counter((t["task_class"], t["difficulty"]) for t in tasks) == Counter({c: 4 for c in CELLS}), "FOUR_TASKS_PER_CELL_REQUIRED")
    require(plan["compute_plan"] == ComputePlanV16().mapping(), "COMPUTE_CONTRACT_CHANGED")
    for i, task in enumerate(tasks):
        require((task["task_class"], task["difficulty"]) == CELLS[i % 9]
                and (task["reasoning_order"], task["acquisition_order"]) == schedule(i), "FROZEN_ORDER_CHANGED")


def load_release(path, public_key):
    plan = verified_document(path, public_key)
    validate_release(plan)
    require(_sha256_file(Path(public_key)) == plan["public_key_sha256"], "SIGNING_KEY_CHANGED")
    for stem in ("design", "seed", "audit", "analysis"):
        require(_sha256_file(within_root(plan[stem+"_path"])) == plan[stem+"_sha256"], "BOUND_INPUT_CHANGED")
    cases = []
    for task in plan["tasks"]:
        case = generate_causal_case_v16(task["layout_seed"], task["task_class"], task["difficulty"], world_seed=task["world_seed"])
        require(case.task.task_id == task["task_id"] and case.causal_task.fingerprint() == task["task_fingerprint"]
                and list(case.packet_ids) == task["packet_ids"] and case.acquisition_budget == task["acquisition_budget"], "TASK_FINGERPRINT_CHANGED")
        cases.append(case)
    return plan, cases


def launch(path, public_key, *, transport_factory=Transport):
    plan, cases = load_release(path, public_key)
    digest = _sha256_file(Path(path))
    with DurableLedger(within_root(plan["ledger_path"])) as ledger:
        rows = ledger.records()
        header = {"kind": "exploratory_started", "permission_sha256": digest}
        require(not rows or rows[0] == header, "CAMPAIGN_PERMISSION_CHANGED")
        if not rows:
            ledger.append(header)
        wallet = Wallet(ledger, ceiling_usd=plan["ceiling_usd"], max_requests=plan["max_requests"])
        expected = [(t["task_id"], c) for t in plan["tasks"] for c in t["reasoning_order"]+t["acquisition_order"]]
        started = [(r["task_id"], r["condition"]) for r in rows if r["kind"] == "causal_v16_condition_started"]
        done = [(r["task_id"], r["condition"]) for r in rows if r["kind"] == "causal_v16_condition_complete"]
        require(started == done == expected[:len(done)] and not any(r["kind"] == "exploratory_stopped" for r in rows), "INTERRUPTED_CAMPAIGN_NO_AUTOMATIC_RETRY")
        if any(r["kind"] == "exploratory_complete" for r in rows):
            require(done == expected, "INCOMPLETE_TERMINAL_RECORD")
            return {"complete": True, "already_complete": True, "cost_usd": str(wallet.spent)}
        client = LocalCapClient(transport_factory(os.environ.get("OPENROUTER_API_KEY"), plan["timeout_seconds"]),
                                wallet, plan, source_check=lambda: check_sources(plan["source_sha256"]))
        harness = HarnessV16(client, ledger)
        completed = set(done)
        try:
            for task, case in zip(plan["tasks"], cases):
                for condition in task["reasoning_order"]+task["acquisition_order"]:
                    if (task["task_id"], condition) in completed:
                        continue
                    result = harness.run_condition(case, condition)
                    completed.add((task["task_id"], condition))
                    # Completed semantic failures stay in the sample; no reruns.
                    print(json.dumps({"task_index": task["task_index"], "condition": condition,
                        "completed_conditions": len(completed), "eligible": result["eligible"],
                        "confirmed_cost_usd": str(wallet.spent)}), flush=True)
        except Exception as exc:
            ledger.append({"kind": "exploratory_stopped", "reason": str(exc), "confirmed_cost_usd": str(wallet.spent),
                           "unresolved_reserved_usd": str(sum(wallet.pending.values()))})
            raise
        ledger.append({"kind": "exploratory_complete", "confirmed_cost_usd": str(wallet.spent), "requests": wallet.requests})
        return {"complete": True, "conditions": len(completed), "confirmed_cost_usd": str(wallet.spent), "requests": wallet.requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("design", "prepare", "run"))
    parser.add_argument("--public-key", type=Path, default=within_root(PUBLIC_KEY))
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    if args.action == "design":
        make_blueprint(args.public_key, args.private_key)
        print(json.dumps({"signed_design": BLUEPRINT, "task_seeds_generated": False, "ceiling_usd": 10}))
    elif args.action == "prepare":
        print(json.dumps(prepare(args.public_key, args.private_key)))
    else:
        print(json.dumps(launch(within_root(RELEASE), args.public_key)))


if __name__ == "__main__":
    main()
