import json
from copy import deepcopy
from pathlib import Path
import unittest

from collective_lab.acquisition_trace_audit_v16 import (
    CALIBRATION_CHECK, FOCUS_TASKS, ReplayClient, STEM, final_variant,
    physical_set_calculation,
)


class AcquisitionTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.fixtures = json.loads((root/"collective_runs"/f"{STEM}_FIXTURES.json").read_text())["fixtures"]

    def test_all_eight_errors_match_wrong_rule_but_public_decoder_matches_oracle(self):
        errors, controls = 0, 0
        for fixture in self.fixtures:
            if fixture["task_index"] not in FOCUS_TASKS:
                continue
            payload = json.loads(fixture["public_request"]["messages"][1]["content"])
            labels = fixture["audit_only_labels"]
            calculation = physical_set_calculation(payload["task"], payload["evidence_packet"])
            self.assertEqual(calculation["correct_intersection"], [labels["expected_regime"]])
            self.assertEqual(max(labels["expected_posterior"], key=labels["expected_posterior"].get), labels["expected_regime"])
            p = labels["original_report"]["probabilities"]
            leader = max(p, key=p.get)
            if labels["original_error"]:
                errors += 1
                self.assertEqual(calculation["mistaken_bit_one_intersection"], [leader])
                self.assertNotEqual(leader, labels["expected_regime"])
            else:
                controls += 1
                self.assertEqual(leader, labels["expected_regime"])
        self.assertEqual((errors, controls), (8, 2))

    def test_missing_calibration_cannot_be_silently_treated_as_normal(self):
        fixture = next(f for f in self.fixtures if f["task_index"] == 6)
        payload = json.loads(fixture["public_request"]["messages"][1]["content"])
        del payload["evidence_packet"]["E08"]
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_PHYSICAL_ROUTE"):
            physical_set_calculation(payload["task"], payload["evidence_packet"])

    def test_successful_inverted_zero_packet_remains_a_control(self):
        controls = [f for f in self.fixtures if f["task_index"] == 24]
        self.assertEqual(len(controls), 2)
        for fixture in controls:
            payload = json.loads(fixture["public_request"]["messages"][1]["content"])
            calculation = physical_set_calculation(payload["task"], payload["evidence_packet"])
            labels = fixture["audit_only_labels"]
            self.assertFalse(labels["original_error"])
            self.assertTrue(calculation["inverted"])
            self.assertTrue(all(s["raw_bit"] == 0 for s in calculation["steps"]))
            self.assertEqual(calculation["correct_intersection"], [labels["expected_regime"]])
            self.assertNotEqual(calculation["mistaken_bit_one_intersection"], [labels["expected_regime"]])

    def test_complement_applies_to_raw_zero_as_well_as_raw_one(self):
        fixture = next(f for f in self.fixtures if f["task_index"] == 25)
        payload = json.loads(fixture["public_request"]["messages"][1]["content"])
        calculation = physical_set_calculation(payload["task"], payload["evidence_packet"])
        universe = set(payload["task"]["candidates"])
        self.assertEqual({s["raw_bit"] for s in calculation["steps"]}, {0, 1})
        for step in calculation["steps"]:
            self.assertEqual(set(step["calibrated_set"]), universe-set(step["printed_raw_bit_set"]))

    def test_factorial_variants_change_only_declared_fields_without_mutation(self):
        self.assertEqual(len(self.fixtures), 24)
        for fixture in self.fixtures:
            request = fixture["public_request"]
            before = deepcopy(request)
            original = json.loads(request["messages"][1]["content"])
            for history in (False, True):
                for instruction in (False, True):
                    variant = final_variant(request, history_present=history, explicit_calibration=instruction)
                    payload = json.loads(variant["messages"][1]["content"])
                    self.assertEqual(payload.pop("history"), original["history"] if history else [])
                    self.assertEqual(payload.pop("instruction"), original["instruction"]+(CALIBRATION_CHECK if instruction else ""))
                    self.assertEqual(payload, {k: v for k, v in original.items() if k not in ("history", "instruction")})
                    self.assertEqual(variant["messages"][0], request["messages"][0])
                    self.assertEqual({k: v for k, v in variant.items() if k != "messages"},
                                     {k: v for k, v in request.items() if k != "messages"})
                    self.assertNotIn("audit_only_labels", payload)
            self.assertEqual(request, before)
            self.assertEqual(final_variant(request, history_present=True, explicit_calibration=False), request)

    def test_replay_rejects_purchase_visible_before_response_and_cap_change(self):
        saved = {"visible_evidence_ids": [], "completion_cap": 1800}
        messages = [{"role": "system", "content": "test"},
                    {"role": "user", "content": json.dumps({"evidence_packet": {"E01": "future observation"}})}]
        with self.assertRaisesRegex(ValueError, "REPLAY_PACKET_CHANGED"):
            ReplayClient([saved]).complete(messages, max_tokens=1800)
        messages[1]["content"] = json.dumps({"evidence_packet": {}})
        with self.assertRaisesRegex(ValueError, "REPLAY_CAP_CHANGED"):
            ReplayClient([saved]).complete(messages, max_tokens=1000)

    def test_replay_cannot_generate_a_new_response(self):
        with self.assertRaisesRegex(ValueError, "REPLAY_EXTRA_REQUEST"):
            ReplayClient([]).complete([])


if __name__ == "__main__":
    unittest.main()
