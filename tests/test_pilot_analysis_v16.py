"""The published development result must fail closed on corrupt/incomplete evidence.

The V16 pilot is signed against exact source files, so its audit refuses to run
once any of them changes. Later repairs did change them. These checks therefore
run the original tests, unedited, inside a copy of the code the pilot was signed
against. The signed files and the source check are not relaxed.
"""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Last commit before the M03, M04 and M05 repairs. It holds the original tests.
FROZEN_COMMIT = "73fef8de71c7a605cf24466a1108d56454503492"


class PilotAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # A missing commit is an error, not a skip: the audit must stay checkable.
        archive = subprocess.run(["git", "archive", "--format=tar", FROZEN_COMMIT],
                                 cwd=ROOT, check=True, capture_output=True).stdout
        folder = tempfile.TemporaryDirectory(prefix="evolab-frozen-v16-")
        cls.addClassCleanup(folder.cleanup)
        cls.frozen = Path(folder.name)
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            source.extractall(cls.frozen, filter="data")

    def run_original(self):
        name = f"tests.test_pilot_analysis_v16.PilotAnalysisTests.{self._testMethodName}"
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTHONPATH", "OPENROUTER_API_KEY", "OPENAI_API_KEY")}
        result = subprocess.run([sys.executable, "-B", "-m", "unittest", name], cwd=self.frozen,
                                env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 1 test in", result.stderr)
        self.assertRegex(result.stderr, r"(?m)^OK$")

    def test_complete_pilot_rescores_and_reconciles(self):
        self.run_original()

    def test_missing_condition_rejected_even_with_valid_hash_chain(self):
        self.run_original()

    def test_incorrect_score_rejected_even_with_valid_hash_chain(self):
        self.run_original()

    def test_over_ceiling_reservation_rejected(self):
        self.run_original()


if __name__ == "__main__":
    unittest.main()
