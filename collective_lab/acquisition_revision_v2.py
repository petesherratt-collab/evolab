"""Offline public-model acquisition revision. No provider or live world sampling.

The finite generative rules below are fully public, including channel partitions
and nuisance priors. The exact planner therefore is a public benchmark, not an
oracle receiving a selected hidden answer. Four fixed development profiles/class.
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product

VERSION = "public-acquisition-v2-dev"
CLASSES = ("direct", "complementary", "source_check")
WALLETS = (3, 4, 6)
POLICIES = ("cheapest", "random_bundle", "gain_per_cost", "public_optimal")


def specification(task_class, profile):
    if task_class not in CLASSES or profile not in range(4):
        raise ValueError("UNKNOWN_DEVELOPMENT_PROFILE")
    # Rotation changes labels only. Price/reliability changes are explicit public
    # factors, never selected using policy performance or a realized answer.
    candidates = list("ABCDE")
    candidates = candidates[profile:]+candidates[:profile]
    noise = .25 if profile % 2 == 0 else .4
    spec = {"version": VERSION, "task_class": task_class, "profile": profile,
            "candidates": candidates, "fault_prior": [0.2]*5,
            "regime_faithfulness": .8, "other_regime_probability": .05,
            "reference_route_cost": 6, "noise_flip_probability": noise,
            "model": "F uniform; R=F with probability .8, each other regime .05; all stated nuisances independent of F and R.",
            "development_only": True}
    if task_class == "direct":
        spec["partitions"] = [[0, 0, 0, 1, 1], [0, 1, 0, 1, 0], [0, 0, 1, 1, 2], list(range(5))]
        costs = [1, 2, 3, 6] if profile < 2 else [1, 3, 2, 6]
        descriptions = ["Binary screen; flip its disclosed partition bit with the stated noise probability.",
                        "Exact binary partition.", "Exact three-category partition.", "Exact five-category observation regime panel."]
        spec["items"] = [{"id": f"D{i}", "cost": cost, "description": descriptions[i]} for i, cost in enumerate(costs)]
        spec["packages"] = [[i] for i in range(4)]
        spec["reference_route"] = [3]
        spec["equations"] = "Y0=partition0[R] XOR N; Y1=partition1[R]; Y2=partition2[R]; Y3=R. N~Bernoulli(noise_flip_probability)."
    elif task_class == "complementary":
        spec["partitions"] = [[0, 0, 0, 1, 1], [0, 0, 1, 1, 2], list(range(5))]
        spec["moduli"] = [2, 3, 5]
        costs = [1, 1, 1, 2, 3, 3] if profile < 2 else [1, 2, 1, 1, 3, 3]
        spec["items"] = [{"id": f"P{i//2}{'R' if i%2 == 0 else 'T'}", "cost": cost,
                          "description": f"Pair {i//2}: {'uniform reference pad' if i%2 == 0 else 'masked category trace'}; modulus {spec['moduli'][i//2]}."}
                         for i, cost in enumerate(costs)]
        spec["packages"] = [[0, 1], [2, 3], [4, 5]]
        spec["reference_route"] = [4, 5]
        spec["equations"] = "For pair j, Uj is independent uniform modulo mj; reference=Uj, trace=(Uj+partitionj[R]) mod mj. Pair 0 additionally XOR-flips its binary category with N. Decode (trace-reference) mod mj. Every member alone is uninformative."
    else:
        spec["fresh_probability"] = (.25, .5, .75, .5)[profile]
        spec["items"] = [
            {"id": "CACHE", "cost": 1, "description": "Observed regime if fresh, otherwise an independent uniform proxy regime."},
            {"id": "SOURCE", "cost": 1 if profile < 2 else 2, "description": "Exact freshness bit: 1=current, 0=stale."},
            {"id": "RAW", "cost": 4, "description": "Physical regime index plus calibration offset modulo five."},
            {"id": "CAL", "cost": 2, "description": "Calibration offset, independent uniform bit 0 or 1."}]
        spec["packages"] = [[0], [1], [2], [3], [0, 1], [2, 3]]
        spec["reference_route"] = [2, 3]
        spec["equations"] = "S~Bernoulli(fresh_probability), Z uniform over five regimes, C uniform {0,1}; CACHE=R if S else Z; SOURCE=S; RAW=(R+C) mod 5; CAL=C. S,Z,C independent."
    return spec


def compile_public_model(spec):
    """Return all (regime index, observation tuple, probability) possibilities.

    No selected world/answer exists here. This entire distribution can be derived
    by any policy from the supplied specification.
    """
    rows = []
    cls, noise = spec["task_class"], spec["noise_flip_probability"]
    for regime in range(5):
        if cls == "direct":
            for flip in (0, 1):
                values = [partition[regime] for partition in spec["partitions"]]
                values[0] ^= flip
                rows.append((regime, tuple(values), .2*(noise if flip else 1-noise)))
        elif cls == "complementary":
            moduli = spec["moduli"]
            for pads in product(*(range(m) for m in moduli)):
                for flip in (0, 1):
                    values = []
                    for j, (pad, modulus) in enumerate(zip(pads, moduli)):
                        category = spec["partitions"][j][regime]
                        if j == 0:
                            category ^= flip
                        values.extend((pad, (pad+category) % modulus))
                    rows.append((regime, tuple(values), .2*(noise if flip else 1-noise)/30))
        elif cls == "source_check":
            p = spec["fresh_probability"]
            for fresh, proxy, calibration in product((0, 1), range(5), (0, 1)):
                rows.append((regime, (regime if fresh else proxy, fresh, (regime+calibration) % 5, calibration),
                             .2*(p if fresh else 1-p)/10))
        else:
            raise ValueError("UNKNOWN_MODEL")
    if abs(sum(weight for _, _, weight in rows)-1) > 1e-12:
        raise ValueError("PUBLIC_MODEL_MASS_INVALID")
    return tuple(rows)


class PublicPlanner:
    """Exact finite public belief model; no hidden selected world input."""
    def __init__(self, spec):
        self.spec = spec
        self.worlds = compile_public_model(spec)
        self.costs = tuple(e["cost"] for e in spec["items"])
        self.base = spec["other_regime_probability"]
        self.scale = spec["regime_faithfulness"]-self.base
        self.full_risk = 1-(spec["regime_faithfulness"]**2+4*self.base**2)
        # Per-instance caches: avoid retaining all previous fixture planners.
        self.consistent = lru_cache(None)(self._consistent)
        self.belief = lru_cache(None)(self._belief)
        self.transitions = lru_cache(None)(self._transitions)

    def _consistent(self, state):
        return tuple(w for w in self.worlds if all(w[1][i] == value for i, value in state))

    def _belief(self, state):
        masses = [0.0]*5
        for regime, _, weight in self.consistent(state):
            masses[regime] += weight
        total = sum(masses)
        if total <= 0:
            raise ValueError("IMPOSSIBLE_PUBLIC_OBSERVATION")
        probabilities = tuple(self.base+self.scale*mass/total for mass in masses)
        risk = 1-sum(p*p for p in probabilities)
        return probabilities, max(0.0, risk-self.full_risk)

    def _transitions(self, state, bundle):
        if not bundle or set(bundle) & {i for i, _ in state}:
            raise ValueError("INVALID_ATOMIC_BUNDLE")
        masses = defaultdict(float)
        for _, outcomes, weight in self.consistent(state):
            masses[tuple(outcomes[i] for i in bundle)] += weight
        total = sum(masses.values())
        return tuple((tuple(sorted((*state, *zip(bundle, values)))), mass/total) for values, mass in sorted(masses.items()))

    def choices(self, state, remaining, policy):
        owned = {i for i, _ in state}
        if policy == "public_optimal":
            packages = [(i,) for i in range(len(self.costs))]
        elif policy == "gain_per_cost":
            packages = [*self.spec["packages"], *combinations(range(len(self.costs)), 2)]
        else:
            packages = self.spec["packages"]
        new = {tuple(sorted(set(p)-owned)) for p in packages}
        return sorted((b for b in new if b and sum(self.costs[i] for i in b) <= remaining),
                      key=lambda b: (sum(self.costs[i] for i in b), b))

    def evaluate(self, wallet, policy):
        if policy not in POLICIES or type(wallet) is not int or wallet < 0:
            raise ValueError("INVALID_POLICY_OR_WALLET")
        start_gap = self.belief(())[1]

        @lru_cache(None)
        def visit(state):
            spent = sum(self.costs[i] for i, _ in state)
            gap = self.belief(state)[1]
            # Return expected terminal gap, total spend, sufficient fraction,
            # additional purchase batches. Exact planner ties prefer less spend.
            stop = (gap, float(spent), float(gap < 1e-12), 0.0)
            choices = self.choices(state, wallet-spent, policy)
            if gap < 1e-12 or not choices:
                return stop

            def outcome(bundle):
                result = [0.0]*4
                for child, probability in self.transitions(state, bundle):
                    sub = visit(child)
                    for j in range(4):
                        result[j] += probability*sub[j]
                result[3] += 1
                return tuple(result)

            if policy == "public_optimal":
                options = [stop, *(outcome(b) for b in choices)]
                return min(options, key=lambda x: (round(x[0], 12), round(x[1], 12), round(x[3], 12)))
            if policy == "cheapest":
                return outcome(choices[0])
            if policy == "gain_per_cost":
                values = [(gap-sum(prob*self.belief(child)[1] for child, prob in self.transitions(state, b)))/sum(self.costs[i] for i in b) for b in choices]
                best = max(values)
                if best < 1e-12:
                    return stop
                return outcome(next(b for b, value in zip(choices, values) if value >= best-1e-12))
            results = [outcome(b) for b in choices]
            return tuple(sum(x[i] for x in results)/len(results) for i in range(4))

        result = visit(())
        if result[0] > start_gap+1e-10 or result[1] > wallet+1e-10:
            raise ValueError("INVALID_EXPECTED_RESULT")
        return {"gap": result[0], "evidence_spend": result[1], "sufficient_probability": result[2],
                "purchase_batches": result[3], "policy_states": visit.cache_info().currsize}

    def check_full_model(self):
        """Independent direct squared-distance check at every single observation.

        Also verify full acquisition resolves R for every possible outcome, and
        validate uniform latent priors by expanding all F/R joint probabilities.
        """
        states = {()}
        for _, values, _ in self.worlds:
            states.add(tuple(enumerate(values)))
            states.update(((i, value),) for i, value in enumerate(values))
            reference = tuple((i, values[i]) for i in self.spec["reference_route"])
            if self.belief(reference)[1] > 1e-12:
                raise ValueError("REFERENCE_ROUTE_NOT_RESOLVING")
        prior = [0.0]*5
        for regime, _, weight in self.worlds:
            for fault in range(5):
                prior[fault] += weight*(self.base+self.scale*(fault == regime))
        if max(abs(p-.2) for p in prior) > 1e-12:
            raise ValueError("FAULT_PRIOR_INVALID")
        for state in states:
            q, gap = self.belief(state)
            worlds = self.consistent(state)
            mass = sum(w[2] for w in worlds)
            direct = sum(weight*sum((q[c]-(self.base+self.scale*(c == regime)))**2 for c in range(5))
                         for regime, _, weight in worlds)/mass
            if abs(direct-gap) > 1e-12:
                raise ValueError("GAP_IDENTITY_FAILED")
            if len(state) == len(self.costs) and gap > 1e-12:
                raise ValueError("FULL_CATALOGUE_NOT_RESOLVING")
        return {"checked_states": len(states), "worlds": len(self.worlds), "uniform_fault_prior": True,
                "full_catalogue_resolves_regime": True, "squared_distance_identity": True}
