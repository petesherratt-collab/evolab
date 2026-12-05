from copy import deepcopy
import unittest

from collective_lab.acquisition_revision_v2 import PublicPlanner, specification


class AcquisitionRevisionTests(unittest.TestCase):
    def test_public_prior_full_route_and_residual_uncertainty(self):
        planner = PublicPlanner(specification("direct", 0))
        q, gap = planner.belief(())
        for value in q:
            self.assertAlmostEqual(value, .2)
        self.assertAlmostEqual(gap, .45)
        q, gap = planner.belief(((3, 2),))
        self.assertAlmostEqual(q[2], .8)
        self.assertAlmostEqual(sum(q), 1)
        self.assertAlmostEqual(gap, 0)
        planner.check_full_model()

    def test_complementary_members_have_no_marginal_information(self):
        planner = PublicPlanner(specification("complementary", 0))
        for i, modulus in enumerate((2, 2, 3, 3, 5, 5)):
            for value in range(modulus):
                self.assertAlmostEqual(planner.belief(((i, value),))[1], .45)
        joint_gap = sum(p*planner.belief(state)[1] for state, p in planner.transitions((), (2, 3)))
        self.assertAlmostEqual(joint_gap, .225)
        self.assertAlmostEqual(planner.belief(((4, 3), (5, 0)))[0][2], .8)

    def test_stale_cache_does_not_identify_fault_and_calibration_decodes_raw(self):
        planner = PublicPlanner(specification("source_check", 0))
        q, gap = planner.belief(((0, 2), (1, 0)))
        self.assertAlmostEqual(gap, .45)
        self.assertAlmostEqual(planner.belief(((0, 2), (1, 1)))[0][2], .8)
        self.assertAlmostEqual(planner.belief(((2, 0), (3, 1)))[0][4], .8)
        for value in q:
            self.assertAlmostEqual(value, .2)

    def test_exact_planner_can_plan_through_zero_marginal_actions(self):
        planner = PublicPlanner(specification("complementary", 0))
        result = planner.evaluate(6, "public_optimal")
        self.assertAlmostEqual(result["gap"], 0)
        self.assertAlmostEqual(result["sufficient_probability"], 1)
        self.assertLessEqual(result["evidence_spend"], 6+1e-10)

    def test_reference_route_is_not_assumed_minimum_cost(self):
        planner = PublicPlanner(specification("direct", 0))
        result = planner.evaluate(6, "public_optimal")
        self.assertAlmostEqual(result["gap"], 0)
        self.assertAlmostEqual(result["evidence_spend"], 4.6)

    def test_atomic_affordability_no_double_charging_or_input_mutation(self):
        spec = specification("complementary", 0)
        before = deepcopy(spec)
        planner = PublicPlanner(spec)
        self.assertEqual(planner.choices((), 1, "random_bundle"), [])
        self.assertEqual(planner.choices(((0, 0),), 1, "random_bundle"), [(1,)])
        with self.assertRaisesRegex(ValueError, "INVALID_ATOMIC_BUNDLE"):
            planner.transitions(((0, 0),), (0, 1))
        self.assertAlmostEqual(planner.evaluate(0, "public_optimal")["gap"], .45)
        self.assertEqual(spec, before)

    def test_public_freshness_prior_changes_cache_value(self):
        low, high = PublicPlanner(specification("source_check", 0)), PublicPlanner(specification("source_check", 2))
        self.assertGreater(low.belief(((0, 0),))[1], high.belief(((0, 0),))[1])

    def test_bundle_aware_heuristic_does_not_treat_pairs_as_useless(self):
        result = PublicPlanner(specification("complementary", 0)).evaluate(3, "gain_per_cost")
        self.assertLess(result["gap"], .45)


if __name__ == "__main__":
    unittest.main()
