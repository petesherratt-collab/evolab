from collections import Counter
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collective_lab import acquisition_repair_v16 as repair, pilot_v16 as pilot
from tests.test_pilot_v16 import FakeTransport, plan_fixture


class RepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(pilot.within_root(repair.FIXTURES).read_text())["fixtures"]

    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patcher = patch.object(pilot, "ROOT", self.root); patcher.start(); self.addCleanup(patcher.stop)
        (self.root/"source.py").write_text("frozen")
        release = self.root/repair.RELEASE
        release.parent.mkdir(parents=True)
        release.write_text("{}")
        self.plan = {**plan_fixture(), "ceiling_usd": "2", "max_requests": 96,
                     "timeout_seconds": 30, "ledger_path": "run.jsonl",
                     "source_sha256": {"source.py": pilot._sha256_file(self.root/"source.py")},
                     "schedule": repair.schedule(self.fixtures)}
        self.transport = FakeTransport()

    def run_campaign(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return repair.run(self.plan, self.fixtures, transport_factory=lambda *_: self.transport)

    def test_all_96_calls_accounted_and_analyzed_without_labels_in_requests(self):
        result = self.run_campaign()
        self.assertEqual(result["confirmed_cost_usd"], "0.096")
        analysis = repair.analyze(self.plan, self.fixtures)
        self.assertTrue(analysis["complete"])
        self.assertEqual(len(analysis["episode_table"]), 24)
        self.assertEqual(len(analysis["task_contrasts"]), 12)
        self.assertEqual(analysis["unresolved_requests"], 0)
        self.assertTrue(self.run_campaign()["already_complete"])
        self.assertEqual(len(self.transport.posts), 96)
        for payload in self.transport.posts:
            public = json.loads(payload["messages"][1]["content"])
            self.assertEqual(set(public), {"task", "evidence_packet", "perspective_charter", "history", "instruction"})
            self.assertNotIn("audit_only_labels", public)

    def test_order_balanced_and_deterministic(self):
        rows = repair.schedule(self.fixtures)
        self.assertEqual(rows, repair.schedule(deepcopy(self.fixtures)))
        self.assertEqual(Counter(r["variant"] for r in rows), dict.fromkeys("ABCD", 24))
        self.assertEqual(Counter(rows[i]["variant"] for i in range(0, 96, 8)), dict.fromkeys("ABCD", 3))
        for i in range(0, 96, 8):
            self.assertEqual(len({r["task_index"] for r in rows[i:i+8]}), 1)
            self.assertTrue(all(rows[j]["condition"] != rows[j+1]["condition"] for j in range(i,i+7)))

    def test_timeout_halts_and_cannot_automatically_retry(self):
        self.transport.fail = True
        with self.assertRaises(TimeoutError): self.run_campaign()
        self.transport.fail = False
        with self.assertRaisesRegex(pilot.PilotStop, "UNRESOLVED_CHARGE"): self.run_campaign()
        self.assertEqual(len(self.transport.posts), 1)
        result = repair.analyze(self.plan, self.fixtures)
        self.assertFalse(result["complete"])
        self.assertEqual(result["unresolved_requests"], 1)

    def test_budget_stops_before_model_call(self):
        self.plan["ceiling_usd"] = ".001"
        with self.assertRaisesRegex(pilot.PilotStop, "BUDGET_EXHAUSTED"): self.run_campaign()
        self.assertEqual(len(self.transport.posts), 0)

    def test_truncation_retained_as_worst_loss_without_exclusion(self):
        original = self.transport.request
        def wrapped(path, payload=None):
            response = original(path, payload)
            if path == "chat/completions" and len(self.transport.posts) == 1:
                response["choices"][0]["finish_reason"] = "length"
            return response
        self.transport.request = wrapped
        self.run_campaign()
        result = repair.analyze(self.plan, self.fixtures)
        self.assertTrue(result["complete"])
        self.assertEqual(sum(x["invalid"] for x in result["variants"].values()), 1)
        invalid = [v for r in result["episode_table"] for v in r["variants"].values() if not v["valid"]]
        self.assertEqual(invalid[0]["loss"], 2)

    def test_provider_change_is_recorded_and_stops(self):
        original = self.transport.request
        def wrapped(path, payload=None):
            response = original(path, payload)
            if path == "chat/completions": response["provider"] = "Other"
            return response
        self.transport.request = wrapped
        with self.assertRaisesRegex(pilot.PilotStop, "PROVIDER_IDENTITY_CHANGED"): self.run_campaign()
        self.assertEqual(len(self.transport.posts), 1)
        with self.assertRaisesRegex(pilot.PilotStop, "INTERRUPTED_RUN"): self.run_campaign()

    def test_source_change_prevents_request(self):
        (self.root/"source.py").write_text("changed")
        with self.assertRaisesRegex(pilot.PilotStop, "SOURCE_CHANGED"): self.run_campaign()
        self.assertEqual(len(self.transport.posts), 0)


if __name__ == "__main__":
    unittest.main()
