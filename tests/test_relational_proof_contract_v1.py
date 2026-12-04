from copy import deepcopy
import json
from pathlib import Path
import unittest

from collective_lab.relational_proof_contract_v1 import (
    MAX_RESPONSE_BYTES, VERSION, check_response, deterministic_only,
)
from collective_lab.relational_report_guard_candidate import public_calculation


class RelationalProofContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "collective_runs/CAUSAL_V16_FRESH_REPAIR_20261204_OUTPUT_REGRESSION.json"
        cls.fixture = json.loads(path.read_text())
        cls.public = json.loads(cls.fixture["public_request"]["messages"][1]["content"])

    def setUp(self):
        self.task = deepcopy(self.public["task"])
        self.packet = deepcopy(self.public["evidence_packet"])
        calc = public_calculation(self.task, self.packet)
        self.envelope = {"contract": VERSION, "action": "prove",
                         "certificate": {k: calc[k] for k in ("pairs", "observed_regime")}}

    def check(self, envelope=None):
        return check_response(self.task, self.packet, json.dumps(self.envelope if envelope is None else envelope))

    def test_baseline_and_verified_certificate_match_independent_fixture(self):
        before = deepcopy((self.task, self.packet, self.envelope))
        baseline, verified = deterministic_only(self.task, self.packet), self.check()
        self.assertEqual(baseline["status"], "accepted")
        self.assertEqual(verified["status"], "accepted")
        self.assertEqual(baseline["report"], verified["report"])
        for c, p in self.fixture["audit_only_labels"]["expected_posterior"].items():
            self.assertAlmostEqual(baseline["report"]["probabilities"][c], p, places=12)
        self.assertEqual((self.task, self.packet, self.envelope), before)

    def test_wrong_regime_has_no_corrected_report_or_fallback(self):
        self.envelope["certificate"]["observed_regime"] = "actuator_stiction"
        result = self.check()
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["reason"], "REGIME_CONTRADICTS_VERIFIED_SETS")
        self.assertIsNone(result["report"])

    def test_explicit_unnecessary_abstention_is_preserved(self):
        for reason in ("insufficient_evidence", "unsupported_task", "unable_to_prove"):
            result = self.check({"contract": VERSION, "action": "abstain", "reason": reason})
            self.assertEqual(result["status"], "abstained")
            self.assertEqual(result["reason"], reason)
            self.assertIsNone(result["report"])

    def test_extra_fields_and_malformed_envelopes_rejected(self):
        for envelope in (None, [], {}, {**self.envelope, "rationale": "override"},
                         {**self.envelope, "contract": "wrong-version"},
                         {**self.envelope, "certificate": None},
                         {"contract": VERSION, "action": "abstain", "reason": []},
                         {"contract": VERSION, "action": "abstain", "reason": "other"}):
            with self.subTest(envelope=envelope):
                result = check_response(self.task, self.packet, json.dumps(envelope))
                self.assertEqual(result["status"], "rejected")
                self.assertIsNone(result["report"])

    def test_strict_json_and_size_boundary(self):
        text = json.dumps(self.envelope)
        for raw in (None, "```json\n"+text+"\n```", text+" trailing", text[:-1],
                    text.replace('"action": "prove"', '"action": "prove", "action": "prove"'),
                    text.replace('"xor": 1', '"xor": NaN'), "["*1000,
                    text+" "*MAX_RESPONSE_BYTES, "\ud800"):
            with self.subTest(raw_type=type(raw).__name__):
                self.assertEqual(check_response(self.task, self.packet, raw)["status"], "rejected")
        exact = text+" "*(MAX_RESPONSE_BYTES-len(text.encode("utf-8")))
        self.assertEqual(check_response(self.task, self.packet, exact)["status"], "accepted")
        self.assertEqual(check_response(self.task, self.packet, exact+" ")["reason"], "RESPONSE_TOO_LARGE")

    def test_boolean_bits_omissions_and_overrides_rejected(self):
        for mutation in ("boolean", "omit", "override", "duplicate"):
            value = deepcopy(self.envelope)
            proof = value["certificate"]
            if mutation == "boolean": proof["pairs"][0]["xor"] = True
            elif mutation == "omit": proof["pairs"].pop()
            elif mutation == "override": proof["probabilities"] = {}
            else: proof["pairs"][1] = deepcopy(proof["pairs"][0])
            with self.subTest(mutation=mutation):
                self.assertEqual(self.check(value)["status"], "rejected")

    def test_out_of_scope_and_unresolved_stop_before_response(self):
        for changes in ({"task_class": "additive"}, {"task_class": "coordination_trap"}, {"difficulty": "hard"}):
            task = {**self.task, **changes}
            self.assertEqual(deterministic_only(task, self.packet)["status"], "unsupported")
            self.assertEqual(check_response(task, self.packet, "not JSON")["status"], "unsupported")
        self.packet.pop("E02")
        self.assertEqual(deterministic_only(self.task, self.packet)["status"], "unresolved")
        self.assertEqual(self.check()["status"], "unresolved")

    def test_bad_public_inputs_are_distinct_from_model_rejections(self):
        task = deepcopy(self.task)
        task["evidence_catalogue"].append(task["evidence_catalogue"][0])
        for public, packet in (({}, self.packet), (self.task, []), (task, self.packet),
                               (self.task, {**self.packet, "unknown": "Reference phase: 0."}),
                               (self.task, {**self.packet, "E02": 0})):
            with self.subTest(public_keys=list(public)):
                self.assertEqual(deterministic_only(public, packet)["status"], "invalid_input")

    def test_order_does_not_select_a_different_answer(self):
        before = self.check()["report"]
        self.task["candidates"].reverse()
        self.task["evidence_catalogue"].reverse()
        self.envelope["certificate"]["pairs"].reverse()
        for pair in self.envelope["certificate"]["pairs"]:
            pair["compatible_candidates"].reverse()
        after = self.check()["report"]
        self.assertEqual(after["diagnosis"], before["diagnosis"])
        for c, p in before["probabilities"].items():
            self.assertAlmostEqual(after["probabilities"][c], p, places=12)


if __name__ == "__main__":
    unittest.main()
