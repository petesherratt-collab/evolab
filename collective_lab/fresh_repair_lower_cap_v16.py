"""Lower-cap operational amendment; original fresh-task protocol stays frozen."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path

from . import fresh_repair_v16 as fresh
from .fresh_repair_v16 import AcquisitionOnly, CheckedClient, require
from .acquisition_repair_v16 import RecordingTransport, score_completion
from .acquisition_trace_audit_v16 import digest, final_variant
from .oracle import ExactOracle
from .pilot_v16 import (DurableLedger, Transport, Wallet, _sha256_file, check_sources,
                       money, verified_document, within_root, write_signed)

PERMISSION = fresh.PERMISSION
PROPOSAL = fresh.PREFIX+"_FOUR_DOLLAR_PROPOSAL.json"
NOTE = "CAUSAL_1_6_FRESH_REPAIR_FOUR_DOLLAR_CAP.md"
EXTRA = ("collective_lab/fresh_repair_lower_cap_v16.py", "tests/test_fresh_repair_lower_cap_v16.py", NOTE)


def prepare(private_key):
    base = verified_document(within_root(fresh.PREPARED), within_root(fresh.PUBLIC_KEY))
    require(base["execution_authorized"] is False and money(base["proposed_ceiling_usd"]) == 5,
            "ORIGINAL_PREPARED_STUDY_REQUIRED")
    require(not within_root(PERMISSION).exists() and not within_root(base["ledger_path"]).exists(),
            "EXISTING_CAMPAIGN_REQUIRES_REVIEW")
    proposal = {**base, "schema": "v16-fresh-repair-four-dollar-proposal-v1",
        "proposed_ceiling_usd": "4", "previous_proposed_ceiling_usd": "5",
        "prepared_sha256": _sha256_file(within_root(fresh.PREPARED)),
        "amendment": "Available credit is below the prior proposal; propose a $4 maximum with a reserve. Approval pending.",
        "source_sha256": {**base["source_sha256"], **{name:_sha256_file(within_root(name)) for name in EXTRA}}}
    write_signed(within_root(PROPOSAL), proposal, private_key)
    return {"prepared": True, "execution_authorized": False, "proposed_ceiling_usd": "4", "paid_requests": 0}


def load_proposal():
    proposal = verified_document(within_root(PROPOSAL), within_root(fresh.PUBLIC_KEY))
    base = verified_document(within_root(fresh.PREPARED), within_root(fresh.PUBLIC_KEY))
    require(proposal["schema"] == "v16-fresh-repair-four-dollar-proposal-v1"
            and proposal["execution_authorized"] is False
            and money(proposal["proposed_ceiling_usd"]) == 4
            and proposal["prepared_sha256"] == _sha256_file(within_root(fresh.PREPARED)), "PROPOSAL_CHANGED")
    changed = {"schema", "proposed_ceiling_usd", "source_sha256"}
    require(all(proposal.get(k) == v for k,v in base.items() if k not in changed), "STUDY_CONFIGURATION_CHANGED")
    require(all(proposal["source_sha256"].get(k) == v for k,v in base["source_sha256"].items()), "FROZEN_SOURCES_CHANGED")
    return proposal


def authorize(private_key, approved_ceiling):
    proposal = load_proposal()
    require(money(approved_ceiling) == 4, "EXPLICIT_FOUR_DOLLAR_APPROVAL_REQUIRED")
    require(not within_root(proposal["ledger_path"]).exists(), "EXISTING_CAMPAIGN_REQUIRES_REVIEW")
    permission = {**proposal, "schema": "v16-fresh-repair-four-dollar-permission-v1",
        "execution_authorized": True, "ceiling_usd": "4", "proposal_sha256": _sha256_file(within_root(PROPOSAL))}
    write_signed(within_root(PERMISSION), permission, private_key)
    return {"authorized": True, "ceiling_usd": "4"}


def load_permission():
    proposal = load_proposal()
    permission = verified_document(within_root(PERMISSION), within_root(fresh.PUBLIC_KEY))
    expected = {**proposal, "schema": "v16-fresh-repair-four-dollar-permission-v1",
        "execution_authorized": True, "ceiling_usd": "4", "proposal_sha256": _sha256_file(within_root(PROPOSAL))}
    require(permission == expected, "PERMISSION_CHANGED")
    return permission


def run(plan, cases, *, transport_factory=Transport):
    require(plan.get("execution_authorized") is True and money(plan["ceiling_usd"]) == 4, "PAID_EXECUTION_NOT_AUTHORIZED")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "authorize", "run", "analyze"))
    parser.add_argument("--private-key", type=Path)
    parser.add_argument("--approved-ceiling")
    args = parser.parse_args()
    if args.action == "prepare": result = prepare(args.private_key)
    elif args.action == "verify":
        load_proposal()
        result = {"verified": True, "execution_authorized": False, "proposed_ceiling_usd": "4"}
    elif args.action == "authorize": result = authorize(args.private_key, args.approved_ceiling)
    else:
        plan = load_permission()
        _, cases = fresh.load_prepared()
        if args.action == "run": result = run(plan, cases)
        else:
            result = fresh.analyze(plan, cases)
            with within_root(fresh.PREFIX+"_RESULTS.json").open("x") as stream:
                stream.write(json.dumps(result, indent=2, sort_keys=True)+"\n")
            result = {k:v for k,v in result.items() if k not in ("episode_table", "analysis")}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__": main()
