"""Fresh-task repair screen: prospective strata, shared acquisition, bounded finals."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from dataclasses import asdict, replace
from decimal import Decimal
import hashlib
import json
import math
import os
from pathlib import Path
import random
import secrets
from statistics import mean

from evolutionary_lab.evidence import verify_ledger
from .acquisition_repair_v16 import RecordingTransport, score_completion
from .acquisition_trace_audit_v16 import ReplayClient, ReplayLedger, digest, final_variant
from .betting_precision_v16 import fixed_sample_interval
from .causal_audit_v16 import public_diagnostic_ids, public_signature
from .causal_generator_v16 import generate_causal_case_v16
from .exploratory_v16 import PUBLIC_KEY
from .oracle import ExactOracle
from .openrouter import Completion
from .pilot_analysis_v16 import close_tree
from .pilot_v16 import (DurableLedger, PilotStop, Transport, Wallet, _sha256_file,
                       check_sources, money, verified_document, within_root, write_signed)
from .pilot_v16_local_cap import LocalCapClient
from .precision_v16 import CELLS
from .protocol_v13 import lens_charter
from .protocol_v16 import ComputePlanV16, DISCIPLINE, source_hashes
from .runner import _report_contract, _report_response_format
from .runner_v12 import ConditionTokenGate
from .runner_v16 import HarnessV16

PREFIX = "collective_runs/CAUSAL_V16_FRESH_REPAIR_20261204"
DESIGN = "CAUSAL_1_6_FRESH_REPAIR_VALIDATION.md"
BLUEPRINT = PREFIX+"_DESIGN.json"
SEEDS = PREFIX+"_SEEDS.json"
PREPARED = PREFIX+"_PREPARED.json"
PERMISSION = PREFIX+"_PERMISSION.json"
LEDGER = "collective_runs/fresh-repair-v16-20261204.jsonl"
VARIANTS = ("A", "C", "D")


def require(value, reason):
    if not value:
        raise PilotStop(reason)


def derive(master, domain, index):
    return int.from_bytes(hashlib.sha256(f"fresh-repair-v16|{domain}|{index}|{master}".encode()).digest()[:8], "big")


def allocation(master):
    rows = []
    for cell in CELLS:
        for repeat in range(4):
            index = len(rows)
            rows.append({"task_index": index, "task_class": cell[0], "difficulty": cell[1],
                "layout_seed": derive(master, "layout", index), "world_seed": derive(master, "world", index),
                "stratum": {"calibration_inverted": bool(repeat//2), "source_stale": bool(repeat%2)}
                if cell[0] == "coordination_trap" else None})
    return rows


def generate(spec):
    case = generate_causal_case_v16(spec["layout_seed"], spec["task_class"], spec["difficulty"], world_seed=spec["world_seed"])
    task = case.causal_task
    if spec["stratum"] is not None:
        candidates, boundaries, total = [], [], 0
        for i, world in enumerate(task.worlds):
            if all(world.nuisance_mapping()[k] == v for k,v in spec["stratum"].items()):
                require(world.weight == int(world.weight) and world.weight > 0, "NONINTEGER_WORLD_WEIGHT")
                total += int(world.weight)
                candidates.append(i); boundaries.append(total)
        require(total > 0, "EMPTY_STRATUM")
        rng = random.Random(derive(str(spec["world_seed"]), "conditional-ticket", 0))
        chosen = candidates[bisect_right(boundaries, rng.randrange(total))]
        task = replace(task, true_world_index=chosen, correct_candidate=task.worlds[chosen].fault)
    identity = {k: spec[k] for k in ("layout_seed", "world_seed", "task_class", "difficulty", "stratum")}
    task = replace(task, task_id="fresh-repair-v16-"+digest(identity)[:24])
    return replace(case, causal_task=task)


def audit_selected(case, spec):
    task, public, packet = case.causal_task, case.task.public(), case.packet()
    oracle = ExactOracle(task)
    regime = public_signature(public, packet)
    q = oracle.observed_posterior(case.packet_ids)
    all_q = oracle.observed_posterior(task.evidence_index())
    route = set(public_diagnostic_ids(public, packet))
    route.update(e["evidence_id"] for e in public["evidence_catalogue"] if "Routing check selecting" in e["description"])
    checks = {
        "public_decode_matches_regime": regime == task.worlds[task.true_world_index].nuisance_mapping()["observation_regime"],
        "reference_equals_full_posterior": all(abs(q[c]-all_q[c]) < 1e-12 for c in q),
        "posterior_matches_disclosed_reliability": all(abs(q[c]-(case.faithful_probability if c == regime else (1-case.faithful_probability)/4)) < 1e-12 for c in q),
        "public_route_affordable": sum(case.task.evidence_map()[eid].cost for eid in route) <= case.acquisition_budget,
    }
    if spec["stratum"] is not None:
        masses = Counter()
        for world in task.worlds:
            n = world.nuisance_mapping()
            masses[n["calibration_inverted"], n["source_stale"]] += int(world.weight)
        checks["four_equal_population_strata"] = len(masses) == 4 and len(set(masses.values())) == 1
        selected = task.worlds[task.true_world_index].nuisance_mapping()
        checks["assigned_stratum_selected"] = all(selected[k] == v for k,v in spec["stratum"].items())
    require(all(checks.values()), "FRESH_TASK_AUDIT_FAILED")
    return checks


def historical_seeds():
    seeds, hashes = set(), {}
    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in ("layout_seed", "world_seed") and type(child) is int: seeds.add(child)
                else: visit(child)
        elif isinstance(value, list):
            for child in value: visit(child)
    for path in sorted(within_root("collective_runs").glob("*.json")):
        if path.name.startswith("CAUSAL_V16_FRESH_REPAIR_") or "PREFLIGHT" in path.name: continue
        value = json.loads(path.read_text())
        before = len(seeds); visit(value)
        if len(seeds) > before: hashes[str(path.relative_to(within_root(".")))] = _sha256_file(path)
    return seeds, hashes


def prepare(private_key):
    if not within_root(BLUEPRINT).exists():
        prior = verified_document(within_root("collective_runs/CAUSAL_V16_ACQUISITION_REPAIR_20261204_RELEASE.json"), within_root(PUBLIC_KEY))
        controls = {k: prior[k] for k in ("model", "provider", "max_completion_tokens", "max_serialized_prompt_bytes",
            "framing_token_allowance", "timeout_seconds", "prompt_usd_per_million", "completion_usd_per_million",
            "input_including_cache_usd_per_million", "request_fee_usd")}
        payload = {**controls, "schema": "v16-fresh-repair-design-v1", "execution_authorized": False,
            "proposed_ceiling_usd": "5", "max_requests": 648, "require_provider_key_cap": False,
            "task_count": 36, "episodes_per_task": 2, "variants": list(VARIANTS),
            "analysis": "fixed-sample-mixture-95pct-primary-A-minus-C-task-blocked",
            "design_sha256": _sha256_file(within_root(DESIGN)),
            "source_sha256": {**source_hashes(), DESIGN: _sha256_file(within_root(DESIGN))},
            "public_key_sha256": _sha256_file(within_root(PUBLIC_KEY)),
            "split": "fresh_exploratory_repair_validation", "automatic_promotion": False,
            "old_confirmatory_evaluation_authorized": False, "ledger_path": LEDGER}
        write_signed(within_root(BLUEPRINT), payload, private_key)
    blueprint = verified_document(within_root(BLUEPRINT), within_root(PUBLIC_KEY))
    require(not within_root(PREPARED).exists(), "PREPARED_ALREADY_EXISTS")
    if not within_root(SEEDS).exists():
        old, old_hashes = historical_seeds()
        specs = allocation(secrets.token_hex(32))
        new = [s[k] for s in specs for k in ("layout_seed", "world_seed")]
        require(len(set(new)) == 72 and not old.intersection(new), "SEED_COLLISION_NO_AUTOMATIC_RESAMPLE")
        seed = {"schema": "v16-fresh-repair-seeds-v1", "source_sha256": blueprint["source_sha256"],
            "blueprint_sha256": _sha256_file(within_root(BLUEPRINT)), "historical_seed_sources": old_hashes,
            "historical_distinct_seeds": len(old), "specs": specs}
        write_signed(within_root(SEEDS), seed, private_key)
    seed = verified_document(within_root(SEEDS), within_root(PUBLIC_KEY))
    require(seed["blueprint_sha256"] == _sha256_file(within_root(BLUEPRINT)), "SEED_DESIGN_CHANGED")
    tasks = []
    for spec in seed["specs"]:
        case = generate(spec)
        checks = audit_selected(case, spec)
        tasks.append({**spec, "task_id": case.task.task_id, "fingerprint": case.causal_task.fingerprint(),
                      "packet_ids": list(case.packet_ids), "acquisition_budget": case.acquisition_budget,
                      "offline_checks": checks})
        print(json.dumps({"offline_tasks_checked": len(tasks), "paid_requests": 0}), flush=True)
    order = list(range(36)); random.Random(2026120402).shuffle(order)
    schedule = []
    for position,index in enumerate(order):
        conditions = ["acquisition_single", "acquisition_collective"][::1 if position%2 == 0 else -1]
        offset = position%3
        variants = list(VARIANTS[offset:]+VARIANTS[:offset])
        for condition in conditions:
            schedule.append({"task_index": index, "condition": condition, "variants": variants})
    prepared = {**blueprint, "schema": "v16-fresh-repair-prepared-v1", "tasks": tasks, "schedule": schedule,
        "blueprint_sha256": _sha256_file(within_root(BLUEPRINT)), "seeds_sha256": _sha256_file(within_root(SEEDS))}
    write_signed(within_root(PREPARED), prepared, private_key)
    return {"prepared": True, "tasks": 36, "paid_requests": 0, "execution_authorized": False, "proposed_ceiling_usd": "5"}


def load_prepared():
    plan = verified_document(within_root(PREPARED), within_root(PUBLIC_KEY))
    require(plan["schema"] == "v16-fresh-repair-prepared-v1" and plan["execution_authorized"] is False, "NONEXECUTABLE_PREPARATION_REQUIRED")
    require(plan["blueprint_sha256"] == _sha256_file(within_root(BLUEPRINT))
            and plan["seeds_sha256"] == _sha256_file(within_root(SEEDS))
            and plan["public_key_sha256"] == _sha256_file(within_root(PUBLIC_KEY)), "BOUND_ARTIFACT_CHANGED")
    require(len(plan["tasks"]) == 36 and len(plan["schedule"]) == 72, "ALLOCATION_CHANGED")
    cases = []
    for spec in plan["tasks"]:
        case = generate(spec)
        require(case.task.task_id == spec["task_id"] and case.causal_task.fingerprint() == spec["fingerprint"], "TASK_CHANGED")
        cases.append(case)
    return plan, cases


def authorize(private_key, approved_ceiling):
    plan, _ = load_prepared()
    require(money(approved_ceiling) == money(plan["proposed_ceiling_usd"]) == 5, "EXPLICIT_FIVE_DOLLAR_APPROVAL_REQUIRED")
    permission = {**plan, "execution_authorized": True, "ceiling_usd": "5",
                  "schema": "v16-fresh-repair-permission-v1", "prepared_sha256": _sha256_file(within_root(PREPARED))}
    write_signed(within_root(PERMISSION), permission, private_key)
    return {"authorized": True, "ceiling_usd": "5"}


class AcquisitionOnly(HarnessV16):
    def _report(self, task, packet, *, phase, instruction, history, reserve_after=0):
        require(phase == "final", "UNEXPECTED_REPORT_PHASE")
        payload = {"task": task.public(), "evidence_packet": packet, "perspective_charter": lens_charter(),
                   "history": history, "instruction": instruction+" "+_report_contract(task)}
        self.final_request = {"messages": [{"role": "system", "content": DISCIPLINE},
            {"role": "user", "content": json.dumps(payload, sort_keys=True)}], "tools": None,
            "response_format": _report_response_format(task), "max_tokens": 1800,
            "seed": int.from_bytes(hashlib.sha256(f"{task.task_id}|final".encode()).digest()[:4], "big")}
        return None

    def acquire(self, case, condition):
        self.condition, self.errors, self.completions = condition, [], []
        self.gate = ConditionTokenGate(ComputePlanV16())
        _, packet, spent, stop = self._acquire(case)
        return self.final_request, {"evidence_ids": sorted(packet), "evidence_spent": spent,
                                   "stop_reason": stop, "decision_errors": self.errors}


class CheckedClient(LocalCapClient):
    def complete(self, *args, **kwargs):
        completion = super().complete(*args, **kwargs)
        require(completion.provider == "OpenAI" and bool(completion.request_id), "PROVIDER_OR_REQUEST_ID_CHANGED")
        total = completion.usage.get("total_tokens")
        require(type(total) in (int,float) and math.isfinite(total) and total > 0, "USAGE_INVALID")
        return completion


def run(plan, cases, *, transport_factory=Transport):
    require(plan.get("execution_authorized") is True and money(plan["ceiling_usd"]) == 5, "PAID_EXECUTION_NOT_AUTHORIZED")
    header = {"kind": "fresh_repair_started", "permission_sha256": _sha256_file(within_root(PERMISSION))}
    with DurableLedger(within_root(plan["ledger_path"])) as ledger:
        rows = ledger.records()
        wallet = Wallet(ledger, ceiling_usd=plan["ceiling_usd"], max_requests=648)
        require(not rows or rows[0] == header, "PERMISSION_CHANGED")
        if rows and rows[-1]["kind"] == "fresh_repair_complete": return {"already_complete": True, "cost_usd": str(wallet.spent)}
        require(not rows, "INTERRUPTED_RUN_NO_AUTOMATIC_RESUME")
        ledger.append(header)
        transport = RecordingTransport(transport_factory(os.environ.get("OPENROUTER_API_KEY"),plan["timeout_seconds"]),ledger)
        client = CheckedClient(transport,wallet,plan,source_check=lambda:check_sources(plan["source_sha256"]))
        harness = AcquisitionOnly(client,ledger)
        try:
            for episode_index, entry in enumerate(plan["schedule"]):
                case = cases[entry["task_index"]]
                identity = {"episode_index": episode_index, "task_index": entry["task_index"],
                            "task_id": case.task.task_id, "condition": entry["condition"]}
                ledger.append({"kind": "fresh_acquisition_started", **identity})
                request, acquisition = harness.acquire(case, entry["condition"])
                ledger.append({"kind": "fresh_acquisition_complete", **identity, **acquisition,
                               "public_request": request})
                # Oracle is scoring-only; it never enters a model request or history.
                oracle = ExactOracle(case.causal_task)
                q = oracle.observed_posterior(acquisition["evidence_ids"])
                full = oracle.observed_posterior(case.packet_ids)
                fixture = {"public_request": request, "audit_only_labels": {"expected_posterior": q}}
                for variant in entry["variants"]:
                    candidate = final_variant(request,history_present=variant != "D",explicit_calibration=variant != "A")
                    ledger.append({"kind": "fresh_final_started", **identity, "variant": variant, "request_sha256": digest(candidate)})
                    completion = client.complete(**candidate)
                    result = score_completion(completion,fixture)
                    probabilities = result["report"]["probabilities"] if result["valid"] else None
                    result["full_posterior_distance"] = sum((probabilities[c]-full[c])**2 for c in full) if probabilities else 2.
                    result["latent_fault_brier"] = sum((probabilities[c]-int(c == case.task.correct_candidate))**2 for c in full) if probabilities else 2.
                    ledger.append({"kind": "fresh_final_complete", **identity, "variant": variant,
                                   "completion": asdict(completion), "result": result})
                ledger.append({"kind": "fresh_episode_complete", **identity,
                    "information_sufficient": all(abs(q[c]-full[c]) < 1e-12 for c in q)})
                print(json.dumps({"episodes_completed":episode_index+1,"confirmed_cost_usd":str(wallet.spent)}),flush=True)
        except Exception as exc:
            ledger.append({"kind":"fresh_repair_stopped","reason":str(exc),"confirmed_cost_usd":str(wallet.spent),
                           "unresolved_reserved_usd":str(sum(wallet.pending.values()))})
            raise
        ledger.append({"kind":"fresh_repair_complete","requests":wallet.requests,"confirmed_cost_usd":str(wallet.spent)})
        return {"complete":True,"requests":wallet.requests,"confirmed_cost_usd":str(wallet.spent)}


def primary_summary(table, specs):
    require(len(table) == 72 and all(set(row["variants"]) == set(VARIANTS) for row in table), "FULL_SAMPLE_REQUIRED")
    cells = {cell: [] for cell in CELLS}
    task_rows = []
    for spec in specs:
        rows = [r for r in table if r["task_index"] == spec["task_index"]]
        require(len(rows) == 2 and {r["condition"] for r in rows} == {"acquisition_single","acquisition_collective"}, "TASK_PAIR_CHANGED")
        differences = {"A_minus_C":mean(r["variants"]["A"]["loss"]-r["variants"]["C"]["loss"] for r in rows),
            "A_minus_D":mean(r["variants"]["A"]["loss"]-r["variants"]["D"]["loss"] for r in rows),
            "C_minus_D":mean(r["variants"]["C"]["loss"]-r["variants"]["D"]["loss"] for r in rows)}
        cells[spec["task_class"],spec["difficulty"]].append(differences["A_minus_C"])
        task_rows.append({"task_index":spec["task_index"],**differences})
    interval = fixed_sample_interval(cells,planned_counts={cell:4 for cell in CELLS},confidence=.95)
    halfwidth = 4*math.sqrt(math.log(40)/(2*36))
    return {"tasks":task_rows,"primary_interval":interval,
        "hoeffding_interval":[max(-2,interval["estimate"]-halfwidth),min(2,interval["estimate"]+halfwidth)],
        "hoeffding_halfwidth":halfwidth,"minimum_worst_case_tasks_for_005_halfwidth":math.ceil(8*math.log(40)/.05**2)}


def analyze(plan, cases):
    path = within_root(plan["ledger_path"])
    chain = verify_ledger(path)
    rows = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    require(rows[0] == {"kind":"fresh_repair_started","permission_sha256":_sha256_file(within_root(PERMISSION))}, "PERMISSION_CHANGED")
    reserves = [r for r in rows if r["kind"] == "request_reserved"]
    receipts = [r for r in rows if r["kind"] == "request_settled"]
    require(len(receipts) <= len(reserves) <= len(receipts)+1, "ACCOUNTING_ORDER_INVALID")
    spent = Decimal(0)
    for i,reservation in enumerate(reserves):
        require(reservation["request_number"] == i+1 and money(reservation["confirmed_spent_usd"]) == spent
            and spent+money(reservation["reserved_usd"]) <= money(plan["ceiling_usd"]), "RESERVATION_CHANGED")
        if i < len(receipts):
            require(receipts[i]["request_number"] == i+1 and money(receipts[i]["cost_usd"]) <= money(reservation["reserved_usd"]), "SETTLEMENT_CHANGED")
            spent += money(receipts[i]["cost_usd"])
    require(len(reserves) <= 648, "REQUEST_LIMIT_EXCEEDED")
    finals = [r for r in rows if r["kind"] == "fresh_final_complete"]
    acquisitions = [r for r in rows if r["kind"] == "fresh_acquisition_complete"]
    episodes = [r for r in rows if r["kind"] == "fresh_episode_complete"]
    complete = rows[-1]["kind"] == "fresh_repair_complete" and len(acquisitions) == len(episodes) == 72 and len(finals) == 216
    summary = {"complete":complete,"completed_finals":len(finals),"completed_episodes":len(episodes),
        "confirmed_cost_usd":str(spent),"unresolved_requests":len(reserves)-len(receipts),
        "ledger_verification":chain,"ledger_sha256":_sha256_file(path),
        "permission_sha256":_sha256_file(within_root(PERMISSION)),
        "scope":"fresh_exploratory_repair_validation","automatic_promotion":False}
    if not complete:
        return {**summary,"primary_interval":None,"reason":"Incomplete fixed sample; preserve ledger and reconcile before any further action."}
    require(len(reserves) == len(receipts) and rows[-1]["requests"] == len(receipts)
        and money(rows[-1]["confirmed_cost_usd"]) == spent, "FINAL_ACCOUNTING_CHANGED")
    requests, completions, table = [], [], []
    for episode_index,entry in enumerate(plan["schedule"]):
        case = cases[entry["task_index"]]
        acquisition = acquisitions[episode_index]
        identity = {"episode_index":episode_index,"task_index":entry["task_index"],"task_id":case.task.task_id,"condition":entry["condition"]}
        require(all(acquisition[k] == v and episodes[episode_index][k] == v for k,v in identity.items()), "EPISODE_ORDER_CHANGED")
        calls = [r for r in rows if r["kind"] == "causal_v16_completion" and r["task_id"] == case.task.task_id and r["condition"] == entry["condition"]]
        client, replay_ledger = ReplayClient(calls), ReplayLedger()
        public_request,replayed = AcquisitionOnly(client,replay_ledger).acquire(case,entry["condition"])
        require(public_request == acquisition["public_request"] and all(acquisition[k] == v for k,v in replayed.items()), "ACQUISITION_REPLAY_CHANGED")
        saved = [r for r in rows if r["kind"].startswith("causal_v16_") and r["task_id"] == case.task.task_id and r["condition"] == entry["condition"]]
        require(close_tree(replay_ledger.rows,saved), "ACQUISITION_EVENTS_CHANGED")
        requests.extend(client.requests); completions.extend(calls)
        oracle = ExactOracle(case.causal_task)
        q,full = oracle.observed_posterior(acquisition["evidence_ids"]),oracle.observed_posterior(case.packet_ids)
        sufficient = all(abs(q[c]-full[c]) < 1e-12 for c in q)
        require(episodes[episode_index]["information_sufficient"] == sufficient,"SUFFICIENCY_CHANGED")
        fixture = {"public_request":public_request,"audit_only_labels":{"expected_posterior":q}}
        variants = {}
        for offset,variant in enumerate(entry["variants"]):
            final = finals[episode_index*3+offset]
            require(all(final[k] == v for k,v in identity.items()) and final["variant"] == variant,"FINAL_ORDER_CHANGED")
            request = final_variant(public_request,history_present=variant != "D",explicit_calibration=variant != "A")
            requests.append(request); completions.append(final["completion"])
            result = score_completion(Completion(**final["completion"]),fixture)
            p = result["report"]["probabilities"] if result["valid"] else None
            result["full_posterior_distance"] = sum((p[c]-full[c])**2 for c in full) if p else 2.
            result["latent_fault_brier"] = sum((p[c]-int(c == case.task.correct_candidate))**2 for c in full) if p else 2.
            require(close_tree(result,final["result"]),"SCORE_CHANGED")
            variants[variant] = result
        spec = plan["tasks"][entry["task_index"]]
        table.append({**identity,"task_class":spec["task_class"],"difficulty":spec["difficulty"],"stratum":spec["stratum"],
            "information_sufficient":sufficient,"acquisition":replayed,"variants":variants})
    wires = [r["payload"] for r in rows if r["kind"] == "wire_request"]
    bodies = [r["body"] for r in rows if r["kind"] == "wire_response"]
    require(len(wires) == len(bodies) == len(requests) == len(receipts),"REQUEST_COUNTS_CHANGED")
    for wire,body,request,receipt,completion in zip(wires,bodies,requests,receipts,completions):
        require(all(wire[k] == request[k] for k in ("messages","response_format","max_tokens","seed"))
            and wire["model"] == plan["model"] and wire["provider"]["only"] == [plan["provider"]]
            and wire["provider"]["allow_fallbacks"] is False,"WIRE_REQUEST_CHANGED")
        require(body["model"] == plan["model"] and body["provider"] == "OpenAI"
            and body["id"] == receipt["request_id"] == completion["request_id"]
            and body["usage"] == completion["usage"] and body["choices"][0]["message"] == completion["message"]
            and money(body["usage"]["cost"]) == money(receipt["cost_usd"]),"WIRE_RESPONSE_CHANGED")
    variants = {v:{"mean_loss":mean(r["variants"][v]["loss"] for r in table),
        "oracle_matches":sum(r["variants"][v]["oracle_match"] for r in table),
        "invalid":sum(not r["variants"][v]["valid"] for r in table),
        "tokens":sum(r["completion"]["usage"]["total_tokens"] for r in finals if r["variant"] == v),
        "final_cost_usd":str(sum((money(r["completion"]["usage"]["cost"]) for r in finals if r["variant"] == v),Decimal(0)))} for v in VARIANTS}
    new_failures = [{"task_index":r["task_index"],"condition":r["condition"]} for r in table
                    if r["variants"]["A"]["oracle_match"] and not r["variants"]["C"]["oracle_match"]]
    new_invalid = sum(r["variants"]["A"]["valid"] and not r["variants"]["C"]["valid"] for r in table)
    return {**summary,"episode_table":table,"variants":variants,"analysis":primary_summary(table,plan["tasks"]),
        "information_sufficient_episodes":sum(r["information_sufficient"] for r in table),
        "new_C_failures":new_failures,"new_C_invalid":new_invalid,
        "promising_screen":variants["C"]["mean_loss"] < variants["A"]["mean_loss"] and not new_failures and not new_invalid}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","verify","authorize","run","analyze"))
    parser.add_argument("--private-key",type=Path)
    parser.add_argument("--approved-ceiling")
    args = parser.parse_args()
    if args.action == "prepare": result = prepare(args.private_key)
    elif args.action == "authorize": result = authorize(args.private_key,args.approved_ceiling)
    else:
        prepared,cases = load_prepared()
        if args.action == "verify": result = {"verified":True,"tasks":len(cases),"execution_authorized":False}
        else:
            plan = verified_document(within_root(PERMISSION),within_root(PUBLIC_KEY))
            require(plan["prepared_sha256"] == _sha256_file(within_root(PREPARED)), "PREPARATION_CHANGED")
            expected = {**prepared,"execution_authorized":True,"ceiling_usd":"5",
                "schema":"v16-fresh-repair-permission-v1","prepared_sha256":_sha256_file(within_root(PREPARED))}
            require(plan == expected, "PERMISSION_SETTINGS_CHANGED")
            if args.action == "run": result = run(plan,cases)
            else:
                result = analyze(plan,cases)
                with within_root(PREFIX+"_RESULTS.json").open("x") as stream:
                    stream.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__ == "__main__": main()
