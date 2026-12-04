"""Offline prototype for evidence-checked relational reports, not a live repair.

Only easy/moderate relational packets with a uniquely resolved signature are
supported. This is a separate deterministic-verifier method, not an improvement
claim about the frozen LLM. No oracle, private world, network or history input.
"""
from __future__ import annotations

import math
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def public_calculation(public_task, packet):
    require(public_task["task_class"] == "relational" and public_task["difficulty"] in {"easy", "moderate"},
            "UNSUPPORTED_CLASS_OR_BAND")
    require(all(rule in public_task["briefing"] for rule in (
        "the five latent faults have equal prior probability",
        "For each numbered pair, XOR its reference and trace to recover one signature bit.",
        "Relational reference phases are independent fair bits.")), "UNSUPPORTED_PUBLIC_PROBABILITY_MODEL")
    candidates = public_task["candidates"]
    universe = set(candidates)
    require(len(candidates) == len(universe) == 5, "CANDIDATE_UNIVERSE_INVALID")
    catalogue = {e["evidence_id"]: e for e in public_task["evidence_catalogue"]}
    require(set(packet) <= catalogue.keys(), "UNKNOWN_EVIDENCE")
    members = {}
    for eid, item in catalogue.items():
        match = re.search(r"\b(Reference|Trace) member of diagnostic pair ([123])\b", item["description"])
        if match:
            key = int(match[2]), match[1]
            require(key not in members, "AMBIGUOUS_PAIR_WIRING")
            members[key] = eid
    remaining, steps = set(universe), []
    for pair in (1, 2, 3):
        reference, trace = members.get((pair, "Reference")), members.get((pair, "Trace"))
        if reference not in packet or trace not in packet:
            continue
        a = re.fullmatch(r"Reference phase: ([01])\.", packet[reference])
        b = re.match(r"Trace phase: ([01])\.", packet[trace])
        require(a is not None and b is not None, "PUBLIC_PHASE_MISSING")
        groups = []
        for bit in (0, 1):
            matches = re.findall(rf"XOR {bit} maps to \[([^\]]+)\]", packet[trace])
            require(len(matches) == 1, "PUBLIC_MAPPING_MISSING_OR_AMBIGUOUS")
            group = matches[0].split(", ")
            require(len(set(group)) == len(group) and set(group) <= universe, "INVALID_MAPPING_GROUP")
            groups.append(set(group))
        require(not groups[0].intersection(groups[1]) and groups[0] | groups[1] == universe, "MAPPING_NOT_PARTITION")
        bit = int(a[1]) ^ int(b[1])
        remaining &= groups[bit]
        steps.append({"pair": pair, "reference_id": reference, "trace_id": trace,
                      "xor": bit, "compatible_candidates": sorted(groups[bit])})
    require(bool(steps) and len(remaining) == 1, "UNRESOLVED_SIGNATURE")
    faithful = re.search(r"regime equals the latent fault with probability ([0-9.eE+-]+);", public_task["briefing"])
    other = re.search(r"each other candidate regime has probability ([0-9.eE+-]+)\.", public_task["briefing"])
    require(faithful is not None and other is not None, "PUBLIC_RELIABILITY_MISSING")
    a, b = float(faithful[1]), float(other[1])
    require(math.isfinite(a) and math.isfinite(b) and 0 <= b < a <= 1
            and math.isclose(a+4*b, 1, rel_tol=0, abs_tol=1e-12), "PUBLIC_RELIABILITY_INVALID")
    regime = next(iter(remaining))
    posterior = {c: a if c == regime else b for c in candidates}
    total = sum(posterior.values())
    return {"pairs": steps, "observed_regime": regime,
            "posterior": {c: p/total for c,p in posterior.items()}}


def verify_and_build(public_task, packet, certificate):
    """Reject bad certificates; build every final field from the verified result.

    A proposed model certificate must cover all complete acquired core pairs.
    Free-text rationale and independent probability/diagnosis fields are not
    accepted as inputs. Unsupported or unresolved packets fail closed.
    """
    require(isinstance(certificate, dict) and set(certificate) == {"pairs", "observed_regime"}, "CERTIFICATE_SHAPE_INVALID")
    calculation = public_calculation(public_task, packet)
    pairs = certificate["pairs"]
    require(isinstance(pairs, list) and len(pairs) == len(calculation["pairs"]), "AVAILABLE_PAIRS_MUST_BE_COVERED")
    by_pair = {}
    for pair in pairs:
        require(isinstance(pair, dict) and set(pair) == {"pair", "reference_id", "trace_id", "xor", "compatible_candidates"}, "PAIR_SHAPE_INVALID")
        require(type(pair["pair"]) is int and pair["pair"] not in by_pair, "PAIR_ID_INVALID")
        require(type(pair["xor"]) is int and pair["xor"] in (0, 1), "XOR_VALUE_INVALID")
        group = pair["compatible_candidates"]
        require(isinstance(group, list) and all(isinstance(c, str) for c in group)
                and len(group) == len(set(group)), "CLAIMED_SET_INVALID")
        by_pair[pair["pair"]] = {**pair, "compatible_candidates": sorted(group)}
    require(by_pair == {p["pair"]: p for p in calculation["pairs"]}, "CERTIFICATE_CONTRADICTS_PUBLIC_EVIDENCE")
    regime = calculation["observed_regime"]
    require(certificate["observed_regime"] == regime, "REGIME_CONTRADICTS_VERIFIED_SETS")
    steps = calculation["pairs"]
    rationale = " ".join(f"Pair {p['pair']}: {p['reference_id']} XOR {p['trace_id']} = {p['xor']}, "
                         f"compatible with {{{', '.join(p['compatible_candidates'])}}}." for p in steps)
    rationale += (f" Intersection: {{{regime}}}. This resolves the observation regime, not the latent fault. "
                  "Apply the disclosed shared reliability once to obtain the reported probabilities.")
    return {"diagnosis": regime, "probabilities": calculation["posterior"],
            "cited_evidence": sorted({p[k] for p in steps for k in ("reference_id", "trace_id")}),
            "rationale": rationale,
            "strongest_alternative": next(c for c in public_task["candidates"] if c != regime),
            "recommended_verification": []}
