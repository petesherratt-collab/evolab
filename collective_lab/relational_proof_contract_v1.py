"""Offline terminal contract for trusted v1.6 public tasks; no live caller.

No oracle, hidden world, history, network, retry, or automatic fallback. The
deterministic baseline deliberately shares the verifier's public calculation.
"""
from __future__ import annotations

import json

from .relational_report_guard_candidate import public_calculation, verify_and_build

VERSION = "relational-proof-v1"
MAX_RESPONSE_BYTES = 16384
ABSTENTION_REASONS = {"insufficient_evidence", "unsupported_task", "unable_to_prove"}


def _terminal(status, reason, report=None):
    return {"contract": VERSION, "status": status, "reason": reason, "report": report}


def _public_check(task, packet):
    """Validate structural input; semantic provenance belongs to the harness.

    Only generator-owned task definitions are in scope, not arbitrary prose
    asserting a probability model. Do not convert internal bugs to abstentions.
    """
    if not isinstance(task, dict) or not isinstance(packet, dict):
        return None, _terminal("invalid_input", "PUBLIC_INPUT_SHAPE")
    if not all(isinstance(task.get(k), str) for k in ("task_class", "difficulty", "briefing")):
        return None, _terminal("invalid_input", "PUBLIC_INPUT_SHAPE")
    candidates, catalogue = task.get("candidates"), task.get("evidence_catalogue")
    if (not isinstance(candidates, list) or not all(isinstance(c, str) for c in candidates)
            or not isinstance(catalogue, list)
            or not all(isinstance(e, dict) and isinstance(e.get("evidence_id"), str)
                       and isinstance(e.get("description"), str) for e in catalogue)
            or not all(isinstance(k, str) and isinstance(v, str) for k, v in packet.items())):
        return None, _terminal("invalid_input", "PUBLIC_INPUT_SHAPE")
    if len({e["evidence_id"] for e in catalogue}) != len(catalogue):
        return None, _terminal("invalid_input", "DUPLICATE_EVIDENCE_ID")
    try:
        return public_calculation(task, packet), None
    except ValueError as exc:
        reason = str(exc)
        status = ("unsupported" if reason.startswith("UNSUPPORTED_") else
                  "unresolved" if reason == "UNRESOLVED_SIGNATURE" else "invalid_input")
        return None, _terminal(status, reason)


def deterministic_only(task, packet):
    """Solve using public evidence alone. This does not acquire evidence."""
    calculation, failure = _public_check(task, packet)
    if failure is not None:
        return failure
    certificate = {k: calculation[k] for k in ("pairs", "observed_regime")}
    return _terminal("accepted", "PUBLIC_RULE_BASELINE",
                     verify_and_build(task, packet, certificate))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _nonfinite(value):
    raise ValueError("NONFINITE_JSON_NUMBER")


def check_response(task, packet, response_text):
    """Check exactly one response. Failure returns no corrected report.

    Public eligibility is checked first, before a future caller spends money.
    A syntactically valid abstention is recorded even on a solvable packet.
    """
    _, failure = _public_check(task, packet)
    if failure is not None:
        return failure
    if not isinstance(response_text, str):
        return _terminal("rejected", "RESPONSE_NOT_TEXT")
    try:
        if len(response_text.encode("utf-8")) > MAX_RESPONSE_BYTES:
            return _terminal("rejected", "RESPONSE_TOO_LARGE")
        value = json.loads(response_text, object_pairs_hook=_unique_object, parse_constant=_nonfinite)
    except (ValueError, UnicodeError, RecursionError):
        return _terminal("rejected", "INVALID_JSON")
    if not isinstance(value, dict) or value.get("contract") != VERSION:
        return _terminal("rejected", "ENVELOPE_INVALID")
    if value.get("action") == "abstain":
        if (set(value) != {"contract", "action", "reason"}
                or not isinstance(value["reason"], str) or value["reason"] not in ABSTENTION_REASONS):
            return _terminal("rejected", "ABSTENTION_INVALID")
        return _terminal("abstained", value["reason"])
    if value.get("action") != "prove" or set(value) != {"contract", "action", "certificate"}:
        return _terminal("rejected", "ENVELOPE_INVALID")
    try:
        report = verify_and_build(task, packet, value["certificate"])
    except ValueError as exc:
        return _terminal("rejected", str(exc))
    return _terminal("accepted", "CERTIFICATE_VERIFIED", report)
