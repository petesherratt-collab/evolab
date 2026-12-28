"""Regression checks for appending to unterminated evidence and frozen metrics."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from collective_lab.pilot_v16 import DurableLedger
from evolutionary_lab.evidence import EvidenceLedger, verify_ledger
from evolutionary_lab.outcomes import FrozenOutcome


class UnterminatedLedgerTests(unittest.TestCase):
    def test_append_adds_one_separator_and_keeps_existing_bytes(self):
        for writer in (EvidenceLedger, DurableLedger):
            with self.subTest(writer=writer.__name__), TemporaryDirectory() as directory:
                path = Path(directory) / "ledger.jsonl"
                EvidenceLedger(path).append({"value": 1})
                path.write_bytes(path.read_bytes().removesuffix(b"\n"))
                before = path.read_bytes()
                ledger = writer(path)
                self.assertEqual(path.read_bytes(), before)
                ledger.append({"value": 2})
                ledger.append({"value": 3})
                if writer is DurableLedger:
                    ledger.close()
                after = path.read_bytes()
                self.assertTrue(after.startswith(before + b"\n{"))
                self.assertEqual(after.count(b"\n"), 3)
                self.assertEqual(verify_ledger(path)["records"], 3)

    def test_invalid_last_record_is_rejected_without_writing(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.jsonl"
            EvidenceLedger(path).append({"value": 1})
            valid = path.read_bytes()
            for damaged in (valid[:-5], valid.replace(b'"value":1', b'"value":9').rstrip(b"\n")):
                self.assertNotEqual(damaged, valid)
                path.write_bytes(damaged)
                with self.assertRaises(ValueError):
                    EvidenceLedger(path)
                self.assertEqual(path.read_bytes(), damaged)


class FrozenMetricsTests(unittest.TestCase):
    def outcome(self, metrics):
        return FrozenOutcome(experiment_id="e", phase="p", candidate_id="c",
                             observation_cutoff_ms=1, observation_hash="h", metrics=metrics)

    def test_nested_changes_do_not_persist(self):
        source = {"nested": {"score": 1, "deep": [{"x": [1]}]}, "samples": [1, 2]}
        expected = json.loads(json.dumps(source))
        outcome = self.outcome(source)
        identity = outcome.outcome_id()
        source["samples"].append(3)
        outcome.metrics["nested"]["score"] = 99
        outcome.metrics["nested"]["deep"][0]["x"].append(2)
        outcome.payload()["metrics"]["samples"].clear()
        with self.assertRaises(TypeError):
            outcome.metrics["samples"] = []
        self.assertEqual(outcome.metrics, expected)
        self.assertEqual(outcome.payload()["metrics"], expected)
        self.assertEqual(outcome.outcome_id(), identity)

    def test_historical_id_and_readable_repr(self):
        outcome = self.outcome({"a": 1, "n": {"s": [1, {"x": 2}]}})
        # Produced by the implementation that preceded the read-only snapshot.
        self.assertEqual(outcome.outcome_id(), "0fbb1a990315172a")
        self.assertIn("'s': [1, {'x': 2}]", repr(outcome))
        self.assertEqual(repr(outcome), repr(self.outcome({"a": 1, "n": {"s": [1, {"x": 2}]}})))


if __name__ == "__main__":
    unittest.main()
