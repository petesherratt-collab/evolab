import contextlib
from decimal import Decimal
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collective_lab import pilot_v16_local_cap as local
from collective_lab.pilot_v16 import DurableLedger, PilotStop, Wallet
from tests.test_pilot_v16 import FakeTransport, PilotLaunchTests, plan_fixture


class UncappedTransport(FakeTransport):
    def request(self, path, payload=None):
        result = super().request(path, payload)
        if path == 'key':
            result['data'].update(limit=None, limit_remaining=None, include_byok_in_limit=False)
        return result


class LocalWalletTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.ledger = DurableLedger(Path(self.temp.name)/'ledger.jsonl'); self.addCleanup(self.ledger.close)
        self.wallet = Wallet(self.ledger, ceiling_usd=5, max_requests=297)
        self.transport = UncappedTransport()
        self.client = local.LocalCapClient(self.transport, self.wallet, plan_fixture(), source_check=lambda: None)

    def request(self):
        return self.client.complete([{'role': 'user', 'content': json.dumps({'task': {'candidates': list('abcde')}})}],
                                   response_format={'json_schema': {'name': 'report'}})

    def test_uncapped_key_is_accepted_and_actual_cost_settled(self):
        self.request()
        self.assertEqual(self.wallet.spent, Decimal('.001'))
        self.assertEqual(len(self.transport.posts), 1)
        self.assertEqual(self.wallet.pending, {})

    def test_large_key_allowance_still_cannot_exceed_local_budget(self):
        self.transport = FakeTransport(); self.transport.remaining = 31
        self.client.transport = self.transport
        self.wallet.settle(self.wallet.reserve('4.99'), '4.99', 'prior-request')
        with self.assertRaisesRegex(PilotStop, 'PILOT_BUDGET_EXHAUSTED'):
            self.request()
        self.assertEqual(self.transport.posts, [])
        self.assertEqual(self.wallet.spent, Decimal('4.99'))

    def test_uncapped_key_stops_before_request_when_local_reserve_does_not_fit(self):
        self.wallet.settle(self.wallet.reserve('4.99'), '4.99', 'prior-request')
        with self.assertRaises(PilotStop):
            self.request()
        self.assertEqual(self.transport.posts, [])

    def test_unknown_charge_remains_reserved_without_provider_cap(self):
        self.transport.cost = None
        with self.assertRaises(PilotStop):
            self.request()
        self.assertTrue(self.wallet.pending)
        with self.assertRaisesRegex(PilotStop, 'UNRESOLVED_CHARGE'):
            Wallet(self.ledger, ceiling_usd=5, max_requests=297)

    def test_price_increase_still_prevents_paid_request(self):
        self.transport.price = '.000003'
        with self.assertRaisesRegex(PilotStop, 'PRICE_INCREASE'):
            self.request()
        self.assertEqual(self.transport.posts, [])


class LocalLaunchTests(PilotLaunchTests):
    def setUp(self):
        super().setUp()
        root_patch = patch.object(local, 'ROOT', self.root); root_patch.start(); self.addCleanup(root_patch.stop)
        generator = patch.object(local, 'generate_causal_case_v16', side_effect=lambda seed, *a, **kw: self.cases[seed])
        generator.start(); self.addCleanup(generator.stop)
        for name in local.SOURCES:
            path = self.root/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('fixture')
        self.transport = UncappedTransport()

    def authorize(self):
        super().authorize()
        amended = self.root/'local-permission.json'
        local.amend_permission(self.permission, self.public, self.private, amended)
        self.permission = amended

    def launch(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return local.launch(self.permission, self.public, transport_factory=lambda *_: self.transport)

    def test_full_offline_campaign_and_completed_restart_make_no_extra_calls(self):
        self.authorize()
        result = self.launch()
        self.assertTrue(result['complete'])
        self.assertEqual(result['requests'], 207)
        self.assertEqual(result['confirmed_cost_usd'], '0.207')
        self.assertTrue(self.launch()['already_complete'])
        self.assertEqual(len(self.transport.posts), 207)
        path = self.root/'collective_runs/development-v16-pilot-20261202.jsonl'
        rows = [json.loads(line)['payload'] for line in path.read_text().splitlines()]
        self.assertEqual(sum(r['kind'] == 'causal_v16_condition_complete' for r in rows), 54)

    def test_regenerated_fingerprint_mismatch_stops_before_transport(self):
        self.authorize()
        from dataclasses import replace
        case = next(iter(self.cases.values()))
        bad_case = replace(case, causal_task=replace(case.causal_task, briefing='changed'))
        with patch.object(local, 'generate_causal_case_v16', return_value=bad_case):
            with self.assertRaisesRegex(PilotStop, 'TASK_FINGERPRINT_CHANGED'):
                self.launch()
        self.assertEqual(self.transport.posts, [])

    def test_amendment_cannot_discard_an_existing_campaign(self):
        super().authorize()
        (self.root/'run.jsonl').write_text('already started')
        with self.assertRaisesRegex(PilotStop, 'COST_RECONCILIATION'):
            local.amend_permission(self.permission, self.public, self.private, self.root/'amended.json')
