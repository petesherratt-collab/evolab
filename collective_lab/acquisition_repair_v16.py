"""Signed, dollar-bounded final-stage calibration/history comparison."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from decimal import Decimal
import json
import os
from pathlib import Path
import random
from statistics import mean
from types import SimpleNamespace

from evolutionary_lab.evidence import verify_ledger
from .acquisition_trace_audit_v16 import STEM, digest, final_variant
from .core import parse_report
from .exploratory_v16 import PUBLIC_KEY, RELEASE as ORIGINAL_RELEASE
from .pilot_v16 import (DurableLedger, PilotStop, Transport, Wallet, _sha256_file,
                       check_sources, money, verified_document, within_root, write_signed)
from .pilot_v16_local_cap import LocalCapClient
from .protocol_v16 import source_hashes
from .runner import _json_from_text

PREFIX = "collective_runs/CAUSAL_V16_ACQUISITION_REPAIR_20261204"
RELEASE = PREFIX+"_RELEASE.json"
RESULTS = PREFIX+"_RESULTS.json"
LEDGER = "collective_runs/acquisition-repair-v16-20261204.jsonl"
FIXTURES = "collective_runs/"+STEM+"_FIXTURES.json"
DESIGN = "CAUSAL_1_6_ACQUISITION_REPAIR_COMPARISON.md"
VARIANTS = {"A": (True, False), "B": (False, False), "C": (True, True), "D": (False, True)}


def require(value, reason):
    if not value:
        raise PilotStop(reason)


def schedule(fixtures):
    tasks = sorted({f["task_index"] for f in fixtures})
    require(len(tasks) == 12 and len(fixtures) == 24, "FIXTURE_COUNT_CHANGED")
    rng = random.Random(2026120401)
    rng.shuffle(tasks)
    by_key = {(f["task_index"], f["condition"]): f for f in fixtures}
    rows = []
    for position, task in enumerate(tasks):
        variants = list(VARIANTS)
        offset = position % 4
        variants = variants[offset:]+variants[:offset]
        conditions = ["acquisition_single", "acquisition_collective"][::1 if position % 2 == 0 else -1]
        for variant in variants:
            for condition in conditions:
                fixture = by_key[task, condition]
                history, calibration = VARIANTS[variant]
                request = final_variant(fixture["public_request"], history_present=history,
                                        explicit_calibration=calibration)
                require(request["max_tokens"] == 1800, "COMPLETION_CEILING_CHANGED")
                rows.append({"index": len(rows), "task_index": task, "task_id": fixture["task_id"],
                             "condition": condition, "variant": variant,
                             "request": request, "request_sha256": digest(request)})
    return rows


def prepare(private_key):
    prior = verified_document(within_root(ORIGINAL_RELEASE), within_root(PUBLIC_KEY))
    fixture = json.loads(within_root(FIXTURES).read_text())
    require(fixture["release_sha256"] == _sha256_file(within_root(ORIGINAL_RELEASE)), "FIXTURE_RELEASE_CHANGED")
    require(fixture["ledger_sha256"] == _sha256_file(within_root(prior["ledger_path"])), "ORIGINAL_LEDGER_CHANGED")
    require(fixture["audit_source_sha256"] == _sha256_file(within_root("collective_lab/acquisition_trace_audit_v16.py")), "AUDIT_SOURCE_CHANGED")
    controls = {name: prior[name] for name in (
        "model", "provider", "max_completion_tokens", "max_serialized_prompt_bytes", "framing_token_allowance",
        "timeout_seconds", "prompt_usd_per_million", "completion_usd_per_million",
        "input_including_cache_usd_per_million", "request_fee_usd")}
    plan = {**controls, "schema": "v16-acquisition-repair-release-v1", "execution_authorized": True,
        "authorization": "User said Go ahead after the prepared 96-call comparison and proposed $2 ceiling.",
        "ceiling_usd": "2", "max_requests": 96, "require_provider_key_cap": False,
        "evaluation_seed_generation_allowed": False, "automatic_promotion": False,
        "reasoning_effort": "medium", "scheduler_seed": 2026120401,
        "schedule": schedule(fixture["fixtures"]), "fixture_path": FIXTURES,
        "fixture_sha256": _sha256_file(within_root(FIXTURES)),
        "design_path": DESIGN, "design_sha256": _sha256_file(within_root(DESIGN)),
        "public_key_sha256": _sha256_file(within_root(PUBLIC_KEY)), "ledger_path": LEDGER,
        "source_sha256": {**source_hashes(), DESIGN: _sha256_file(within_root(DESIGN))}}
    write_signed(within_root(RELEASE), plan, private_key)
    return {"prepared": True, "requests": 96, "ceiling_usd": "2"}


def load_plan():
    plan = verified_document(within_root(RELEASE), within_root(PUBLIC_KEY))
    require(plan["schema"] == "v16-acquisition-repair-release-v1" and plan["execution_authorized"] is True
            and money(plan["ceiling_usd"]) == 2 and plan["max_requests"] == 96
            and plan["evaluation_seed_generation_allowed"] is False
            and plan["automatic_promotion"] is False, "INVALID_REPAIR_RELEASE")
    require(plan["public_key_sha256"] == _sha256_file(within_root(PUBLIC_KEY)), "SIGNING_KEY_CHANGED")
    require(plan["fixture_sha256"] == _sha256_file(within_root(plan["fixture_path"]))
            and plan["design_sha256"] == _sha256_file(within_root(plan["design_path"])), "BOUND_INPUT_CHANGED")
    fixtures = json.loads(within_root(plan["fixture_path"]).read_text())["fixtures"]
    require(plan["schedule"] == schedule(fixtures), "SCHEDULE_OR_REQUEST_CHANGED")
    return plan, fixtures


class RecordingTransport:
    def __init__(self, transport, ledger):
        self.transport, self.ledger = transport, ledger

    def request(self, path, payload=None):
        if payload is not None:
            self.ledger.append({"kind": "wire_request", "path": path, "payload": payload})
        body = self.transport.request(path, payload)
        if payload is not None:
            self.ledger.append({"kind": "wire_response", "body": body})
        elif path.endswith("endpoints"):
            self.ledger.append({"kind": "provider_price_check", "path": path, "data": body["data"]})
        # Account/key metadata is deliberately not written to the study ledger.
        return body


def score_completion(completion, fixture):
    public = json.loads(fixture["public_request"]["messages"][1]["content"])
    report, error = None, None
    try:
        if completion.finish_reason not in {"stop", "end_turn"} or completion.message.get("tool_calls"):
            raise ValueError("UNFINISHED_OR_TOOL_CALL")
        report = parse_report(_json_from_text(completion.message.get("content") or ""),
                              SimpleNamespace(candidates=public["task"]["candidates"]))
        if not set(report.cited_evidence) <= set(public["evidence_packet"]):
            raise ValueError("UNSUPPORTED_CITATION")
    except ValueError as exc:
        report, error = None, str(exc)
    q = fixture["audit_only_labels"]["expected_posterior"]
    loss = 2.0 if report is None else sum((report.probabilities[c]-q[c])**2 for c in q)
    return {"valid": report is not None, "error": error, "loss": loss,
            "oracle_match": report is not None and loss <= 1e-12,
            "report": report.mapping() if report else None}


def run(plan, fixtures, *, transport_factory=Transport):
    by_key = {(f["task_index"], f["condition"]): f for f in fixtures}
    header = {"kind": "repair_started", "release_sha256": _sha256_file(within_root(RELEASE))}
    with DurableLedger(within_root(plan["ledger_path"])) as ledger:
        rows = ledger.records()
        require(not rows or rows[0] == header, "RELEASE_CHANGED")
        wallet = Wallet(ledger, ceiling_usd=plan["ceiling_usd"], max_requests=plan["max_requests"])
        if rows and rows[-1]["kind"] == "repair_complete":
            return {"already_complete": True, "confirmed_cost_usd": str(wallet.spent)}
        require(not rows, "INTERRUPTED_RUN_NO_AUTOMATIC_RESUME")
        ledger.append(header)
        transport = RecordingTransport(transport_factory(os.environ.get("OPENROUTER_API_KEY"), plan["timeout_seconds"]), ledger)
        client = LocalCapClient(transport, wallet, plan, source_check=lambda: check_sources(plan["source_sha256"]))
        try:
            for entry in plan["schedule"]:
                identity = {k: entry[k] for k in ("index", "task_index", "task_id", "condition", "variant")}
                ledger.append({"kind": "repair_call_started", **identity, "request_sha256": entry["request_sha256"]})
                completion = client.complete(**entry["request"])
                require(completion.provider == "OpenAI", "PROVIDER_IDENTITY_CHANGED")
                require(bool(completion.request_id), "REQUEST_ID_MISSING")
                fixture = by_key[entry["task_index"], entry["condition"]]
                result = score_completion(completion, fixture)
                ledger.append({"kind": "repair_call_complete", **identity,
                               "completion": asdict(completion), "result": result})
                print(json.dumps({**identity, "completed": entry["index"]+1,
                                  "confirmed_cost_usd": str(wallet.spent)}), flush=True)
        except Exception as exc:
            ledger.append({"kind": "repair_stopped", "reason": str(exc),
                           "confirmed_cost_usd": str(wallet.spent),
                           "unresolved_reserved_usd": str(sum(wallet.pending.values()))})
            raise
        ledger.append({"kind": "repair_complete", "requests": wallet.requests, "confirmed_cost_usd": str(wallet.spent)})
        return {"complete": True, "requests": wallet.requests, "confirmed_cost_usd": str(wallet.spent)}


def analyze(plan, fixtures):
    from .openrouter import Completion
    path = within_root(plan["ledger_path"])
    chain = verify_ledger(path)
    rows = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    require(rows[0] == {"kind": "repair_started", "release_sha256": _sha256_file(within_root(RELEASE))}, "RELEASE_CHANGED")
    by_key = {(f["task_index"], f["condition"]): f for f in fixtures}
    finals = [r for r in rows if r["kind"] == "repair_call_complete"]
    reserves = [r for r in rows if r["kind"] == "request_reserved"]
    receipts = [r for r in rows if r["kind"] == "request_settled"]
    require(len(receipts) <= len(reserves) <= len(receipts)+1, "INVALID_ACCOUNTING")
    spent = Decimal(0)
    for i, reservation in enumerate(reserves):
        require(reservation["request_number"] == i+1 and money(reservation["confirmed_spent_usd"]) == spent
                and spent+money(reservation["reserved_usd"]) <= money(plan["ceiling_usd"]), "INVALID_RESERVATION")
        if i < len(receipts):
            receipt = receipts[i]
            require(receipt["request_number"] == i+1 and money(receipt["cost_usd"]) <= money(reservation["reserved_usd"]), "INVALID_SETTLEMENT")
            spent += money(receipt["cost_usd"])
    wires = [r["payload"] for r in rows if r["kind"] == "wire_request"]
    responses = [r["body"] for r in rows if r["kind"] == "wire_response"]
    for i, final in enumerate(finals):
        entry = plan["schedule"][i]
        require(all(final[k] == entry[k] for k in ("index", "task_index", "task_id", "condition", "variant")), "ORDER_CHANGED")
        require(all(wires[i][k] == entry["request"][k] for k in ("messages", "max_tokens", "response_format", "seed"))
                and wires[i]["model"] == plan["model"] and wires[i]["provider"]["only"] == [plan["provider"]]
                and wires[i]["provider"]["allow_fallbacks"] is False, "WIRE_REQUEST_CHANGED")
        c = final["completion"]
        require(c["model"] == plan["model"] and c["provider"] == "OpenAI"
                and c["request_id"] == receipts[i]["request_id"] == responses[i]["id"]
                and c["usage"] == responses[i]["usage"] and c["message"] == responses[i]["choices"][0]["message"]
                and money(c["usage"]["cost"]) == money(receipts[i]["cost_usd"]), "RESPONSE_RECEIPT_CHANGED")
        require(score_completion(Completion(**c), by_key[final["task_index"], final["condition"]]) == final["result"], "SCORE_CHANGED")
    complete = len(finals) == len(receipts) == len(reserves) == len(wires) == len(responses) == 96 and rows[-1]["kind"] == "repair_complete"
    if complete:
        require(money(rows[-1]["confirmed_cost_usd"]) == spent and rows[-1]["requests"] == 96, "TERMINAL_ACCOUNTING_CHANGED")
    table = []
    for fixture in fixtures:
        matching = [r for r in finals if (r["task_index"], r["condition"]) == (fixture["task_index"], fixture["condition"])]
        table.append({"task_index": fixture["task_index"], "condition": fixture["condition"],
            "historical_error": fixture["audit_only_labels"]["original_error"],
            "variants": {r["variant"]: r["result"] for r in matching}})
    summaries = {}
    for variant in VARIANTS:
        group = [r for r in finals if r["variant"] == variant]
        summaries[variant] = {"completed": len(group), "mean_loss": mean(r["result"]["loss"] for r in group) if group else None,
            "oracle_matches": sum(r["result"]["oracle_match"] for r in group),
            "invalid": sum(not r["result"]["valid"] for r in group),
            "cost_usd": str(sum((money(r["completion"]["usage"]["cost"]) for r in group), Decimal(0))),
            "tokens": sum(r["completion"]["usage"]["total_tokens"] for r in group)}
    contrasts, recommendations = [], {}
    if complete:
        for task in sorted({f["task_index"] for f in fixtures}):
            means = {v: mean(r["variants"][v]["loss"] for r in table if r["task_index"] == task) for v in VARIANTS}
            a,b,c,d = (means[v] for v in VARIANTS)
            contrasts.append({"task_index": task, "variant_means": means, "calibration": ((a-c)+(b-d))/2,
                              "remove_history": ((a-b)+(c-d))/2, "interaction": (a-c)-(b-d)})
        for v in ("B", "C", "D"):
            broken = [r for r in table if not r["historical_error"] and r["variants"]["A"]["oracle_match"] and not r["variants"][v]["oracle_match"]]
            new_invalid = [r for r in table if r["variants"]["A"]["valid"] and not r["variants"][v]["valid"]]
            recommendations[v] = {"mean_loss_improved": summaries[v]["mean_loss"] < summaries["A"]["mean_loss"],
                "broken_controls": [{"task_index": r["task_index"], "condition": r["condition"]} for r in broken],
                "new_invalid": len(new_invalid),
                "development_rule_passed": summaries[v]["mean_loss"] < summaries["A"]["mean_loss"] and not broken and not new_invalid}
    return {"complete": complete, "scope": "known_case_development_diagnosis", "confirmed_cost_usd": str(spent),
        "unresolved_requests": len(reserves)-len(receipts), "completed_calls": len(finals), "ceiling_usd": plan["ceiling_usd"],
        "ledger_verification": chain, "ledger_sha256": _sha256_file(path), "release_sha256": _sha256_file(within_root(RELEASE)),
        "episode_table": table, "variants": summaries, "task_contrasts": contrasts,
        "mean_contrasts": {k: mean(r[k] for r in contrasts) for k in ("calibration", "remove_history", "interaction")} if complete else None,
        "development_recommendations": recommendations, "automatic_promotion": False, "evaluation_seeds": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run", "analyze"))
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        require(args.private_key is not None, "PRIVATE_KEY_REQUIRED")
        result = prepare(args.private_key)
    else:
        plan, fixtures = load_plan()
        if args.action == "run":
            result = run(plan, fixtures)
        else:
            result = analyze(plan, fixtures)
            with within_root(RESULTS).open("x") as stream:
                stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("episode_table", "task_contrasts")}, sort_keys=True))


if __name__ == "__main__":
    main()
