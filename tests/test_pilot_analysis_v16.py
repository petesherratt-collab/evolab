"""The published development result must fail closed on corrupt/incomplete evidence."""
import json
from pathlib import Path
import tempfile
import unittest

from collective_lab.pilot_analysis_v16 import LEDGER, audit
from evolutionary_lab.evidence import EvidenceLedger


class PilotAnalysisTests(unittest.TestCase):
    def changed_ledger(self, edit, expected):
        records = [json.loads(line)["payload"] for line in LEDGER.read_text().splitlines()]
        edit(records)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.jsonl"
            ledger = EvidenceLedger(path)
            for record in records:
                ledger.append(record)
            with self.assertRaisesRegex(ValueError, expected):
                audit(path)

    def test_complete_pilot_rescores_and_reconciles(self):
        result = audit()
        self.assertEqual(result["rescored_conditions"], 54)
        self.assertEqual(result["confirmed_cost_usd"], "1.8261239")
        self.assertEqual(result["requests"], 245)
        self.assertEqual(result["unresolved_reservations"], 0)
        self.assertEqual(result["contrasts"]["collective_vs_single"]["ties"], 9)
        self.assertIsNone(result["evaluation_seeds"])

    def test_missing_condition_rejected_even_with_valid_hash_chain(self):
        def edit(records):
            records.remove(next(r for r in records if r["kind"] == "causal_v16_condition_complete"))
        self.changed_ledger(edit, "CONDITION_COVERAGE_OR_ORDER")

    def test_incorrect_score_rejected_even_with_valid_hash_chain(self):
        def edit(records):
            next(r for r in records if r["kind"] == "causal_v16_condition_complete")["score"]["brier_loss"] = 0
        self.changed_ledger(edit, "SCORE_MISMATCH")

    def test_over_ceiling_reservation_rejected(self):
        def edit(records):
            next(r for r in records if r["kind"] == "request_reserved")["reserved_usd"] = "5.01"
        self.changed_ledger(edit, "CEILING_EXCEEDED")


if __name__ == "__main__":
    unittest.main()
