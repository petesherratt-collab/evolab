"""A charge needs a valid unique receipt; a completion needs a well-formed response."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from collective_lab import distributed_pilot_v1 as pilot
from collective_lab.pilot_v16 import (DurableLedger, PilotStop, Wallet, _sha256_file,
                                      response_problems, within_root)
from evolutionary_lab.evidence import EvidenceLedger
from tests.test_distributed_pilot_v1 import FakeTransport

SOURCE = "collective_lab/distributed_pilot_v1.py"


class Altered(FakeTransport):
    """Change one numbered provider response and leave the rest valid."""
    def __init__(self, number, change):
        super().__init__()
        self.number, self.change = number, change

    def request(self, path, payload=None):
        body = super().request(path, payload)
        if path == "chat/completions" and len(self.posts) == self.number:
            self.change(body)
        return body


class CampaignTests(unittest.TestCase):
    def campaign(self, number, change):
        folder = tempfile.TemporaryDirectory(dir=within_root("."), prefix=".receipt-test-")
        self.addCleanup(folder.cleanup)
        ledger = Path(folder.name).resolve().relative_to(within_root(".")) / "ledger.jsonl"
        plan = {**pilot.controls(), "execution_authorized": True,
                "development_master_seed": "receipt-test", "tasks": pilot.cases("receipt-test"),
                "source_sha256": {SOURCE: _sha256_file(within_root(SOURCE))}, "ledger_path": str(ledger)}
        transport = Altered(number, change)
        with contextlib.redirect_stdout(io.StringIO()):
            result = pilot.run(plan, transport_factory=lambda *_: transport)
        self.assertFalse(result["complete"])
        self.assertEqual(len(transport.posts), number)
        with self.assertRaises(PilotStop):
            pilot.run(plan, transport_factory=lambda *_: transport)
        self.assertEqual(len(transport.posts), number)
        return plan, result, within_root(str(ledger))

    def test_rejected_receipt_is_kept_and_reported_as_unresolved(self):
        for number, identity, reason in ((3, "offline-1", "DUPLICATE_RECEIPT_IDENTITY"),
                                         (2, 7, "INVALID_RECEIPT_IDENTITY"),
                                         (1, " ", "INVALID_RECEIPT_IDENTITY")):
            with self.subTest(identity=identity):
                plan, result, path = self.campaign(number, lambda body: body.update(id=identity))
                self.assertEqual(result["reason"], reason)
                rows = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
                kept = next(r for r in rows if r["kind"] == "receipt_rejected")
                self.assertEqual(kept["request_id"], identity)
                self.assertEqual(kept["response"]["id"], identity)
                report = pilot.analyze(plan)
                self.assertFalse(report["complete"])
                self.assertEqual(report["settled_requests"], number - 1)
                self.assertEqual(report["unresolved_requests"], 1)
                self.assertEqual(report["rejected_receipts"], [
                    {"request_number": number, "reason": reason, "reported_cost_usd": ".001"}])

    def test_malformed_response_after_valid_ones_is_charged_but_not_completed(self):
        def tokens(value):
            return lambda body: body["usage"].update(completion_tokens=value)
        for change, field in ((tokens("100"), "completion_tokens"), (tokens(True), "completion_tokens"),
                              (tokens(1801), "token_bound"),
                              (lambda body: body.update(choices=[{"message": None}]), "choices"),
                              (lambda body: body.update(model="other"), "model")):
            with self.subTest(field=field):
                plan, _, path = self.campaign(4, change)
                before = path.read_bytes()
                report = pilot.analyze(plan)
                self.assertEqual(report["cost_usd"], "0.004")
                self.assertEqual(report["settled_requests"], 4)
                self.assertEqual(report["unresolved_requests"], 0)
                self.assertEqual(report["response_validation_errors"],
                                 [{"request_number": 4, "invalid_fields": [field]}])
                self.assertEqual(path.read_bytes(), before)

    def test_ledger_that_used_a_malformed_response_is_rejected(self):
        # A valid hash chain must not hide an answer taken from a bad response.
        plan, _, path = self.campaign(2, lambda body: body["usage"].pop("total_tokens"))
        rows = [json.loads(line)["payload"] for line in path.read_text().splitlines()]
        body = next(r["body"] for r in reversed(rows) if r["kind"] == "wire_response")
        start = next(r for r in reversed(rows) if r["kind"] == "distributed_call_started")
        forged = {"kind": "distributed_completion", "task_index": start["task_index"], "stage": start["stage"],
                  "elapsed_seconds": 0, "completion": {
                      "request_id": body["id"], "model": body["model"], "provider": body["provider"],
                      "message": body["choices"][0]["message"], "usage": body["usage"], "finish_reason": "stop"}}
        path.unlink()
        ledger = EvidenceLedger(path)
        for row in [*rows[:-1], forged, rows[-1]]:
            ledger.append(row)
        with self.assertRaisesRegex(PilotStop, "INVALID_RESPONSE_ACCEPTED_AS_COMPLETION"):
            pilot.analyze(plan)


class WalletTests(unittest.TestCase):
    def test_rejected_receipt_blocks_requests_and_reopening(self):
        with tempfile.TemporaryDirectory() as folder, DurableLedger(Path(folder) / "l.jsonl") as ledger:
            wallet = Wallet(ledger, ceiling_usd=5, max_requests=9)
            wallet.settle(wallet.reserve(".1"), ".01", "one")
            wallet = Wallet(ledger, ceiling_usd=5, max_requests=9)
            number = wallet.reserve(".1")
            with self.assertRaisesRegex(PilotStop, "DUPLICATE_RECEIPT_IDENTITY"):
                wallet.settle(number, ".02", "one", response={"id": "one"})
            self.assertEqual(str(wallet.spent), "0.01")
            self.assertEqual(list(wallet.pending), [number])
            self.assertEqual(ledger.records()[-1]["response"], {"id": "one"})
            with self.assertRaisesRegex(PilotStop, "UNRESOLVED_CHARGE"):
                wallet.reserve(".1")
            with self.assertRaisesRegex(PilotStop, "UNRESOLVED_CHARGE"):
                Wallet(ledger, ceiling_usd=5, max_requests=9)

    def test_empty_text_answer_is_not_a_malformed_response(self):
        # A null answer is the model's failure and is scored, not a provider fault.
        body = {"model": "m", "choices": [{"message": {"content": None}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 0, "total_tokens": 1}}
        self.assertEqual(response_problems(body, model="m", input_bound=1, max_tokens=1), [])


if __name__ == "__main__":
    unittest.main()
