"""User-authorized operational amendment: local campaign cap, optional key cap."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .pilot_v16 import (
    ROOT, BoundedClient, DurableLedger, PilotStop, Transport, Wallet,
    _sha256_file, check_sources, generate_causal_case_v16, money,
    validate_prepared, verified_document, within_root, write_signed,
)
from .protocol_v16 import ComputePlanV16
from .runner_v16 import HarnessV16

SCHEMA = "causal-v16-local-cap-permission-v1"
SOURCES = ("collective_lab/pilot_v16_local_cap.py", "tests/test_pilot_v16_local_cap.py",
           "CAUSAL_1_6_LOCAL_CAP_AMENDMENT.md")


def amend_permission(prior, public_key, private_key, output):
    plan = verified_document(prior, public_key)
    if (plan.get("schema") != "causal-v16-pilot-permission-v1" or
            plan.get("execution_authorized") is not True or money(plan["ceiling_usd"]) != 5):
        raise PilotStop("APPROVED_FIVE_DOLLAR_PILOT_REQUIRED")
    old_ledger = within_root(plan["ledger_path"])
    if old_ledger.exists() and old_ledger.stat().st_size:
        raise PilotStop("EXISTING_CAMPAIGN_REQUIRES_COST_RECONCILIATION")
    amended = {**plan, "schema": SCHEMA, "require_provider_key_cap": False,
               "amends_permission_sha256": _sha256_file(Path(prior)),
               "amendment_date": "2026-12-02",
               "authorization": "User explicitly requested continuing with the uncapped key; existing $5 campaign ceiling retained.",
               "ledger_path": "collective_runs/development-v16-pilot-20261202.jsonl",
               "source_sha256": {**plan["source_sha256"], **{name: _sha256_file(ROOT/name) for name in SOURCES}}}
    write_signed(output, amended, private_key)
    return amended


class LocalCapClient(BoundedClient):
    # All reservation, settlement, source, price-ceiling, request-size and
    # completion handling remain the frozen BoundedClient.complete method.
    def preflight_provider(self, input_bound):
        key = self.transport.request("key")["data"]
        value = key.get("limit_remaining")
        remaining = self.wallet.ceiling-self.wallet.spent if value is None else money(value)
        if remaining <= 0:
            raise PilotStop("PROVIDER_KEY_BUDGET_INSUFFICIENT")
        data = self.transport.request(f"models/{self.model}/endpoints")["data"]
        self.ignored_endpoints = [e["tag"] for e in data["endpoints"]
                                  if e.get("tag", "").startswith(self.plan["provider"]+"/")]
        endpoints = [e for e in data["endpoints"] if e.get("tag") == self.plan["provider"]]
        if len(endpoints) != 1:
            raise PilotStop("PINNED_PROVIDER_ENDPOINT_UNAVAILABLE")
        prices = endpoints[0]["pricing"]
        applicable = [prices, *(p for p in prices.get("overrides", [])
                                 if p.get("min_prompt_tokens", 0) <= input_bound)]
        for price in applicable:
            for field, ceiling in (("prompt", "prompt_usd_per_million"),
                                   ("completion", "completion_usd_per_million"),
                                   ("input_cache_write", "input_including_cache_usd_per_million"),
                                   ("input_cache_read", "input_including_cache_usd_per_million"),
                                   ("internal_reasoning", "completion_usd_per_million")):
                if money(price.get(field, prices.get(field, 0)))*1000000 > money(self.plan[ceiling]):
                    raise PilotStop("PROVIDER_PRICE_INCREASE")
            if money(price.get("request", 0)) != 0:
                raise PilotStop("PROVIDER_REQUEST_FEE_NOT_ALLOWED")
        return remaining


def launch(permission, public_key, *, transport_factory=Transport):
    plan = verified_document(permission, public_key)
    if (plan.get("schema") != SCHEMA or plan.get("execution_authorized") is not True or
            plan.get("require_provider_key_cap") is not False or money(plan["ceiling_usd"]) != 5 or
            plan.get("evaluation_seed_generation_allowed") is not False):
        raise PilotStop("SIGNED_LOCAL_CAP_PERMISSION_REQUIRED")
    if _sha256_file(Path(public_key)) != plan["public_key_sha256"]:
        raise PilotStop("SIGNING_KEY_CHANGED")
    manifest = within_root(plan["prepared_manifest"])
    if (_sha256_file(manifest) != plan["prepared_manifest_sha256"] or
            _sha256_file(within_root(plan["audit_path"])) != plan["audit_sha256"]):
        raise PilotStop("PREPARED_INPUT_CHANGED")
    prepared = verified_document(manifest, public_key)
    validate_prepared(prepared)
    if prepared["model"] != plan["model"] or prepared["compute_plan"] != ComputePlanV16().mapping():
        raise PilotStop("EXPERIMENT_CONFIGURATION_CHANGED")
    cases = []
    for spec in prepared["tasks"]:
        case = generate_causal_case_v16(spec["layout_seed"], spec["task_class"], spec["difficulty"], world_seed=spec["world_seed"])
        if (case.causal_task.fingerprint() != spec["task_fingerprint"] or
                list(case.packet_ids) != spec["packet_ids"] or case.acquisition_budget != spec["acquisition_budget"]):
            raise PilotStop("TASK_FINGERPRINT_CHANGED")
        cases.append((spec, case))
    digest = _sha256_file(Path(permission))
    with DurableLedger(within_root(plan["ledger_path"])) as ledger:
        records = ledger.records()
        if records and records[0] != {"kind": "pilot_started", "permission_sha256": digest}:
            raise PilotStop("CAMPAIGN_PERMISSION_CHANGED")
        if not records:
            ledger.append({"kind": "pilot_started", "permission_sha256": digest})
        wallet = Wallet(ledger, ceiling_usd=plan["ceiling_usd"], max_requests=plan["max_requests"])
        started = {(r["task_id"], r["condition"]) for r in records if r["kind"] == "causal_v16_condition_started"}
        completed = {(r["task_id"], r["condition"]) for r in records if r["kind"] == "causal_v16_condition_complete"}
        if started != completed or any(r["kind"] == "pilot_stopped" for r in records):
            raise PilotStop("INTERRUPTED_CAMPAIGN_REQUIRES_REVIEW_NO_RETRY")
        if any(r["kind"] == "pilot_complete" for r in records):
            return {"complete": True, "confirmed_cost_usd": str(wallet.spent), "already_complete": True}
        client = LocalCapClient(transport_factory(os.environ.get("OPENROUTER_API_KEY"), plan["timeout_seconds"]),
                                wallet, plan, source_check=lambda: check_sources(plan["source_sha256"]))
        harness = HarnessV16(client, ledger)
        try:
            for spec, case in cases:
                for condition in spec["reasoning_order"] + spec["acquisition_order"]:
                    if (case.task.task_id, condition) in completed:
                        continue
                    result = harness.run_condition(case, condition)
                    print(json.dumps({"task_index": spec["task_index"], "condition": condition,
                                      "eligible": result["eligible"], "confirmed_cost_usd": str(wallet.spent)}), flush=True)
                    if not result["eligible"]:
                        raise PilotStop("INELIGIBLE_CONDITION_REQUIRES_REVIEW")
        except Exception as exc:
            ledger.append({"kind": "pilot_stopped", "reason": str(exc),
                            "confirmed_cost_usd": str(wallet.spent),
                            "unresolved_reserved_usd": str(sum(wallet.pending.values()))})
            raise
        ledger.append({"kind": "pilot_complete", "confirmed_cost_usd": str(wallet.spent), "requests": wallet.requests})
        return {"complete": True, "confirmed_cost_usd": str(wallet.spent), "requests": wallet.requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--permission", type=Path, required=True)
    parser.add_argument("--public-key", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(launch(args.permission, args.public_key)))


if __name__ == "__main__":
    main()
