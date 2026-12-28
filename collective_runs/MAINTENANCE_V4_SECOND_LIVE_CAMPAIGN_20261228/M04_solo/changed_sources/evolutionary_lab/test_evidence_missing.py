"""Regression checks for absent evidence versus an existing empty chain."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from collective_lab.analyze import load_completed_run
from evolutionary_lab.evidence import EvidenceLedger, ZERO_HASH, verify_ledger


class MissingEvidenceTests(unittest.TestCase):
    def test_missing_empty_nonempty_and_corrupt(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.jsonl"
            with self.assertRaises(FileNotFoundError):
                verify_ledger(path)
            self.assertFalse(path.exists())
            path.touch()
            self.assertEqual(verify_ledger(path), {
                "records": 0, "head": ZERO_HASH, "valid": True,
            })
            record = EvidenceLedger(path).append({"kind": "example"})
            self.assertEqual(verify_ledger(path), {
                "records": 1, "head": record["record_hash"], "valid": True,
            })
            path.write_text('{"sequence": 9}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "EVIDENCE_CHAIN_LINK_INVALID"):
                verify_ledger(path)

    def test_completed_run_requires_existing_complete_evidence(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "run.jsonl"
            with self.assertRaises(FileNotFoundError):
                load_completed_run(path)
            self.assertFalse(path.exists())
            path.touch()
            with self.assertRaisesRegex(ValueError, "RUN_COMPLETE_MISSING"):
                load_completed_run(path)
            # New ledgers are explicitly written by their producer, not verifier.
            path.unlink()
            EvidenceLedger(path).append({"kind": "run_complete"})
            result = load_completed_run(path)
            self.assertEqual(result["run"], {"kind": "run_complete"})
            self.assertEqual(result["verification"]["records"], 1)


if __name__ == "__main__":
    unittest.main()
