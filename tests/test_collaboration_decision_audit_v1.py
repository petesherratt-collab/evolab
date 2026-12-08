from copy import deepcopy
import unittest

from collective_lab.acquisition_revision_v2 import specification
from collective_lab.collaboration_decision_audit_v1 import ActionValue, proposal_views


def proposal(items):
    return {"action": "buy" if items else "finish", "items": items, "reason": "Test fixture, not a model output."}


class CollaborationDecisionAuditTests(unittest.TestCase):
    def test_optimum_matches_frozen_planner_across_all_development_cells(self):
        for family in ("direct", "complementary", "source_check"):
            for profile in range(4):
                for wallet in (3, 4, 6):
                    with self.subTest(family=family, profile=profile, wallet=wallet):
                        scorer = ActionValue(specification(family, profile), wallet)
                        reference = scorer.planner.evaluate(wallet, "public_optimal")
                        gap, spend = scorer.best(())
                        self.assertAlmostEqual(gap, reference["gap"])
                        self.assertAlmostEqual(spend, reference["evidence_spend"])

    def test_equal_quality_can_have_different_contingent_cost(self):
        score = ActionValue(specification("direct", 0), 4)
        adaptive = score.score(proposal(["D2"]))
        bundled = score.score(proposal(["D0", "D2"]))
        self.assertAlmostEqual(adaptive["decision_regret"], 0)
        self.assertAlmostEqual(bundled["decision_regret"], 0)
        self.assertAlmostEqual(adaptive["expected_total_spend"], 3.4)
        self.assertAlmostEqual(bundled["excess_spend_at_equal_quality"], .6)

    def test_quality_regret_requires_reserving_money_for_later_pair(self):
        score = ActionValue(specification("complementary", 2), 6)
        self.assertAlmostEqual(score.score(proposal(["P2R", "P2T"]))["decision_regret"], 0)
        inferior = score.score(proposal(["P1R", "P1T"]))
        self.assertGreater(inferior["decision_regret"], .1)
        self.assertIsNone(inferior["excess_spend_at_equal_quality"])

    def test_finish_is_valid_and_not_silently_replaced_with_a_purchase(self):
        result = ActionValue(specification("direct", 0), 6).score(proposal([]))
        self.assertTrue(result["valid"])
        self.assertAlmostEqual(result["decision_regret"], .45)
        self.assertEqual(result["expected_total_spend"], 0)

    def test_invalid_and_over_budget_proposals_have_failure_penalty(self):
        score = ActionValue(specification("direct", 0), 4)
        for value in (proposal(["D3"]), proposal(["unknown"]), {"action": "buy"}):
            with self.subTest(value=value):
                result = score.score(value)
                self.assertFalse(result["valid"])
                self.assertEqual(result["decision_regret"], 2)

    def test_preobserved_states_are_conditioned_on_public_evidence(self):
        score = ActionValue(specification("direct", 0), 4)
        resolved = score.score(proposal([]), ((2, 2),))
        self.assertAlmostEqual(resolved["decision_regret"], 0)
        self.assertAlmostEqual(resolved["optimal_expected_spend"], 3)
        self.assertFalse(score.score(proposal(["D2"]), ((2, 2),))["valid"])

    def test_peer_visibility_and_order_use_the_same_unmodified_proposals(self):
        a, b = proposal(["D2"]), proposal(["D0", "D2"])
        original = deepcopy((a, b))
        views = proposal_views(a, b, 1, [1, 0])
        self.assertEqual(views["one_proposal_review"], [b])
        self.assertEqual(views["two_proposal_review"], [b, a])
        views["two_proposal_review"][0]["reason"] = "changed peer copy"
        self.assertEqual(views["one_proposal_review"], [b])
        views["two_proposal_review"][1]["reason"] = "changed copy"
        self.assertEqual((a, b), original)

    def test_identical_proposals_are_preserved_without_forced_disagreement(self):
        a = proposal(["D2"])
        views = proposal_views(a, a, 0, [0, 1])
        self.assertEqual(views["two_proposal_review"], [a, a])
        for visible, order in ((True, [0, 1]), (0, [1, 1]), (0, [False, True])):
            with self.assertRaises(ValueError):
                proposal_views(a, a, visible, order)


if __name__ == "__main__":
    unittest.main()
