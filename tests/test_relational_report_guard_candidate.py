from copy import deepcopy
import json
from pathlib import Path
import unittest

from collective_lab.relational_report_guard_candidate import public_calculation, verify_and_build


class RelationalReportGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.fixture = json.loads((root/"collective_runs/CAUSAL_V16_FRESH_REPAIR_20261204_OUTPUT_REGRESSION.json").read_text())
        cls.public = json.loads(cls.fixture["public_request"]["messages"][1]["content"])

    def setUp(self):
        self.task = deepcopy(self.public["task"])
        self.packet = deepcopy(self.public["evidence_packet"])
        self.certificate = {"observed_regime":"controller_timing_fault", "pairs":[
            {"pair":1,"reference_id":"E14","trace_id":"E07","xor":1,
             "compatible_candidates":["controller_timing_fault","none_of_the_above"]},
            {"pair":2,"reference_id":"E02","trace_id":"E19","xor":0,
             "compatible_candidates":["circulation_loss","controller_timing_fault","sensor_bias"]}]}

    def test_public_pair_calculation_and_single_source_report_match_regression_target(self):
        report = verify_and_build(self.task,self.packet,self.certificate)
        expected = self.fixture["audit_only_labels"]["expected_posterior"]
        self.assertEqual(report["diagnosis"],"controller_timing_fault")
        for c,p in expected.items(): self.assertAlmostEqual(report["probabilities"][c],p,places=12)
        self.assertEqual(set(report["cited_evidence"]),{"E02","E07","E14","E19"})
        self.assertIn("Intersection: {controller_timing_fault}",report["rationale"])

    def test_historical_wrong_structured_regime_is_rejected_not_repaired(self):
        self.certificate["observed_regime"] = self.fixture["audit_only_labels"]["observed_results"]["C"]["report"]["diagnosis"]
        with self.assertRaisesRegex(ValueError,"REGIME_CONTRADICTS_VERIFIED_SETS"):
            verify_and_build(self.task,self.packet,self.certificate)

    def test_false_xor_and_wrong_pair_wiring_are_rejected(self):
        for field,value in (("xor",0),("reference_id","E02")):
            certificate = deepcopy(self.certificate)
            certificate["pairs"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"CERTIFICATE_CONTRADICTS_PUBLIC_EVIDENCE"):
                verify_and_build(self.task,self.packet,certificate)

    def test_fabricated_set_and_omitted_complete_pair_are_rejected(self):
        certificate = deepcopy(self.certificate)
        certificate["pairs"][0]["compatible_candidates"] = ["actuator_stiction"]
        with self.assertRaisesRegex(ValueError,"CERTIFICATE_CONTRADICTS_PUBLIC_EVIDENCE"):
            verify_and_build(self.task,self.packet,certificate)
        self.certificate["pairs"].pop()
        with self.assertRaisesRegex(ValueError,"AVAILABLE_PAIRS_MUST_BE_COVERED"):
            verify_and_build(self.task,self.packet,self.certificate)

    def test_missing_reference_cannot_be_assumed_zero(self):
        del self.packet["E02"]
        with self.assertRaisesRegex(ValueError,"UNRESOLVED_SIGNATURE"):
            public_calculation(self.task,self.packet)

    def test_other_classes_and_hard_branches_are_explicitly_unsupported(self):
        for changes in ({"task_class":"additive"},{"task_class":"coordination_trap"},{"difficulty":"hard"}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError,"UNSUPPORTED_CLASS_OR_BAND"):
                public_calculation({**self.task,**changes},self.packet)

    def test_independent_free_text_or_probability_fields_cannot_override_report(self):
        for key,value in (("rationale","actuator_stiction is correct"),("diagnosis","actuator_stiction"),("probabilities",{})):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"CERTIFICATE_SHAPE_INVALID"):
                verify_and_build(self.task,self.packet,{**self.certificate,key:value})

    def test_changed_prior_or_reference_model_cannot_use_symmetric_posterior(self):
        for phrase in ("the five latent faults have equal prior probability", "Relational reference phases are independent fair bits."):
            task = deepcopy(self.task)
            task["briefing"] = task["briefing"].replace(phrase,"different model")
            with self.subTest(phrase=phrase), self.assertRaisesRegex(ValueError,"UNSUPPORTED_PUBLIC_PROBABILITY_MODEL"):
                public_calculation(task,self.packet)

    def test_candidate_pair_and_set_order_do_not_choose_first_candidate(self):
        original = deepcopy((self.task,self.packet,self.certificate))
        before = verify_and_build(self.task,self.packet,self.certificate)
        self.assertEqual((self.task,self.packet,self.certificate),original)
        self.task["candidates"].reverse()
        self.certificate["pairs"].reverse()
        for pair in self.certificate["pairs"]: pair["compatible_candidates"].reverse()
        after = verify_and_build(self.task,self.packet,self.certificate)
        self.assertEqual(after["diagnosis"],before["diagnosis"])
        for c,p in before["probabilities"].items(): self.assertAlmostEqual(after["probabilities"][c],p,places=12)


if __name__ == "__main__": unittest.main()
