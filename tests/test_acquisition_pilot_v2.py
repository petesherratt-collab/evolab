import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collective_lab import acquisition_pilot_v2 as pilot
from collective_lab.pilot_v16 import PilotStop, _sha256_file, within_root


class FakeTransport:
    def __init__(self):
        self.posts = []
        self.cost = ".001"
        self.timeout = False
        self.invalid = False
        self.price = ".000002"

    def request(self, path, payload=None):
        if path == "credits":
            return {"data": {"total_credits": 10, "total_usage": 0}}
        if path == "key":
            return {"data": {"limit_remaining": None}}
        if path.endswith("endpoints"):
            return {"data": {"endpoints": [{"tag": "openai", "pricing": {
                "prompt": self.price, "completion": ".00001", "input_cache_write": ".0000025"}}]}}
        assert path == "chat/completions"
        self.posts.append(payload)
        if self.timeout:
            raise TimeoutError("OFFLINE_TIMEOUT")
        public = json.loads(payload["messages"][1]["content"])
        affordable = [e for e in public["task"]["items"] if e["id"] not in public["observations"]
                      and e["cost"] <= public["wallet"]["remaining"]]
        affordable.sort(key=lambda e: (e["cost"], e["id"]))
        value = {"action": "buy" if affordable else "finish", "items": [affordable[0]["id"]] if affordable else [], "reason": "Offline fixture."}
        if self.invalid:
            value["items"] = ["unknown"]
        return {"id": f"offline-{len(self.posts)}", "model": payload["model"], "provider": "OpenAI",
                "usage": {"cost": self.cost, "prompt_tokens": 100, "completion_tokens": 100, "total_tokens": 200},
                "choices": [{"message": {"role": "assistant", "content": json.dumps(value)}, "finish_reason": "stop"}]}


class AcquisitionPilotTests(unittest.TestCase):
    def setUp(self):
        root = within_root(".")
        self.temp = tempfile.TemporaryDirectory(dir=root, prefix=".pilot-v2-test-")
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        release = folder/"release.json"
        release.write_text("offline test release")
        self.patch = patch.object(pilot, "RELEASE", str(release.relative_to(root)))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        source = "collective_lab/acquisition_pilot_v2.py"
        self.plan = {**pilot.controls(), "execution_authorized": True, "tasks": pilot.cases("unit-test-only"),
                     "schedule": pilot.schedule(), "ledger_path": str((folder/"ledger.jsonl").relative_to(root)),
                     "source_sha256": {source: _sha256_file(within_root(source))}}
        self.transport = FakeTransport()

    def run_mock(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return pilot.run(self.plan, transport_factory=lambda *_: self.transport)

    def test_complete_mock_campaign_replays_and_completed_run_cannot_spend_again(self):
        result = self.run_mock()
        self.assertTrue(result["complete"])
        audit = pilot.analyze(self.plan)
        self.assertTrue(audit["complete"])
        self.assertEqual(audit["completed_episodes"], 12)
        self.assertEqual(audit["unresolved_requests"], 0)
        count = len(self.transport.posts)
        self.assertTrue(self.run_mock()["already_complete"])
        self.assertEqual(len(self.transport.posts), count)

    def test_one_dollar_budget_stops_before_another_charge_and_no_automatic_resume(self):
        self.transport.cost = ".03"
        result = self.run_mock()
        self.assertFalse(result["complete"])
        # The inherited uncapped-key adapter also checks the remaining local cap
        # before Wallet.reserve, using its historical provider-budget stop label.
        self.assertIn(result["reason"], ("PILOT_BUDGET_EXHAUSTED", "PROVIDER_KEY_BUDGET_INSUFFICIENT"))
        audit = pilot.analyze(self.plan)
        self.assertLessEqual(float(audit["confirmed_cost_usd"]), 1)
        self.assertEqual(audit["unresolved_requests"], 0)
        count = len(self.transport.posts)
        with self.assertRaisesRegex(PilotStop, "INTERRUPTED_RUN"):
            self.run_mock()
        self.assertEqual(len(self.transport.posts), count)

    def test_timeout_retains_reservation_and_blocks_retry(self):
        self.transport.timeout = True
        result = self.run_mock()
        self.assertFalse(result["complete"])
        audit = pilot.analyze(self.plan)
        self.assertEqual(audit["unresolved_requests"], 1)
        with self.assertRaisesRegex(PilotStop, "UNRESOLVED_CHARGE"):
            self.run_mock()
        self.assertEqual(len(self.transport.posts), 1)

    def test_invalid_responses_are_scored_failures_not_retried_or_dropped(self):
        self.transport.invalid = True
        self.run_mock()
        audit = pilot.analyze(self.plan)
        self.assertTrue(audit["complete"])
        self.assertEqual(len(self.transport.posts), 12)
        self.assertTrue(all(r["result"]["loss"] == 2 for r in audit["episode_table"]))

    def test_price_change_and_source_change_prevent_model_calls(self):
        self.transport.price = ".000003"
        self.assertEqual(self.run_mock()["reason"], "PROVIDER_PRICE_INCREASE")
        self.assertEqual(self.transport.posts, [])
        self.plan["source_sha256"]["collective_lab/acquisition_pilot_v2.py"] = "bad"
        with self.assertRaisesRegex(PilotStop, "SOURCE_CHANGED"):
            self.run_mock()

    def test_unapproved_or_raised_cap_cannot_run(self):
        for changes in ({"execution_authorized": False}, {"ceiling_usd": "2"}):
            with self.subTest(changes=changes), self.assertRaisesRegex(PilotStop, "PAID_EXECUTION_NOT_AUTHORIZED"):
                pilot.run({**self.plan, **changes}, transport_factory=lambda *_: self.transport)
        self.assertEqual(self.transport.posts, [])

    def test_sampling_reproduces_and_private_labels_never_enter_model_payload(self):
        self.assertEqual(self.plan["tasks"], pilot.cases("unit-test-only"))
        for task in self.plan["tasks"]:
            for arm in ("single", "team"):
                public = json.loads(pilot.request(task, arm, (), [], 0, 0)["messages"][1]["content"])
                self.assertEqual(public["task"], task["spec"])
                for key in ("regime", "outcomes", "development_world_seed", "selected_world_index"):
                    self.assertNotIn(key, public)
                    self.assertNotIn(key, public["task"])
                self.assertEqual(public["observations"], {})

    def test_over_budget_and_duplicate_keys_are_rejected_before_reveal(self):
        task = self.plan["tasks"][0]
        value = {"action": "buy", "items": ["D3"], "reason": "too expensive"}
        with self.assertRaisesRegex(ValueError, "OVER_BUDGET"):
            pilot.decision(json.dumps(value), task["spec"], (), 4)
        with self.assertRaisesRegex(ValueError, "INVALID_JSON"):
            pilot.decision('{"action":"finish","action":"buy","items":[],"reason":"x"}', task["spec"], (), 4)
        value["items"] = ["D0"]
        _, new = pilot.decision(json.dumps(value), task["spec"], ((0, 0),), 0)
        self.assertEqual(new, ())


if __name__ == "__main__":
    unittest.main()
