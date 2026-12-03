import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from collective_lab import exploratory_v16 as study, pilot_v16 as pilot
from collective_lab.exploratory_analysis_v16 import analyze
from collective_lab.precision_v16 import CELLS
from collective_lab.protocol_v16 import ComputePlanV16
from tests import test_pilot_v16 as fixtures


class ExploratoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.PilotLaunchTests.setUpClass()
        cls.cases = {}
        originals = list(fixtures.PilotLaunchTests.cases.values())
        for i in range(36):
            case = originals[i % 9]
            cls.cases[70000+i] = replace(case, causal_task=replace(case.causal_task, task_id=f"fixture-exploratory-{i}"))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        root_patch = patch.object(pilot, "ROOT", self.root); root_patch.start(); self.addCleanup(root_patch.stop)
        generator = patch.object(study, "generate_causal_case_v16", side_effect=lambda seed, *a, **kw: self.cases[seed])
        generator.start(); self.addCleanup(generator.stop)
        self.private, self.public = self.root/"key.pem", self.root/"key.pub"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(self.private)], check=True, capture_output=True)
        subprocess.run(["openssl", "pkey", "-in", str(self.private), "-pubout", "-out", str(self.public)], check=True, capture_output=True)
        (self.root/"source.py").write_text("frozen")
        tasks = []
        for i in range(36):
            case = self.cases[70000+i]
            kind, band = CELLS[i % 9]
            reasoning, acquisition = study.schedule(i)
            tasks.append({"task_index": i, "task_id": case.task.task_id, "layout_seed": 70000+i,
                "world_seed": 80000+i, "task_class": kind, "difficulty": band,
                "task_fingerprint": case.causal_task.fingerprint(), "packet_ids": list(case.packet_ids),
                "acquisition_budget": case.acquisition_budget, "reasoning_order": reasoning, "acquisition_order": acquisition})
        self.payload = {**fixtures.plan_fixture(), "schema": "v16-exploratory-36-release-v1",
            "execution_authorized": True, "split": "exploratory_development", "task_count": 36,
            "tasks_per_cell": 4, "ceiling_usd": "10", "max_requests": 1188, "require_provider_key_cap": False,
            "confirmatory_claims_allowed": False, "automatic_promotion": False, "evaluation_seed_generation_allowed": False,
            "compute_plan": ComputePlanV16().mapping(), "tasks": tasks, "ledger_path": "run.jsonl", "timeout_seconds": 300,
            "public_key_sha256": pilot._sha256_file(self.public), "source_sha256": {"source.py": pilot._sha256_file(self.root/"source.py")}}
        for stem in ("design", "seed", "audit", "analysis"):
            path = self.root/f"{stem}.json"; path.write_text('{}')
            self.payload[stem+"_path"] = path.name; self.payload[stem+"_sha256"] = pilot._sha256_file(path)
        self.release = self.root/"release.json"
        pilot.write_signed(self.release, self.payload, self.private)
        self.transport = fixtures.FakeTransport()

    def launch(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return study.launch(self.release, self.public, transport_factory=lambda *_: self.transport)

    def test_full_216_condition_mock_continues_semantic_failure_and_rescores(self):
        original = self.transport.request
        def fail_one(path, payload=None):
            response = original(path, payload)
            if path == "chat/completions" and len(self.transport.posts) == 1:
                response["choices"][0]["message"]["content"] = "not-json"
            return response
        self.transport.request = fail_one
        result = self.launch()
        self.assertTrue(result["complete"])
        self.assertEqual(result["conditions"], 216)
        self.assertEqual(result["requests"], 828)
        summary = analyze(self.release, self.public)
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["confirmed_cost_usd"], "0.828")
        self.assertEqual(sum(r["ineligible"] for r in summary["conditions"].values()), 1)
        self.assertEqual(summary["primary_exploratory_interval"]["n"], 36)
        self.assertTrue(self.launch()["already_complete"])
        self.assertEqual(len(self.transport.posts), 828)

    def test_timeout_is_not_retried_and_partial_analysis_has_no_interval(self):
        self.transport.fail = True
        with self.assertRaises(TimeoutError): self.launch()
        self.transport.fail = False
        with self.assertRaisesRegex(pilot.PilotStop, "UNRESOLVED_CHARGE"): self.launch()
        summary = analyze(self.release, self.public)
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["unresolved_requests"], 1)
        self.assertIsNone(summary["primary_exploratory_interval"])
        self.assertEqual(len(self.transport.posts), 1)

    def test_source_or_bound_input_change_prevents_contact(self):
        (self.root/"source.py").write_text("changed")
        with self.assertRaisesRegex(pilot.PilotStop, "SOURCE_CHANGED"): self.launch()
        (self.root/"source.py").write_text("frozen")
        (self.root/"audit.json").write_text("changed")
        with self.assertRaisesRegex(pilot.PilotStop, "BOUND_INPUT_CHANGED"): self.launch()
        self.assertEqual(self.transport.posts, [])

    def test_fingerprint_and_signature_changes_prevent_contact(self):
        with patch.object(study, "generate_causal_case_v16", return_value=self.cases[70001]):
            with self.assertRaisesRegex(pilot.PilotStop, "TASK_FINGERPRINT_CHANGED"): self.launch()
        Path(str(self.release)+".sig").write_bytes(b"invalid")
        with self.assertRaises(subprocess.CalledProcessError): self.launch()
        self.assertEqual(self.transport.posts, [])

    def test_cap_allocation_identity_and_authority_guards(self):
        for changes in ({"ceiling_usd": "11"}, {"execution_authorized": False}, {"confirmatory_claims_allowed": True},
                        {"evaluation_seed_generation_allowed": True}, {"max_requests": 1200}, {"tasks": self.payload["tasks"][:-1]}):
            with self.assertRaises(pilot.PilotStop): study.validate_release({**self.payload, **changes})
        bad = json.loads(json.dumps(self.payload)); bad["tasks"][1]["task_id"] = bad["tasks"][0]["task_id"]
        with self.assertRaises(pilot.PilotStop): study.validate_release(bad)

    def test_source_checked_wallet_refuses_over_ten_before_post(self):
        with pilot.DurableLedger(self.root/"budget.jsonl") as ledger:
            wallet = pilot.Wallet(ledger, ceiling_usd=10, max_requests=1188)
            wallet.settle(wallet.reserve('9.99'), '9.99', 'previous')
            client = study.LocalCapClient(self.transport, wallet, self.payload, source_check=lambda: None)
            self.transport.remaining = 100
            with self.assertRaises(pilot.PilotStop): client.complete([{"role":"user", "content":"test"}])
            self.assertEqual(self.transport.posts, [])

    def test_seed_domain_and_order_balance(self):
        seeds = [study.derive("fixed-master", d, i) for d in ("layout", "world") for i in range(36)]
        self.assertEqual(len(set(seeds)), 72)
        self.assertEqual(study.derive("fixed-master", "world", 2), study.derive("fixed-master", "world", 2))
        for cell in range(9):
            orders = [study.schedule(cell+9*r) for r in range(4)]
            self.assertEqual(len({tuple(x[0]) for x in orders}), 4)
            self.assertEqual(sum(x[1][0] == "acquisition_single" for x in orders), 2)


if __name__ == "__main__":
    unittest.main()
