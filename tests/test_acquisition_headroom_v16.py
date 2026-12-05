import unittest

from collective_lab.acquisition_headroom_v16 import next_route_bundle, posterior_gap, replay_route


class AcquisitionHeadroomTests(unittest.TestCase):
    def setUp(self):
        self.task = {"evidence_catalogue": [
            {"evidence_id": "R", "cost": 1, "description": "Routing check selecting the active branch"},
            {"evidence_id": "A", "cost": 3, "description": "Branch A probe: Independent diagnostic channel"},
            {"evidence_id": "B", "cost": 3, "description": "Branch B probe: Independent diagnostic channel"},
            {"evidence_id": "D", "cost": 1, "description": "Ancillary distractor"}]}

    def test_router_is_bought_before_branch_and_inactive_is_never_revealed(self):
        revealed = []
        def reveal(eid):
            revealed.append(eid)
            return {"R": "branch B is active", "B": "observation"}[eid]
        result = replay_route(self.task, reveal, 4)
        self.assertEqual(revealed, ["R", "B"])
        self.assertEqual(result["spent"], 4)
        self.assertEqual(next_route_bundle(self.task, result["packet"]), [])

    def test_denied_bundle_reveals_no_outcomes_and_does_not_split(self):
        revealed = []
        def reveal(eid):
            revealed.append(eid)
            return "branch A is active"
        with self.assertRaisesRegex(ValueError, "COMPLETE_ROUTE_EXCEEDS_BUDGET"):
            replay_route(self.task, reveal, 3)
        self.assertEqual(revealed, ["R"])

    def test_catalogue_order_does_not_change_route(self):
        before = next_route_bundle(self.task, {"R": "branch A is active"})
        self.task["evidence_catalogue"].reverse()
        self.assertEqual(before, next_route_bundle(self.task, {"R": "branch A is active"}))

    def test_gap_uses_entire_posterior_not_just_top_label(self):
        self.assertAlmostEqual(posterior_gap({"a": .7, "b": .3}, {"a": .6, "b": .4}), .02)
        with self.assertRaisesRegex(ValueError, "CANDIDATE_MISMATCH"):
            posterior_gap({"a": 1}, {"b": 1})


if __name__ == "__main__":
    unittest.main()
