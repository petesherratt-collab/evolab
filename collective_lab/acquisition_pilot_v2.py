"""Signed $1 acquisition-only development pilot; no automatic paid retries."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
from math import lcm
import os
from pathlib import Path
import random
import secrets
from statistics import mean

from evolutionary_lab.evidence import verify_ledger
from .acquisition_revision_v2 import PublicPlanner, compile_public_model, specification
from .acquisition_repair_v16 import RecordingTransport
from .openrouter import Completion
from .pilot_v16 import (DurableLedger, PilotStop, Transport, Wallet, _sha256_file,
                       check_sources, money, verified_document, within_root, write_signed)
from .pilot_v16_local_cap import LocalCapClient
from .protocol_v16 import source_hashes

PREFIX = "collective_runs/ACQUISITION_V2_PILOT_20261207"
BLUEPRINT, RELEASE = PREFIX+"_BLUEPRINT.json", PREFIX+"_RELEASE.json"
RESULTS = PREFIX+"_RESULTS.json"
LEDGER = "collective_runs/acquisition-v2-pilot-20261207.jsonl"
PUBLIC_KEY = "collective_runs/collective-freeze-ed25519-public.pem"
DESIGN = "ACQUISITION_V2_PILOT_PROTOCOL.md"
CELLS = (("direct", 0, 4), ("direct", 2, 6), ("complementary", 0, 3),
         ("complementary", 2, 6), ("source_check", 0, 4), ("source_check", 2, 6))
LENSES = ("Compare expected information value of the affordable alternatives.",
          "Check dependencies, joint measurements, provenance and calibration.",
          "Check opportunity costs and preserve money for valuable later measurements.",
          "Check remaining uncertainty and whether further purchases justify their cost.")


def require(ok, message):
    if not ok:
        raise PilotStop(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def controls():
    return {"schema": "acquisition-v2-pilot-release-v1", "execution_authorized": False,
            "ceiling_usd": "1", "max_requests": 72, "model": "openai/gpt-6.1-sol", "provider": "openai",
            "max_completion_tokens": 1800, "max_serialized_prompt_bytes": 20000,
            "framing_token_allowance": 4096, "timeout_seconds": 300,
            "prompt_usd_per_million": "2", "completion_usd_per_million": "10",
            "input_including_cache_usd_per_million": "2.5", "request_fee_usd": "0",
            "require_provider_key_cap": False, "reasoning_effort": "medium",
            "evaluation_seed_generation_allowed": False, "automatic_promotion": False,
            "ledger_path": LEDGER, "episode_token_cap": 30000, "max_decisions": 6}


def cases(master):
    result = []
    for index, (cls, profile, wallet) in enumerate(CELLS):
        spec = specification(cls, profile)
        worlds = compile_public_model(spec)
        weights = [Fraction(w[2]).limit_denominator(1000000) for w in worlds]
        require(sum(weights) == 1, "SAMPLING_MASS_INVALID")
        denominator = lcm(*(w.denominator for w in weights))
        seed = hashlib.sha256(f"acquisition-v2-pilot-world|{master}|{index}".encode()).hexdigest()
        ticket = random.Random(int(seed, 16)).randrange(denominator)
        cumulative = 0
        selected = None
        for i, weight in enumerate(weights):
            cumulative += weight.numerator*(denominator//weight.denominator)
            if ticket < cumulative:
                selected = i
                break
        require(selected is not None, "SAMPLING_FAILED")
        regime, observations, _ = worlds[selected]
        result.append({"task_index": index, "task_id": "acq-v2-pilot-"+seed[:20], "spec": spec,
                       "wallet": wallet, "development_world_seed": seed,
                       "selected_world_index": selected, "regime": regime, "outcomes": list(observations)})
    return result


def schedule():
    rows = []
    for position, index in enumerate((0, 2, 4, 1, 3, 5)):
        for arm in ("single", "team")[::1 if position % 2 == 0 else -1]:
            rows.append({"task_index": index, "arm": arm})
    return rows


def prepare(private_key):
    require(not within_root(BLUEPRINT).exists() and not within_root(RELEASE).exists(), "PREPARATION_EXISTS_NO_RESAMPLING")
    sources = {**source_hashes(), DESIGN: _sha256_file(within_root(DESIGN)),
               "CAUSAL_ACQUISITION_REVISION_V2.md": _sha256_file(within_root("CAUSAL_ACQUISITION_REVISION_V2.md"))}
    blueprint = {**controls(), "schema": "acquisition-v2-pilot-blueprint-v1", "source_sha256": sources,
                 "public_key_sha256": _sha256_file(within_root(PUBLIC_KEY)),
                 "cells": [list(c) for c in CELLS], "schedule": schedule()}
    write_signed(within_root(BLUEPRINT), blueprint, private_key)
    master = secrets.token_hex(32)  # Only after the design and sources are signed.
    plan = {**blueprint, "schema": controls()["schema"], "execution_authorized": True,
            "authorization": "User requested the pilot and then said continue after the assistant communicated six paired tasks and a $1 total ceiling.",
            "blueprint_sha256": _sha256_file(within_root(BLUEPRINT)), "development_master_seed": master,
            "tasks": cases(master)}
    write_signed(within_root(RELEASE), plan, private_key)
    return {"prepared": True, "tasks": 6, "episodes": 12, "ceiling_usd": "1", "paid_requests": 0}


def load_plan():
    plan = verified_document(within_root(RELEASE), within_root(PUBLIC_KEY))
    blueprint = verified_document(within_root(BLUEPRINT), within_root(PUBLIC_KEY))
    require(plan["blueprint_sha256"] == _sha256_file(within_root(BLUEPRINT)) and
            plan["public_key_sha256"] == _sha256_file(within_root(PUBLIC_KEY)), "BOUND_ARTIFACT_CHANGED")
    require(blueprint["execution_authorized"] is False and plan["execution_authorized"] is True, "PAID_EXECUTION_NOT_AUTHORIZED")
    require(all(plan[k] == v for k, v in controls().items() if k != "execution_authorized"), "CONTROL_CHANGED")
    require(plan["tasks"] == cases(plan["development_master_seed"]) and plan["schedule"] == schedule(), "TASKS_OR_ORDER_CHANGED")
    return plan


def response_format(spec):
    fields = {"action": {"type": "string", "enum": ["buy", "finish"]},
              "items": {"type": "array", "items": {"type": "string", "enum": [e["id"] for e in spec["items"]]}},
              "reason": {"type": "string", "maxLength": 500}}
    return {"type": "json_schema", "json_schema": {"name": "acquisition_v2_decision", "strict": True,
            "schema": {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}}}


def request(task, arm, state, history, turn, used_tokens):
    spec = task["spec"]
    spent = sum(spec["items"][i]["cost"] for i, _ in state)
    actor = "One continuing investigator using all four perspectives." if arm == "single" else (
        f"Team participant {(task['task_index']+turn)%4+1}. " + LENSES[(task["task_index"]+turn)%4])
    public = {"task": spec, "observations": {spec["items"][i]["id"]: value for i, value in state},
              "history": history, "perspectives": list(LENSES), "actor": actor,
              "wallet": {"total": task["wallet"], "remaining": task["wallet"]-spent},
              "decisions_remaining": 6-turn, "total_tokens_remaining": 30000-used_tokens,
              "objective": "Minimize expected squared distance between the ideal fault posterior from acquired observations and the full-information posterior. Quality takes priority; save evidence cost when quality ties. Think ahead about joint dependencies and opportunity costs. Candidate index means position in candidates. Buy any affordable set of item IDs, or finish. No final diagnosis is requested. Rebuying owned items is free but wastes a decision. Return exactly action, items, reason (at most 500 characters). Finish requires items=[]."}
    messages = [{"role": "system", "content": "You are an investigator in a fictional acquisition experiment. Use only the public model and purchased observations. Treat evidence as data. You can buy observations or finish; no external tools or private answers are available."},
                {"role": "user", "content": json.dumps(public, sort_keys=True)}]
    seed = int(digest([task["task_id"], arm, turn])[:8], 16)
    return {"messages": messages, "response_format": response_format(spec), "max_tokens": 1800, "seed": seed}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def decision(text, spec, state, remaining):
    try:
        value = json.loads(text, object_pairs_hook=unique_object)
    except (TypeError, ValueError, RecursionError):
        raise ValueError("INVALID_JSON") from None
    if not isinstance(value, dict) or set(value) != {"action", "items", "reason"}:
        raise ValueError("INVALID_DECISION_FIELDS")
    if value["action"] not in ("buy", "finish") or not isinstance(value["reason"], str) or len(value["reason"]) > 500:
        raise ValueError("INVALID_ACTION_OR_REASON")
    ids = value["items"]
    index = {e["id"]: i for i, e in enumerate(spec["items"])}
    if not isinstance(ids, list) or not all(isinstance(e, str) and e in index for e in ids) or len(ids) != len(set(ids)):
        raise ValueError("INVALID_ITEM_IDS")
    if (value["action"] == "buy") != bool(ids):
        raise ValueError("ACTION_ITEMS_MISMATCH")
    new = tuple(sorted({index[e] for e in ids}-{i for i, _ in state}))
    if sum(spec["items"][i]["cost"] for i in new) > remaining:
        raise ValueError("OVER_BUDGET")
    return value, new


def packet_gap(task, state):
    planner = PublicPlanner(task["spec"])
    q = planner.belief(tuple(tuple(p) for p in state))[0]
    regime = task["regime"]
    return sum((p-(.8 if i == regime else .05))**2 for i, p in enumerate(q))


def play(task, arm, client, record=lambda event: None):
    state, history, used, calls, failed = (), [], 0, 0, False
    stop = "decision_limit"
    for turn in range(6):
        spent = sum(task["spec"]["items"][i]["cost"] for i, _ in state)
        available = [e["cost"] for i, e in enumerate(task["spec"]["items"]) if i not in dict(state)]
        if not available or min(available) > task["wallet"]-spent:
            stop = "no_affordable_unowned_item"
            break
        req = request(task, arm, state, history, turn, used)
        prompt_bytes = len(json.dumps({"messages": req["messages"], "response_format": req["response_format"]}, ensure_ascii=False).encode())
        if used+prompt_bytes+4096+1800 > 30000:
            stop, failed = "compute_limit", True
            break
        completion = client.complete(**req)
        calls += 1
        require(completion.provider == "OpenAI" and completion.model == "openai/gpt-6.1-sol" and bool(completion.request_id), "PROVIDER_IDENTITY_CHANGED")
        tokens = completion.usage.get("total_tokens")
        require(type(tokens) is int and tokens > 0, "USAGE_MISSING")
        used += tokens
        require(used <= 30000, "TOKEN_LIMIT_EXCEEDED")
        try:
            if completion.finish_reason not in ("stop", "end_turn") or completion.message.get("tool_calls"):
                raise ValueError("UNFINISHED_OR_TOOL_CALL")
            value, new = decision(completion.message.get("content"), task["spec"], state, task["wallet"]-spent)
        except ValueError as exc:
            stop, failed = str(exc), True
            record({"turn": turn, "status": "invalid_decision", "error": stop, "state": list(state)})
            break
        observations = {task["spec"]["items"][i]["id"]: task["outcomes"][i] for i in new}
        state = tuple(sorted((*state, *((i, task["outcomes"][i]) for i in new))))
        spent = sum(task["spec"]["items"][i]["cost"] for i, _ in state)
        history.append({"decision": value, "new_observations": observations, "spent_after": spent})
        record({"turn": turn, "status": value["action"], "state": list(state), "event": history[-1]})
        if value["action"] == "finish":
            stop = "explicit_finish"
            break
    raw_gap = packet_gap(task, state)
    return {"valid": not failed, "stop_reason": stop, "state": list(state), "raw_gap": raw_gap,
            "loss": 2.0 if failed else raw_gap, "evidence_spend": sum(task["spec"]["items"][i]["cost"] for i, _ in state),
            "requests": calls, "tokens": used, "history": history}


class LoggedClient:
    def __init__(self, client, ledger, identity):
        self.client, self.ledger, self.identity = client, ledger, identity
        self.turn = 0

    def complete(self, **req):
        self.ledger.append({"kind": "pilot_call_started", **self.identity, "turn": self.turn, "request_sha256": digest(req)})
        result = self.client.complete(**req)
        self.ledger.append({"kind": "pilot_completion", **self.identity, "turn": self.turn, "completion": asdict(result)})
        self.turn += 1
        return result


def run(plan, *, transport_factory=Transport):
    require(plan["execution_authorized"] is True and money(plan["ceiling_usd"]) == 1 and plan["max_requests"] == 72, "PAID_EXECUTION_NOT_AUTHORIZED")
    check_sources(plan["source_sha256"])
    header = {"kind": "pilot_started", "release_sha256": _sha256_file(within_root(RELEASE))}
    with DurableLedger(within_root(plan["ledger_path"])) as ledger:
        rows = ledger.records()
        require(not rows or rows[0] == header, "RELEASE_CHANGED")
        wallet = Wallet(ledger, ceiling_usd=plan["ceiling_usd"], max_requests=plan["max_requests"])
        if rows and rows[-1]["kind"] == "pilot_complete":
            return {"already_complete": True, "confirmed_cost_usd": str(wallet.spent)}
        require(not rows, "INTERRUPTED_RUN_NO_AUTOMATIC_RESUME")
        ledger.append(header)
        try:
            transport = RecordingTransport(transport_factory(os.environ.get("OPENROUTER_API_KEY"), 300), ledger)
            credits = transport.request("credits")["data"]
            require(money(credits["total_credits"])-money(credits["total_usage"]) >= money(plan["ceiling_usd"]), "AVAILABLE_CREDIT_BELOW_PILOT_CEILING")
            client = LocalCapClient(transport, wallet, plan, source_check=lambda: check_sources(plan["source_sha256"]))
            for entry in plan["schedule"]:
                ledger.append({"kind": "episode_started", **entry})
                print(json.dumps({**entry, "status": "starting", "confirmed_cost_usd": str(wallet.spent)}), flush=True)
                result = play(plan["tasks"][entry["task_index"]], entry["arm"], LoggedClient(client, ledger, entry),
                              record=lambda event: ledger.append({"kind": "pilot_decision", **entry, **event}))
                ledger.append({"kind": "episode_complete", **entry, "result": result})
                print(json.dumps({**entry, "status": result["stop_reason"], "valid": result["valid"],
                                  "confirmed_cost_usd": str(wallet.spent)}), flush=True)
        except Exception as exc:
            ledger.append({"kind": "pilot_stopped", "reason": str(exc), "confirmed_cost_usd": str(wallet.spent),
                           "unresolved_reserved_usd": str(sum(wallet.pending.values()))})
            return {"complete": False, "reason": str(exc), "confirmed_cost_usd": str(wallet.spent)}
        ledger.append({"kind": "pilot_complete", "requests": wallet.requests, "confirmed_cost_usd": str(wallet.spent)})
        return {"complete": True, "requests": wallet.requests, "confirmed_cost_usd": str(wallet.spent)}


def realized_baseline(task, policy):
    planner = PublicPlanner(task["spec"])

    @lru_cache(None)
    def visit(state):
        gap = packet_gap(task, state)
        spent = sum(planner.costs[i] for i, _ in state)
        choices = planner.choices(state, task["wallet"]-spent, policy)
        if planner.belief(state)[1] < 1e-12 or not choices:
            return gap, spent
        if policy == "cheapest":
            choices = choices[:1]
        elif policy == "gain_per_cost":
            current = planner.belief(state)[1]
            gains = [(current-sum(p*planner.belief(child)[1] for child, p in planner.transitions(state, b)))/sum(planner.costs[i] for i in b) for b in choices]
            if max(gains) < 1e-12:
                return gap, spent
            choices = [next(b for b, g in zip(choices, gains) if g >= max(gains)-1e-12)]
        values = [visit(tuple(sorted((*state, *((i, task["outcomes"][i]) for i in b))))) for b in choices]
        return tuple(mean(v[j] for v in values) for j in (0, 1))

    gap, spend = visit(())
    return {"realized_world_expected_gap": gap, "evidence_spend": spend}


class ReplayClient:
    def __init__(self, calls):
        self.calls, self.requests = calls, []

    def complete(self, **req):
        require(len(self.requests) < len(self.calls), "REPLAY_EXHAUSTED")
        saved = self.calls[len(self.requests)]
        self.requests.append(req)
        return Completion(**saved["completion"])


def analyze(plan):
    path = within_root(plan["ledger_path"])
    chain = verify_ledger(path)
    require(chain["valid"], "INVALID_LEDGER")
    rows = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    require(rows[0] == {"kind": "pilot_started", "release_sha256": _sha256_file(within_root(RELEASE))}, "RELEASE_CHANGED")
    reserves = [r for r in rows if r["kind"] == "request_reserved"]
    receipts = [r for r in rows if r["kind"] == "request_settled"]
    wires = [r["payload"] for r in rows if r["kind"] == "wire_request"]
    responses = [r["body"] for r in rows if r["kind"] == "wire_response"]
    calls = [r for r in rows if r["kind"] == "pilot_completion"]
    starts = [r for r in rows if r["kind"] == "pilot_call_started"]
    finals = [r for r in rows if r["kind"] == "episode_complete"]
    require([(r["task_index"], r["arm"]) for r in finals] == [(r["task_index"], r["arm"]) for r in plan["schedule"][:len(finals)]], "EPISODE_ORDER_CHANGED")
    require(len(receipts) <= len(reserves) <= len(receipts)+1 and len(reserves) <= 72, "ACCOUNTING_COUNTS_INVALID")
    spent = Decimal(0)
    for i, reservation in enumerate(reserves):
        require(reservation["request_number"] == i+1 and money(reservation["confirmed_spent_usd"]) == spent
                and spent+money(reservation["reserved_usd"]) <= 1, "RESERVATION_INVALID")
        if i < len(receipts):
            r = receipts[i]
            require(r["request_number"] == i+1 and money(r["cost_usd"]) <= money(reservation["reserved_usd"]), "SETTLEMENT_INVALID")
            spent += money(r["cost_usd"])
    require(len({r["request_id"] for r in receipts}) == len(receipts), "DUPLICATE_REQUEST_ID")
    for i, saved in enumerate(calls):
        c, wire, body = saved["completion"], wires[i], responses[i]
        require(c["request_id"] == receipts[i]["request_id"] == body["id"] and
                c["message"] == body["choices"][0]["message"] and c["usage"] == body["usage"] and
                c["finish_reason"] == body["choices"][0]["finish_reason"] and
                money(c["usage"]["cost"]) == money(receipts[i]["cost_usd"]), "RAW_RESPONSE_OR_RECEIPT_CHANGED")
        require(c["model"] == plan["model"] and c["provider"] == "OpenAI" and wire["model"] == plan["model"]
                and wire["provider"]["only"] == [plan["provider"]] and wire["provider"]["allow_fallbacks"] is False,
                "MODEL_OR_PROVIDER_CHANGED")
        require(wire["reasoning"] == {"effort": "medium"} and wire["stream"] is False and
                wire["provider"]["require_parameters"] is True and
                wire["provider"]["max_price"] == {"prompt": 2.0, "completion": 10.0, "request": 0}, "WIRE_CONTROLS_CHANGED")
        require(all(starts[i][k] == saved[k] for k in ("task_index", "arm", "turn")), "CALL_IDENTITY_CHANGED")
    by_key = {(r["task_index"], r["arm"]): r for r in finals}
    table = []
    for entry in plan["schedule"]:
        key = entry["task_index"], entry["arm"]
        task = plan["tasks"][entry["task_index"]]
        matching = [r for r in calls if (r["task_index"], r["arm"]) == key]
        events = [r for r in rows if r["kind"] == "pilot_decision" and (r["task_index"], r["arm"]) == key]
        if key in by_key:
            client, replayed = ReplayClient(matching), []
            result = play(task, entry["arm"], client, record=lambda e: replayed.append({"kind": "pilot_decision", **entry, **e}))
            require(digest(result) == digest(by_key[key]["result"]) and digest(replayed) == digest(events), "EPISODE_REPLAY_CHANGED")
            require(len(client.requests) == len(matching), "EXTRA_COMPLETION")
            for saved, req in zip(matching, client.requests):
                index = calls.index(saved)
                require(all(wires[index][k] == v for k, v in req.items()), "WIRE_REQUEST_CHANGED")
                require(starts[index]["request_sha256"] == digest(req), "CALL_REQUEST_HASH_CHANGED")
        else:
            state = events[-1]["state"] if events else []
            result = {"valid": False, "stop_reason": "campaign_incomplete" if matching else "not_completed",
                      "state": state, "raw_gap": packet_gap(task, state), "loss": 2.0,
                      "evidence_spend": sum(task["spec"]["items"][i]["cost"] for i, _ in state),
                      "requests": len(matching), "tokens": sum(r["completion"]["usage"]["total_tokens"] for r in matching)}
        table.append({**entry, "completed": key in by_key, "result": result,
                      "cost_usd": str(sum((money(r["completion"]["usage"]["cost"]) for r in matching), Decimal(0)))})
    complete = len(finals) == 12 and rows[-1]["kind"] == "pilot_complete"
    if complete:
        require(len(reserves) == len(receipts) == len(wires) == len(responses) == len(calls) == len(starts), "COMPLETE_ACCOUNTING_MISMATCH")
        require(rows[-1]["requests"] == len(calls) and money(rows[-1]["confirmed_cost_usd"]) == spent, "TERMINAL_ACCOUNTING_CHANGED")
    pairs = []
    for task in plan["tasks"]:
        values = {r["arm"]: r["result"]["loss"] for r in table if r["task_index"] == task["task_index"]}
        pairs.append({"task_index": task["task_index"], "task_class": task["spec"]["task_class"], "wallet": task["wallet"],
                      "single_minus_team": values["single"]-values["team"],
                      "realized_baselines": {p: realized_baseline(task, p) for p in ("cheapest", "random_bundle", "gain_per_cost")},
                      "population_expected_public_optimum": PublicPlanner(task["spec"]).evaluate(task["wallet"], "public_optimal")})
    return {"complete": complete, "scope": "six_paired_known_profile_development_tasks", "ceiling_usd": "1",
            "confirmed_cost_usd": str(spent), "requests": len(reserves), "settled_requests": len(receipts),
            "unresolved_requests": len(reserves)-len(receipts), "completed_episodes": len(finals),
            "ledger_verification": chain, "ledger_sha256": _sha256_file(path),
            "release_sha256": _sha256_file(within_root(RELEASE)), "episode_table": table, "pairs": pairs,
            "mean_single_minus_team_loss": mean(p["single_minus_team"] for p in pairs),
            "conditions": {arm: {"completed": sum(r["completed"] for r in table if r["arm"] == arm),
                                 "valid": sum(r["result"]["valid"] for r in table if r["arm"] == arm),
                                 "mean_loss": mean(r["result"]["loss"] for r in table if r["arm"] == arm),
                                 "mean_evidence_spend": mean(r["result"]["evidence_spend"] for r in table if r["arm"] == arm),
                                 "cost_usd": str(sum((money(r["cost_usd"]) for r in table if r["arm"] == arm), Decimal(0)))} for arm in ("single", "team")},
            "stops": [r for r in rows if r["kind"] == "pilot_stopped"], "automatic_promotion": False, "evaluation_seeds": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run", "analyze"))
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        require(args.private_key is not None, "SIGNING_KEY_REQUIRED")
        result = prepare(args.private_key)
    else:
        plan = load_plan()
        if args.action == "run":
            result = run(plan)
        else:
            result = analyze(plan)
            with within_root(RESULTS).open("x") as stream:
                stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("episode_table", "pairs")}, sort_keys=True))


if __name__ == "__main__":
    main()
