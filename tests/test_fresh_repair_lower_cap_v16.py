import contextlib
import inspect
import io
import unittest

from collective_lab import fresh_repair_v16 as fresh, fresh_repair_lower_cap_v16 as lower
from collective_lab.pilot_v16 import PilotStop
from tests import test_fresh_repair_v16 as original


class LowerCapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original.FreshRepairTests.setUpClass()

    def setUp(self):
        self.fixture = original.FreshRepairTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.plan["ceiling_usd"] = "4"

    def run_campaign(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return lower.run(self.fixture.plan, self.fixture.cases,
                             transport_factory=lambda *_: self.fixture.transport)

    def test_frozen_execution_logic_has_only_the_cap_change(self):
        self.assertEqual(inspect.getsource(lower.run), inspect.getsource(fresh.run).replace("== 5", "== 4", 1))

    def test_full_mock_study_replays_with_unchanged_analyzer(self):
        result = self.run_campaign()
        self.assertEqual(result["requests"], 288)
        analyzed = fresh.analyze(self.fixture.plan, self.fixture.cases)
        self.assertTrue(analyzed["complete"])
        self.assertEqual(analyzed["analysis"]["primary_interval"]["n"], 36)
        self.assertEqual(analyzed["completed_finals"], 216)

    def test_four_dollar_wallet_stops_without_retry(self):
        self.fixture.transport.cost = ".02"
        with self.assertRaisesRegex(PilotStop, "PILOT_BUDGET_EXHAUSTED"):
            self.run_campaign()
        result = fresh.analyze(self.fixture.plan, self.fixture.cases)
        self.assertFalse(result["complete"])
        self.assertLessEqual(float(result["confirmed_cost_usd"]), 4)
        self.assertEqual(result["unresolved_requests"], 0)
        paid = len(self.fixture.transport.posts)
        with self.assertRaisesRegex(PilotStop, "INTERRUPTED_RUN"):
            self.run_campaign()
        self.assertEqual(len(self.fixture.transport.posts), paid)

    def test_five_dollar_and_unapproved_plans_cannot_execute(self):
        self.fixture.plan["ceiling_usd"] = "5"
        with self.assertRaisesRegex(PilotStop, "PAID_EXECUTION_NOT_AUTHORIZED"):
            self.run_campaign()
        self.fixture.plan.update(ceiling_usd="4", execution_authorized=False)
        with self.assertRaisesRegex(PilotStop, "PAID_EXECUTION_NOT_AUTHORIZED"):
            self.run_campaign()
        self.assertEqual(self.fixture.transport.posts, [])


if __name__ == "__main__": unittest.main()
