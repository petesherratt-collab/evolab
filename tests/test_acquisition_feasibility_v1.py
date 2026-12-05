from copy import deepcopy
from types import SimpleNamespace
import unittest

from collective_lab.acquisition_feasibility_v1 import PopulationEvaluator, structural_cost
from collective_lab.public_acquisition_selectors_v1 import actions, bundles, public_state


def miniature_case():
    candidates = tuple("abcde")
    signatures = ((0, 0, 0), (0, 0, 1), (0, 1, 0), (1, 0, 0), (1, 1, 1))
    evidence = []
    for bit in range(3):
        texts = tuple("Observed channel bit: %d. Under this channel's mapping, compatible candidates are: %s." %
                      (value, ", ".join(c for c, sig in zip(candidates, signatures) if sig[bit] == value)) for value in (0, 1))
        evidence.append(SimpleNamespace(evidence_id=str(bit), cost=1, outcome_text=texts))
    public = {"candidates": list(candidates), "task_class": "additive", "difficulty": "easy",
              "evidence_catalogue": [{"evidence_id": str(bit), "cost": 1,
                                      "description": f"Independent diagnostic channel for signature bit {bit+1}"} for bit in range(3)]}
    task = SimpleNamespace(evidence=evidence, candidates=candidates,
                           worlds=[SimpleNamespace(fault=c, outcomes=sig, weight=1) for c, sig in zip(candidates, signatures)],
                           evidence_index=lambda: {str(bit): bit for bit in range(3)})
    return SimpleNamespace(causal_task=task, task=SimpleNamespace(public=lambda: deepcopy(public)), packet_ids=("0", "1", "2"))


class AcquisitionFeasibilityTests(unittest.TestCase):
    def test_exact_tree_matches_hand_calculated_posterior_gaps(self):
        evaluator = PopulationEvaluator(miniature_case())
        for policy in ("adaptive_cheapest", "random_feasible"):
            for budget, expected in ((0, .8), (1, .6), (2, .2), (3, 0)):
                with self.subTest(policy=policy, budget=budget):
                    result = evaluator.evaluate(budget, policy)
                    self.assertAlmostEqual(result["gap"], expected)
                    self.assertAlmostEqual(sum(result["stop_probabilities"].values()), 1)
            result = evaluator.evaluate(3, policy)
            self.assertAlmostEqual(result["spend"], 2.4)
            self.assertAlmostEqual(result["sufficient_probability"], 1)

    def test_complete_route_is_atomic_and_not_an_adaptive_optimum(self):
        evaluator = PopulationEvaluator(miniature_case())
        self.assertEqual(structural_cost(evaluator.public), 3)
        self.assertAlmostEqual(evaluator.evaluate(2, "complete_route")["gap"], .8)
        self.assertAlmostEqual(evaluator.evaluate(3, "complete_route")["spend"], 3)

    def test_population_weights_are_used_instead_of_uniform_world_counts(self):
        case = miniature_case()
        case.causal_task.worlds[0].weight = 6
        evaluator = PopulationEvaluator(case)
        self.assertAlmostEqual(evaluator.evaluate(0, "adaptive_cheapest")["gap"], .6)
        self.assertAlmostEqual(evaluator.evaluate(1, "adaptive_cheapest")["gap"], .425)

    def test_random_policy_is_uniform_over_affordable_bundles(self):
        task = miniature_case().task.public()
        self.assertEqual(actions(task, {}, 0, "random_feasible"), [])
        choices = actions(task, {}, 1, "random_feasible")
        self.assertEqual(len(choices), 3)
        self.assertTrue(all(p == 1/3 for _, p in choices))
        task["evidence_catalogue"].reverse()
        self.assertEqual(actions(task, {}, 1, "random_feasible"), choices)

    def test_relational_members_are_joint_and_never_assume_missing_reference(self):
        task = {"candidates": list("abcde"), "evidence_catalogue": [
            {"evidence_id": "r", "cost": 3, "description": "Reference member of diagnostic pair 1"},
            {"evidence_id": "t", "cost": 3, "description": "Trace member of diagnostic pair 1"}]}
        trace = "Trace phase: 0. XOR 0 maps to [a, b, c]; XOR 1 maps to [d, e]."
        self.assertEqual(bundles(task, {}, 5), [])
        self.assertEqual(bundles(task, {}, 6), [("r", "t")])
        self.assertEqual(public_state(task, {"t": trace}), set("abcde"))
        self.assertEqual(public_state(task, {"r": "Reference phase: 1.", "t": trace}), set("de"))

    def test_calibration_complements_raw_zero_and_stale_cache_is_ignored(self):
        task = {"candidates": list("abcde"), "evidence_catalogue": [
            {"evidence_id": "cal", "cost": 1, "description": "Read the polarity calibration for physical measurements"},
            {"evidence_id": "p", "cost": 1, "description": "Physical measurement for signature bit 1"},
            {"evidence_id": "src", "cost": 1, "description": "Check whether the cached estimator is current"},
            {"evidence_id": "c", "cost": 1, "description": "Cached estimator output for signature bit 1"}]}
        raw = "Physical bit: 0. Under this channel's mapping, compatible candidates are: a, b, c."
        packet = {"p": raw, "cal": "Calibration polarity: inverted.",
                  "src": "Estimator source: stale.", "c": raw}
        self.assertEqual(public_state(task, packet), set("de"))
        self.assertEqual(bundles(task, packet, 10), [])
        self.assertEqual(public_state(task, {"c": raw, "src": "Estimator source: current."}), set("abc"))
        self.assertEqual(bundles(task, {}, 1), [("src",)])
        self.assertEqual(bundles(task, {"src": "Estimator source: stale."}, 2), [("cal", "p")])

    def test_router_prevents_access_to_unseen_or_inactive_branch(self):
        task = {"candidates": list("abcde"), "evidence_catalogue": [
            {"evidence_id": "r", "cost": 1, "description": "Routing check selecting the active branch"},
            {"evidence_id": "a", "cost": 3, "description": "Branch A probe. Independent diagnostic channel"},
            {"evidence_id": "b", "cost": 3, "description": "Branch B probe. Independent diagnostic channel"}]}
        self.assertEqual(bundles(task, {}, 4), [("r",)])
        self.assertEqual(bundles(task, {"r": "Routing result: branch B is active."}, 3), [("b",)])
        self.assertEqual(structural_cost(task), 4)
        task["evidence_catalogue"][-1]["cost"] = 8
        with self.assertRaisesRegex(ValueError, "UNEQUAL_STRUCTURAL_BRANCH_COSTS"):
            structural_cost(task)

    def test_hard_trap_must_route_before_buying_a_calibrated_physical_bundle(self):
        task = {"candidates": list("abcde"), "evidence_catalogue": [
            {"evidence_id": "r", "cost": 1, "description": "Routing check selecting the active branch"},
            {"evidence_id": "a", "cost": 8, "description": "Branch A probe. Read the polarity calibration for physical measurements"},
            {"evidence_id": "b", "cost": 8, "description": "Branch B probe. Read the polarity calibration for physical measurements"},
            {"evidence_id": "p", "cost": 3, "description": "Physical measurement for signature bit 1"}]}
        self.assertEqual(bundles(task, {}, 12), [("r",)])
        self.assertEqual(bundles(task, {"r": "Routing result: branch B is active."}, 11), [("b", "p")])


if __name__ == "__main__":
    unittest.main()
