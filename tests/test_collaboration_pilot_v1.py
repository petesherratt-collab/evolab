import json
from pathlib import Path
import tempfile
import unittest
from collective_lab import collaboration_pilot_v1 as p
from collective_lab.pilot_v16 import PilotStop, within_root, _sha256_file
from tests.test_acquisition_pilot_v2 import FakeTransport


class ReviewPilotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=within_root('.'),prefix='.review-test-')
        self.addCleanup(self.temp.cleanup)
        source='collective_lab/collaboration_pilot_v1.py'
        self.plan={**p.controls(),'execution_authorized':True,'development_master_seed':'offline-test',
                   'tasks':p.tasks('offline-test'),'source_sha256':{source:_sha256_file(within_root(source))},
                   'ledger_path':str((Path(self.temp.name)/'ledger.jsonl').relative_to(within_root('.')))}
        self.transport=FakeTransport()

    def run_mock(self):
        return p.run(self.plan,lambda *_:self.transport)

    def test_full_campaign_and_replay_no_duplicate_spend(self):
        result=self.run_mock()
        self.assertTrue(result['complete'])
        self.assertEqual(result['requests'],84)
        replay=p.analyze(self.plan)
        self.assertTrue(replay['complete'])
        self.assertEqual(len(replay['pairs']),12)
        self.assertEqual(replay['unresolved_requests'],0)
        self.assertTrue(self.run_mock()['already_complete'])
        self.assertEqual(len(self.transport.posts),84)

    def test_timeout_halts_and_cannot_resume(self):
        self.transport.timeout=True
        self.assertFalse(self.run_mock()['complete'])
        self.assertEqual(p.analyze(self.plan)['unresolved_requests'],1)
        with self.assertRaisesRegex(PilotStop,'INTERRUPTED_RUN|UNRESOLVED_CHARGE'):
            self.run_mock()
        self.assertEqual(len(self.transport.posts),1)

    def test_invalid_drafts_are_uniform_and_schedule_continues(self):
        self.transport.invalid=True
        self.assertTrue(self.run_mock()['complete'])
        for pair in p.analyze(self.plan)['pairs']:
            self.assertTrue(all(s['decision_regret']==2 for s in pair['scores'].values()))
        reviews=[r for r in self.transport.posts if 'proposals' in r['messages'][-1]['content']]
        self.assertTrue(any('proposal_unavailable' in r['messages'][-1]['content'] for r in reviews))

    def test_price_and_source_changes_block_calls(self):
        self.transport.price='.000003'
        self.assertFalse(self.run_mock()['complete'])
        self.assertFalse(self.transport.posts)

    def test_charge_above_reservation_stops(self):
        self.transport.cost='.09'
        result=self.run_mock()
        self.assertFalse(result['complete'])
        self.assertLessEqual(float(result['cost_usd']),7)
        self.assertLess(len(self.transport.posts),84)

    def test_wallet_rejects_reservation_above_seven_dollars(self):
        from collective_lab.pilot_v16 import DurableLedger, Wallet
        from decimal import Decimal
        with DurableLedger(within_root(self.plan['ledger_path'])) as ledger:
            wallet=Wallet(ledger,ceiling_usd='7',max_requests=84)
            number=wallet.reserve(Decimal('6.99'))
            wallet.settle(number,'6.99','offline-cap-test')
            with self.assertRaisesRegex(PilotStop,'PILOT_BUDGET_EXHAUSTED'):
                wallet.reserve(Decimal('.02'))
            self.assertEqual(wallet.requests,1)

    def test_contexts_and_visibility(self):
        task=self.plan['tasks'][0]
        a={'action':'finish','items':[],'reason':'A_MARK'}
        b={'action':'finish','items':[],'reason':'B_MARK'}
        outputs={'A':a,'B':b,'S0':{'action':'finish','items':[],'reason':'S_MARK'},'S1':a}
        draft=p.request(task,'B',outputs,'test')
        self.assertNotIn('A_MARK',json.dumps(draft))
        n=json.dumps(p.request(task,'N',outputs,'test'))
        c=json.dumps(p.request(task,'C',outputs,'test'))
        solo=json.dumps(p.request(task,'S1',outputs,'test'))
        self.assertIn('A_MARK',n); self.assertNotIn('B_MARK',n)
        self.assertIn('A_MARK',c); self.assertIn('B_MARK',c)
        self.assertNotIn('B_MARK',solo); self.assertIn('S_MARK',solo)

    def test_allocation_and_maximum_reason_transcripts(self):
        self.assertEqual(p.tasks('offline-test'),self.plan['tasks'])
        for task in self.plan['tasks']:
            self.assertEqual(bool(task['state']),task['index']//3 in (1,3))
            outputs={stage:{'action':'finish','items':[],'reason':'x'*500} for stage in p.stages(task['index'])}
            self.assertEqual(len(p.stages(task['index'])),7)
            for stage in p.stages(task['index']):
                req=p.request(task,stage,outputs,'test')
                size=len(json.dumps({k:req[k] for k in ('messages','response_format')},ensure_ascii=False).encode())
                self.assertLessEqual(size,20000)
                self.assertNotIn('development_master_seed',json.dumps(req))

    def test_unauthorized_and_changed_source(self):
        self.plan['execution_authorized']=False
        with self.assertRaises(PilotStop): self.run_mock()
        self.plan['execution_authorized']=True
        self.plan['source_sha256']['collective_lab/collaboration_pilot_v1.py']='bad'
        with self.assertRaises(PilotStop): self.run_mock()
        self.assertFalse(self.transport.posts)

if __name__=='__main__': unittest.main()
