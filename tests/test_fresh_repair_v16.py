from collections import Counter
import contextlib
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collective_lab import fresh_repair_v16 as fresh, pilot_v16 as pilot
from collective_lab.causal_generator_v16 import generate_causal_case_v16
from tests.test_pilot_v16 import FakeTransport, plan_fixture


class FreshRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = generate_causal_case_v16(4300,"additive","easy",world_seed=54300)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patcher = patch.object(pilot,"ROOT",self.root); patcher.start(); self.addCleanup(patcher.stop)
        (self.root/"source.py").write_text("frozen")
        permission = self.root/fresh.PERMISSION
        permission.parent.mkdir(parents=True); permission.write_text("{}")
        specs = fresh.allocation("unit-test-only-not-study-seeds")
        # Orchestration fixtures use one small causal world table under distinct IDs;
        # real stratification/generation is checked separately below.
        self.cases = [replace(self.base,causal_task=replace(self.base.causal_task,task_id=f"fixture-{i}")) for i in range(36)]
        schedule = [{"task_index":i,"condition":c,"variants":list(fresh.VARIANTS)}
                    for i in range(36) for c in ("acquisition_single","acquisition_collective")]
        self.plan = {**plan_fixture(),"ceiling_usd":"5","execution_authorized":True,"timeout_seconds":30,
            "source_sha256":{"source.py":pilot._sha256_file(self.root/"source.py")},"ledger_path":"run.jsonl",
            "schedule":schedule,"tasks":specs}
        self.transport = FakeTransport()

    def run_campaign(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return fresh.run(self.plan,self.cases,transport_factory=lambda *_:self.transport)

    def test_allocation_has_nine_balanced_cells_and_all_twelve_trap_strata(self):
        rows = fresh.allocation("offline-allocation-test")
        self.assertEqual(rows,fresh.allocation("offline-allocation-test"))
        self.assertEqual(Counter((r["task_class"],r["difficulty"]) for r in rows),dict.fromkeys(fresh.CELLS,4))
        self.assertEqual(len({r[k] for r in rows for k in ("layout_seed","world_seed")}),72)
        traps = [r for r in rows if r["stratum"] is not None]
        self.assertEqual(len({(r["difficulty"],*r["stratum"].values()) for r in traps}),12)

    def test_conditional_worlds_reproduce_and_preserve_population_and_public_decoder(self):
        for inverted in (False,True):
            for stale in (False,True):
                spec = {"layout_seed":4301,"world_seed":54301,"task_class":"coordination_trap","difficulty":"easy",
                        "stratum":{"calibration_inverted":inverted,"source_stale":stale}}
                case = fresh.generate(spec)
                self.assertEqual(case.causal_task.fingerprint(),fresh.generate(spec).causal_task.fingerprint())
                self.assertTrue(all(fresh.audit_selected(case,spec).values()))

    def test_full_mock_run_replays_72_histories_and_scores_216_finals(self):
        result = self.run_campaign()
        self.assertEqual(result["requests"],288)
        self.assertEqual(result["confirmed_cost_usd"],"0.288")
        analyzed = fresh.analyze(self.plan,self.cases)
        self.assertTrue(analyzed["complete"])
        self.assertEqual(analyzed["information_sufficient_episodes"],0)
        self.assertEqual(analyzed["analysis"]["primary_interval"]["n"],36)
        self.assertGreater(analyzed["analysis"]["primary_interval"]["interval"][1],0)
        self.assertEqual(analyzed["variants"]["C"]["oracle_matches"],72)
        self.assertTrue(self.run_campaign()["already_complete"])
        for i in range(0,288,4):
            calls = self.transport.posts[i+1:i+4]
            payloads = [json.loads(x["messages"][1]["content"]) for x in calls]
            self.assertEqual(payloads[0]["evidence_packet"],payloads[1]["evidence_packet"])
            self.assertEqual(payloads[1]["evidence_packet"],payloads[2]["evidence_packet"])
            self.assertEqual(payloads[0]["history"],payloads[1]["history"])
            self.assertEqual(payloads[2]["history"],[])
            for payload in payloads:
                self.assertEqual(set(payload),{"task","evidence_packet","perspective_charter","history","instruction"})

    def test_truncated_final_kept_and_all_calls_finish(self):
        original = self.transport.request
        def wrapped(path,payload=None):
            result = original(path,payload)
            if path == "chat/completions" and len(self.transport.posts) == 2:
                result["choices"][0]["finish_reason"] = "length"
            return result
        self.transport.request = wrapped
        self.run_campaign()
        result = fresh.analyze(self.plan,self.cases)
        self.assertTrue(result["complete"])
        self.assertEqual(result["variants"]["A"]["invalid"],1)
        self.assertEqual(result["episode_table"][0]["variants"]["A"]["loss"],2.)
        self.assertAlmostEqual(result["analysis"]["primary_interval"]["estimate"],1/36)

    def test_missing_approval_prevents_transport(self):
        self.plan["execution_authorized"] = False
        with self.assertRaisesRegex(pilot.PilotStop,"PAID_EXECUTION_NOT_AUTHORIZED"): self.run_campaign()
        self.assertEqual(self.transport.posts,[])

    def test_provider_budget_and_source_fail_before_paid_request(self):
        self.transport.remaining = ".0001"
        with self.assertRaisesRegex(pilot.PilotStop,"PROVIDER_KEY_BUDGET_INSUFFICIENT"): self.run_campaign()
        self.assertEqual(self.transport.posts,[])

    def test_source_change_stops_before_request(self):
        (self.root/"source.py").write_text("changed")
        with self.assertRaisesRegex(pilot.PilotStop,"SOURCE_CHANGED"): self.run_campaign()
        self.assertEqual(self.transport.posts,[])

    def test_local_five_dollar_ceiling_stops_without_retry(self):
        self.transport.cost = ".02"
        with self.assertRaisesRegex(pilot.PilotStop,"PILOT_BUDGET_EXHAUSTED"): self.run_campaign()
        result = fresh.analyze(self.plan,self.cases)
        self.assertFalse(result["complete"])
        self.assertEqual(result["unresolved_requests"],0)
        self.assertLessEqual(float(result["confirmed_cost_usd"]),5)
        paid = len(self.transport.posts)
        self.assertLess(paid,288)
        with self.assertRaisesRegex(pilot.PilotStop,"INTERRUPTED_RUN"): self.run_campaign()
        self.assertEqual(len(self.transport.posts),paid)

    def test_timeout_leaves_reservation_and_no_automatic_retry(self):
        self.transport.fail = True
        with self.assertRaises(TimeoutError): self.run_campaign()
        self.transport.fail = False
        with self.assertRaisesRegex(pilot.PilotStop,"UNRESOLVED_CHARGE"): self.run_campaign()
        self.assertEqual(len(self.transport.posts),1)
        result = fresh.analyze(self.plan,self.cases)
        self.assertFalse(result["complete"])
        self.assertEqual(result["unresolved_requests"],1)


if __name__ == "__main__": unittest.main()
