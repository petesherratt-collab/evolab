"""Offline reconstruction of acquisition inputs; no provider client or launcher.

Saved responses are fed through the frozen harness. Reconstructed requests are
not original wire captures: the historical ledger stored response/usage metadata,
not complete outgoing prompts. Fixtures keep public inputs separate from labels.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from evolutionary_lab.evidence import verify_ledger
from . import exploratory_v16 as study
from .causal_audit_v16 import public_diagnostic_ids, public_signature
from .openrouter import Completion
from .oracle import ExactOracle
from .pilot_analysis_v16 import close_tree
from .pilot_v16 import _sha256_file, check_sources, within_root
from .protocol_v16 import ACQUISITION_CONDITIONS
from .runner_v16 import HarnessV16

STEM = "CAUSAL_V16_ACQUISITION_TRACE_AUDIT_20261204"
FOCUS_TASKS = (6, 15, 17, 25, 34)
# Manual review of the ten saved histories: first explicit unique-regime claim.
# Earlier buy decisions describe plans or unresolved uncertainty, not a diagnosis.
REVIEWED_CLAIMS = {
    (6, "acquisition_single"): (1, "sensor_bias"),
    (6, "acquisition_collective"): (1, "sensor_bias"),
    (15, "acquisition_single"): (1, "controller_timing_fault"),
    (15, "acquisition_collective"): (2, "actuator_stiction"),
    (17, "acquisition_single"): (2, "controller_timing_fault"),
    (17, "acquisition_collective"): (2, "circulation_loss"),
    (25, "acquisition_single"): (2, "none_of_the_above"),
    (25, "acquisition_collective"): (2, "none_of_the_above"),
    (34, "acquisition_single"): (2, "sensor_bias"),
    (34, "acquisition_collective"): (2, "sensor_bias"),
}

CALIBRATION_CHECK = (
    " Independently verify the mapping from the acquired observations before diagnosing. "
    "For a physical measurement, its printed compatible-candidate list describes the "
    "reported RAW bit value; it is not always the bit=1 list. Select the active branch "
    "where routing is required. With normal polarity retain each raw-bit list; with "
    "inverted polarity take the complement of EACH raw-bit list within the full "
    "candidate universe, including lists printed beside raw zeros. Intersect the "
    "resulting sets. Use only acquired, applicable observations and their disclosed "
    "dependencies. For current cached observations use their disclosed mappings; "
    "stale cached observations do not establish the current regime. Distinguish the "
    "resolved observation regime from the latent fault and apply the shared reliability "
    "once. Show the decisive set calculation concisely in the existing rationale field."
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def normalized_event(value):
    value = deepcopy(value)
    if "score" in value:
        value["score"]["probability_leaders"].sort()
    return value


class ReplayLedger:
    def __init__(self):
        self.rows = []

    def append(self, value):
        self.rows.append(deepcopy(value))


class ReplayClient:
    """A finite queue of recorded responses; never constructs a network transport."""
    def __init__(self, completions):
        self.completions = completions
        self.requests = []

    def complete(self, messages, **kwargs):
        require(len(self.requests) < len(self.completions), "REPLAY_EXTRA_REQUEST")
        saved = self.completions[len(self.requests)]
        request = deepcopy({"messages": messages, **kwargs})
        payload = json.loads(messages[1]["content"])
        require(sorted(payload["evidence_packet"]) == saved["visible_evidence_ids"], "REPLAY_PACKET_CHANGED")
        require(kwargs["max_tokens"] == saved["completion_cap"], "REPLAY_CAP_CHANGED")
        self.requests.append(request)
        return Completion(saved["request_id"], "offline-replay", None,
                          deepcopy(saved["message"]), deepcopy(saved["usage"]), saved["finish_reason"])


def replay_episode(case, condition, rows):
    completions = [r for r in rows if r["kind"] == "causal_v16_completion"]
    client, ledger = ReplayClient(completions), ReplayLedger()
    result = HarnessV16(client, ledger).run_condition(case, condition)
    require(len(client.requests) == len(completions), "REPLAY_MISSING_REQUEST")
    require(len(ledger.rows) == len(rows) and all(
        close_tree(normalized_event(a), normalized_event(b))
        for a, b in zip(ledger.rows, rows)), "REPLAY_EVENT_MISMATCH")
    return result, dict(zip((r["phase"] for r in completions), client.requests))


def physical_set_calculation(public_task, packet):
    """Independent, public-only calculation and a deliberately wrong comparator.

    The comparator treats every printed set as the bit=1 set, then chooses it or
    its complement using the corrected bit. It is a descriptive error pattern,
    not evidence about the model's unobserved internal reasoning.
    """
    require(public_task["task_class"] == "coordination_trap", "TRAP_ONLY")
    ids = public_diagnostic_ids(public_task, packet)
    require(set(ids) <= set(packet), "INCOMPLETE_PHYSICAL_ROUTE")
    calibrations = [packet[eid] for eid in ids if "Calibration polarity:" in packet[eid]]
    require(len(calibrations) == 1, "CALIBRATION_NOT_UNIQUE")
    inverted = "Calibration polarity: inverted." in calibrations[0]
    universe = set(public_task["candidates"])
    correct, mistaken, steps = set(universe), set(universe), []
    for eid in sorted(ids):
        match = re.fullmatch(
            r"Physical bit before polarity correction: ([01])\. Under this channel's mapping, "
            r"compatible candidates are: ([^.]+)\.", packet[eid])
        if match is None:
            continue
        raw, printed = int(match[1]), set(match[2].split(", "))
        require(bool(printed) and printed < universe, "INVALID_PRINTED_SET")
        corrected_bit = raw ^ inverted
        calibrated = universe - printed if inverted else printed
        wrong = printed if corrected_bit == 1 else universe - printed
        correct &= calibrated
        mistaken &= wrong
        steps.append({"evidence_id": eid, "raw_bit": raw, "corrected_bit": int(corrected_bit),
                      "printed_raw_bit_set": sorted(printed), "calibrated_set": sorted(calibrated),
                      "mistaken_bit_one_set_rule": sorted(wrong)})
    require(len(steps) == 3 and len(correct) == 1, "PHYSICAL_SIGNATURE_NOT_RESOLVED")
    require(next(iter(correct)) == public_signature(public_task, packet), "PUBLIC_DECODERS_DISAGREE")
    return {"inverted": inverted, "steps": steps, "correct_intersection": sorted(correct),
            "mistaken_bit_one_intersection": sorted(mistaken)}


def final_variant(public_request, *, history_present, explicit_calibration):
    """Only these two prompt factors may change; labels are never an argument."""
    request = deepcopy(public_request)
    payload = json.loads(request["messages"][1]["content"])
    if not history_present:
        payload["history"] = []
    if explicit_calibration:
        payload["instruction"] += CALIBRATION_CHECK
    request["messages"][1]["content"] = json.dumps(payload, sort_keys=True)
    return request


def analyze():
    release = within_root(study.RELEASE)
    plan, cases = study.load_release(release, within_root(study.PUBLIC_KEY))
    check_sources(plan["source_sha256"])
    path = within_root(plan["ledger_path"])
    chain = verify_ledger(path)
    records = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
    require(records[0] == {"kind": "exploratory_started", "permission_sha256": _sha256_file(release)}
            and records[-1]["kind"] == "exploratory_complete", "CAMPAIGN_NOT_COMPLETE")
    rows, fixtures = [], []
    for spec, case in zip(plan["tasks"], cases):
        oracle = ExactOracle(case.causal_task)
        full = oracle.observed_posterior(case.packet_ids)
        regime = public_signature(case.task.public(), case.packet())
        for condition in ACQUISITION_CONDITIONS:
            events = [r for r in records if r.get("task_id") == case.task.task_id
                      and r.get("condition") == condition and r["kind"].startswith("causal_v16_")]
            result, requests = replay_episode(case, condition, events)
            payload = json.loads(requests["final"]["messages"][1]["content"])
            q = oracle.observed_posterior(result["evidence_ids"])
            leader = max(result["report"]["probabilities"], key=result["report"]["probabilities"].get)
            sufficient_phases = [phase for phase, request in requests.items() if phase != "final"
                and close_tree(oracle.observed_posterior(json.loads(request["messages"][1]["content"])["evidence_packet"]), full)]
            row = {"task_index": spec["task_index"], "task_id": spec["task_id"], "condition": condition,
                   "task_class": spec["task_class"], "difficulty": spec["difficulty"],
                   "replayed_requests": len(requests), "all_saved_events_match": True,
                   "final_request_sha256": digest(requests["final"]),
                   "acquired_equals_full_posterior": close_tree(q, full),
                   "first_sufficient_decision_phase": next(iter(sufficient_phases), None),
                   "expected_regime": regime, "final_leader": leader,
                   "oracle_squared_distance": result["score"]["squared_distance_from_acquired_oracle"]}
            if spec["task_index"] in FOCUS_TASKS:
                index, claim = REVIEWED_CLAIMS[spec["task_index"], condition]
                event = payload["history"][index]
                require(event["status"] == "explicit_finish" and index == len(payload["history"])-1,
                        "REVIEWED_EVENT_MOVED")
                require(claim in event["decision"]["remaining_uncertainty"] and leader == claim,
                        "REVIEWED_CLAIM_CHANGED")
                require(sufficient_phases[0] == f"decision_{index}", "CLAIM_NOT_FIRST_SUFFICIENT_INPUT")
                calculation = physical_set_calculation(payload["task"], payload["evidence_packet"])
                row["review"] = {"method": "manual_first_explicit_unique_regime_annotation",
                    "phase": f"decision_{index}", "actor": event["actor"], "claim": claim,
                    "claim_correct": claim == regime, "final_repeats_claim": leader == claim,
                    "remaining_uncertainty_quote": event["decision"]["remaining_uncertainty"],
                    "reason_quote": event["decision"]["reason"], "calculation": calculation,
                    "wrong_rule_matches_final": calculation["mistaken_bit_one_intersection"] == [leader]}
            rows.append(row)
            if spec["task_class"] == "coordination_trap":
                fixtures.append({"task_index": spec["task_index"], "task_id": spec["task_id"],
                    "condition": condition, "public_request": requests["final"],
                    "audit_only_labels": {"expected_regime": regime, "expected_posterior": q,
                        "original_report": result["report"], "original_error": row["oracle_squared_distance"] > 1e-12}})
    errors = [r for r in rows if r["oracle_squared_distance"] > 1e-12]
    require(len(rows) == 72 and len(errors) == 8 and all("review" in r for r in errors), "CASE_SET_CHANGED")
    require(all(r["acquired_equals_full_posterior"] for r in rows), "INSUFFICIENT_ACQUISITION")
    require(all(r["review"]["wrong_rule_matches_final"] for r in errors), "ERROR_PATTERN_CHANGED")
    provenance = {"release_sha256": _sha256_file(release), "ledger_sha256": _sha256_file(path),
                  "ledger_verification": chain, "audit_source_sha256": _sha256_file(Path(__file__)),
                  "frozen_sources_verified": True, "paid_requests": 0, "new_cost_usd": "0",
                  "prompt_provenance": "reconstructed_from_frozen_harness_and_saved_responses_not_wire_capture"}
    audit = {"schema": "v16-acquisition-trace-audit-v1", **provenance,
        "episodes": rows, "summary": {"replayed_episodes": len(rows),
            "replayed_requests": sum(r["replayed_requests"] for r in rows),
            "sufficient_acquisitions": len(rows), "interpretation_errors": len(errors),
            "errors_present_in_first_sufficient_decision": len(errors),
            "errors_repeated_in_final": len(errors), "errors_matching_wrong_bit_one_rule": len(errors),
            "reviewed_correct_counterparts": 2, "fixture_episodes": len(fixtures)},
        "history_causal_effect_established": False, "automatic_promotion": False}
    fixture_document = {"schema": "v16-acquisition-final-regressions-v1", **provenance,
        "scope": "all_24_coordination_trap_acquisition_episodes_in_existing_development_study",
        "execution_authorized": False, "variant_builder": "collective_lab.acquisition_trace_audit_v16.final_variant",
        "fixtures": fixtures}
    return audit, fixture_document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=within_root("collective_runs"))
    args = parser.parse_args()
    paths = [args.output_dir/f"{STEM}.json", args.output_dir/f"{STEM}_FIXTURES.json"]
    require(not any(path.exists() for path in paths), "OUTPUT_EXISTS")
    audit, fixtures = analyze()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for path, document in zip(paths, (audit, fixtures)):
        with path.open("x") as stream:
            stream.write(json.dumps(document, sort_keys=True, indent=2)+"\n")
    print(json.dumps(audit["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
