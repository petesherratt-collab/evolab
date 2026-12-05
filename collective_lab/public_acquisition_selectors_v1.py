"""Public-only selection rules for trusted v1.6 generator text, not a launcher.

No hidden worlds, scoring oracle, history from other policies or provider client.
The action library is explicit and restricted; this is not an optimal planner.
"""
import re


def catalogue(task, packet):
    items = task["evidence_catalogue"]
    index = {e["evidence_id"]: e for e in items}
    if len(index) != len(items) or not set(packet) <= index.keys():
        raise ValueError("INVALID_PUBLIC_CATALOGUE_OR_PACKET")
    return index


def active_items(task, packet):
    index = catalogue(task, packet)
    routers = [eid for eid, e in index.items() if "Routing check selecting" in e["description"]]
    if len(routers) > 1:
        raise ValueError("AMBIGUOUS_ROUTER")
    branch = None
    if routers and routers[0] in packet:
        match = re.fullmatch(r"Routing result: branch ([AB]) is active\.", packet[routers[0]])
        if not match:
            raise ValueError("INVALID_ROUTER_OBSERVATION")
        branch = match[1]
    active = {}
    for eid, item in index.items():
        match = re.search(r"Branch ([AB]) probe\.", item["description"])
        if not match or match[1] == branch:
            active[eid] = item
    return active, routers


def mapped_set(text, universe):
    match = re.search(r"compatible candidates are: ([^.]+)\.", text)
    if not match:
        raise ValueError("MAPPING_MISSING")
    values = match[1].split(", ")
    group = set(values)
    if len(group) != len(values) or not group or not group <= universe:
        raise ValueError("INVALID_MAPPING")
    return group


def public_state(task, packet):
    """Exact compatible regime set from supported, purchased noiseless channels.

    No probability vector is generated. Stale cached data never constrain the
    current regime; every inverted physical set is complemented, including zeros.
    """
    active, _ = active_items(task, packet)
    universe = set(task["candidates"])
    remaining = set(universe)
    calibration = next((eid for eid, e in active.items() if "Read the polarity calibration" in e["description"]), None)
    provenance = next((eid for eid, e in active.items() if "Check whether the cached estimator" in e["description"]), None)
    polarity = packet.get(calibration)
    freshness = packet.get(provenance)
    if polarity not in (None, "Calibration polarity: normal.", "Calibration polarity: inverted."):
        raise ValueError("INVALID_CALIBRATION")
    if freshness not in (None, "Estimator source: current.", "Estimator source: stale."):
        raise ValueError("INVALID_PROVENANCE")
    pairs = {}
    for eid, item in active.items():
        d = item["description"]
        if eid not in packet:
            continue
        if "Independent diagnostic channel" in d:
            remaining &= mapped_set(packet[eid], universe)
        if "Physical measurement for signature bit" in d and polarity is not None:
            group = mapped_set(packet[eid], universe)
            remaining &= universe-group if polarity.endswith("inverted.") else group
        if "Cached estimator output for signature bit" in d and freshness == "Estimator source: current.":
            remaining &= mapped_set(packet[eid], universe)
        match = re.search(r"(Reference|Trace) member of diagnostic pair ([123])\b", d)
        if match:
            key = (int(match[2]), match[1])
            if key in pairs:
                raise ValueError("AMBIGUOUS_PAIR")
            pairs[key] = eid
    for number in (1, 2, 3):
        reference, trace = pairs.get((number, "Reference")), pairs.get((number, "Trace"))
        if reference is None or trace is None:
            continue
        a = re.fullmatch(r"Reference phase: ([01])\.", packet[reference])
        b = re.match(r"Trace phase: ([01])\.", packet[trace])
        if not a or not b:
            raise ValueError("INVALID_PHASE")
        groups = []
        for bit in (0, 1):
            matches = re.findall(rf"XOR {bit} maps to \[([^\]]+)\]", packet[trace])
            if len(matches) != 1:
                raise ValueError("INVALID_XOR_MAPPING")
            groups.append(set(matches[0].split(", ")))
        if groups[0] & groups[1] or groups[0] | groups[1] != universe:
            raise ValueError("INVALID_XOR_PARTITION")
        remaining &= groups[int(a[1]) ^ int(b[1])]
    if not remaining:
        raise ValueError("CONTRADICTORY_PUBLIC_SETS")
    return remaining


def bundles(task, packet, remaining_budget):
    """Core direct/pair/physical and provenance-checked cached alternatives.

    Excludes noisy repeats, unidentified duplicates, pair 4 and nuisance items.
    Cached duplicate bits are represented by their cheapest ID, tied by ID.
    A router is a separate dependency action; unseen branch values are not used.
    """
    active, routers = active_items(task, packet)
    costs = {eid: e["cost"] for eid, e in catalogue(task, packet).items()}
    calibration = next((eid for eid, e in active.items() if "Read the polarity calibration" in e["description"]), None)
    provenance = next((eid for eid, e in active.items() if "Check whether the cached estimator" in e["description"]), None)
    choices, pairs, cached = [], {}, {}
    for router in routers:
        if router not in packet:
            choices.append({router})
    for eid, item in active.items():
        d = item["description"]
        if "Independent diagnostic channel" in d:
            choices.append({eid})
        if "Physical measurement for signature bit" in d:
            if calibration is None:
                if (any(router not in packet for router in routers)
                        and any("Read the polarity calibration" in e["description"]
                                for e in catalogue(task, packet).values())):
                    continue  # Hard trap gates calibration itself behind the router.
                raise ValueError("CALIBRATION_NOT_CATALOGUED")
            choices.append({eid, calibration})
        match = re.search(r"(Reference|Trace) member of diagnostic pair ([123])\b", d)
        if match:
            key = (int(match[2]), match[1])
            if key in pairs:
                raise ValueError("AMBIGUOUS_PAIR")
            pairs[key] = eid
        match = re.search(r"Cached estimator output for signature bit ([123])\b", d)
        if match:
            cached.setdefault(int(match[1]), []).append(eid)
    for pair in (1, 2, 3):
        if (pair, "Reference") in pairs and (pair, "Trace") in pairs:
            choices.append({pairs[pair, "Reference"], pairs[pair, "Trace"]})
    if cached and provenance is None:
        raise ValueError("PROVENANCE_NOT_CATALOGUED")
    if cached and provenance not in packet:
        choices.append({provenance})  # Inspect freshness before committing to cached readings.
    if packet.get(provenance) != "Estimator source: stale.":
        for ids in cached.values():
            if not set(ids) & packet.keys():
                choices.append({min(ids, key=lambda eid: (costs[eid], eid)), provenance})
    new = {tuple(sorted(choice-packet.keys())) for choice in choices}
    return sorted((b for b in new if b and sum(costs[eid] for eid in b) <= remaining_budget),
                  key=lambda b: (sum(costs[eid] for eid in b), b))


def actions(task, packet, remaining_budget, policy):
    """List of (atomic purchase, probability); empty means a valid stop."""
    if len(public_state(task, packet)) == 1:
        return []
    choices = bundles(task, packet, remaining_budget)
    if not choices:
        return []
    if policy == "adaptive_cheapest":
        return [(choices[0], 1.0)]
    if policy == "random_feasible":
        return [(choice, 1/len(choices)) for choice in choices]
    raise ValueError("UNKNOWN_POLICY")
