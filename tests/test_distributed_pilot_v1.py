import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from decimal import Decimal

from collective_lab import distributed_pilot_v1 as p
from collective_lab.pilot_v16 import PilotStop, DurableLedger, Wallet, within_root, _sha256_file, write_signed


class FakeTransport:
    """Solve solely from transmitted request fields; never sees private targets."""
    def __init__(self):
        self.posts=[];self.timeout=False;self.bad_records=False;self.alter=False
        self.bad_answers=False;self.cost='.001';self.price='.000002';self.credits=10
        self.missing_cost=False

    def request(self,path,payload=None):
        if path=='credits': return {'data':{'total_credits':self.credits,'total_usage':0}}
        if path=='key': return {'data':{'limit_remaining':None}}
        if path.endswith('endpoints'):
            return {'data':{'endpoints':[{'tag':'openai','pricing':{'prompt':self.price,'completion':'.00001','input_cache_write':'.0000025'}}]}}
        assert path=='chat/completions'
        self.posts.append(payload)
        if self.timeout: raise TimeoutError('OFFLINE_TIMEOUT')
        public=json.loads(payload['messages'][1]['content']); n=public['n']
        if 'record' in public:
            value={'record':public['record'],'reason':'Offline fixture'}
            if self.alter and 'offset' in value['record']:
                value['record']['offset']=(value['record']['offset']+1)%n
            if self.bad_records: value={'wrong':'Offline malformed record'}
        else:
            pair=public.get('raw_packets')
            if pair is None:
                pair={side:v.get('record') for side,v in public['transmitted_records'].items()}
            left,right=pair['left'],pair['right']
            if left is None or right is None:
                probs=[1/n]*n
            else:
                if 'offset' in left: target=(right['raw_reading']-left['offset'])%n
                elif 'active_source' in left: target=right['source_records'][left['active_source']]
                else: target=right['second_stage_map'][left['first_stage_map'][right['trigger']]]
                probs=[int(i==target) for i in range(n)]
            value={'probabilities':probs,'reason':'Offline fixture'}
            if self.bad_answers: value={'probabilities':[0]*n,'reason':'Offline invalid vector'}
        usage={'cost':self.cost,'prompt_tokens':100,'completion_tokens':100,'total_tokens':200}
        if self.missing_cost: usage.pop('cost')
        return {'id':f'offline-{len(self.posts)}','model':payload['model'],'provider':'OpenAI','usage':usage,
                'choices':[{'message':{'role':'assistant','content':json.dumps(value)},'finish_reason':'stop'}]}


class DistributedPilotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=within_root('.'),prefix='.distributed-test-')
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        source='collective_lab/distributed_pilot_v1.py'
        self.plan={**p.controls(),'execution_authorized':True,'development_master_seed':'offline-only',
                   'tasks':p.cases('offline-only'),'source_sha256':{source:_sha256_file(within_root(source))},
                   'ledger_path':str((self.folder/'ledger.jsonl').relative_to(within_root('.')))}
        self.transport=FakeTransport()

    def run_mock(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return p.run(self.plan,transport_factory=lambda *_:self.transport)

    def test_complete_replay_perfect_reference_and_no_duplicate_spend(self):
        result=self.run_mock()
        self.assertTrue(result['complete']);self.assertEqual(result['requests'],63)
        audit=p.analyze(self.plan)
        self.assertEqual(audit['cost_usd'],'0.063')
        self.assertEqual(audit['mean_S3_minus_D3'],0)
        self.assertEqual(audit['mean_S1_minus_D3'],0)
        for case in audit['cases']:
            for stage in ('left','right'): self.assertTrue(case['stages'][stage]['faithful'])
            for stage in ('S1','S30','S31','S32','D3'): self.assertEqual(case['stages'][stage]['loss'],0)
        self.assertTrue(self.run_mock()['already_complete'])
        self.assertEqual(len(self.transport.posts),63)

    def test_unknown_charge_stops_and_cannot_resume(self):
        self.transport.timeout=True
        self.assertFalse(self.run_mock()['complete'])
        audit=p.analyze(self.plan)
        self.assertEqual(audit['unresolved_requests'],1)
        self.assertEqual(audit['cases'][0]['stages']['S1']['loss'],2)
        with self.assertRaisesRegex(PilotStop,'UNRESOLVED_CHARGE|INTERRUPTED_RUN'): self.run_mock()
        self.assertEqual(len(self.transport.posts),1)

    def test_missing_receipt_cost_blocks_further_calls(self):
        self.transport.missing_cost=True
        self.assertFalse(self.run_mock()['complete'])
        self.assertEqual(p.analyze(self.plan)['unresolved_requests'],1)
        self.assertEqual(len(self.transport.posts),1)

    def test_invalid_records_pass_only_unavailable_marker(self):
        self.transport.bad_records=True
        self.assertTrue(self.run_mock()['complete'])
        audit=p.analyze(self.plan)
        for case in audit['cases']:
            self.assertFalse(case['stages']['left']['valid'])
            self.assertTrue(case['stages']['D3']['valid'])
            self.assertAlmostEqual(case['stages']['D3']['loss'],1-1/case['size'])
        integrated=[json.loads(r['messages'][1]['content']) for r in self.transport.posts if 'transmitted_records' in r['messages'][1]['content']]
        self.assertTrue(all(v=={'record_unavailable':True} for row in integrated for v in row['transmitted_records'].values()))

    def test_valid_altered_record_is_not_repaired(self):
        self.transport.alter=True
        self.assertTrue(self.run_mock()['complete'])
        audit=p.analyze(self.plan)
        for case in audit['cases']:
            if case['family']=='calibration':
                self.assertTrue(case['stages']['left']['valid'])
                self.assertFalse(case['stages']['left']['faithful'])
                self.assertEqual(case['stages']['D3']['loss'],2)
                self.assertEqual(case['stages']['S32']['loss'],0)

    def test_invalid_solo_draft_does_not_hide_raw_evidence(self):
        self.transport.bad_answers=True
        self.assertTrue(self.run_mock()['complete'])
        audit=p.analyze(self.plan)
        self.assertTrue(all(case['stages']['S32']['loss']==2 for case in audit['cases']))
        revisions=[r for r in self.transport.posts if len(r['messages'])==5]
        self.assertEqual(len(revisions),9)
        for req in revisions:
            self.assertIn('raw_packets',json.loads(req['messages'][1]['content']))
            self.assertEqual(json.loads(req['messages'][3]['content']),{'answer_unavailable':True})

    def test_provider_price_or_low_credit_blocks_before_paid_request(self):
        self.transport.price='.000003'
        self.assertFalse(self.run_mock()['complete'])
        self.assertFalse(self.transport.posts)
        with self.assertRaisesRegex(PilotStop,'INTERRUPTED_RUN'): self.run_mock()

    def test_low_credit_blocks(self):
        self.transport.credits=4
        self.assertFalse(self.run_mock()['complete'])
        self.assertFalse(self.transport.posts)

    def test_overcharge_remains_unresolved(self):
        self.transport.cost='.10'
        self.assertFalse(self.run_mock()['complete'])
        self.assertEqual(p.analyze(self.plan)['unresolved_requests'],1)
        self.assertEqual(len(self.transport.posts),1)

    def test_five_dollar_admission_limit(self):
        with DurableLedger(within_root(self.plan['ledger_path'])) as ledger:
            wallet=Wallet(ledger,ceiling_usd='5',max_requests=63)
            number=wallet.reserve(Decimal('4.99'));wallet.settle(number,'4.99','offline')
            with self.assertRaisesRegex(PilotStop,'PILOT_BUDGET_EXHAUSTED'): wallet.reserve(Decimal('.02'))
            self.assertEqual(wallet.requests,1)

    def test_oversized_request_stops_without_truncation(self):
        original=p.request
        def oversized(*args):
            req=original(*args);req['messages'][0]['content']='x'*20001;return req
        with patch.object(p,'request',oversized): result=self.run_mock()
        self.assertEqual(result['reason'],'PROMPT_SIZE_LIMIT');self.assertFalse(self.transport.posts)

    def test_unauthorized_changed_source_or_changed_task_blocks(self):
        self.plan['execution_authorized']=False
        with self.assertRaises(PilotStop): self.run_mock()
        self.plan['execution_authorized']=True
        self.plan['tasks'][0]['target']=(self.plan['tasks'][0]['target']+1)%3
        with self.assertRaisesRegex(PilotStop,'TASKS_CHANGED'): self.run_mock()
        self.plan['tasks']=p.cases('offline-only')
        self.plan['source_sha256']['collective_lab/distributed_pilot_v1.py']='bad'
        with self.assertRaises(PilotStop): self.run_mock()
        self.assertFalse(self.transport.posts)

    def test_requests_exclude_private_data_and_pipeline_is_fixed(self):
        for task in self.plan['tasks']:
            self.assertEqual(len(p.stages(task)),7)
            prior={s:({'record':task[s],'reason':'fixture'} if s in ('left','right') else
                     {'probabilities':[1]+[0]*(task['size']-1),'reason':'fixture'}) for s in p.stages(task)}
            for stage in p.stages(task):
                req=p.request(task,stage,prior,'offline-only')
                public=json.loads(req['messages'][1]['content'])
                self.assertNotIn('target',public);self.assertNotIn('selected_world_index',public)
                self.assertNotIn('offline-only',json.dumps(req))
                self.assertLess(len(json.dumps(req).encode()),20000)

    def test_signed_preparation_and_release_bind_exact_tasks(self):
        private=self.folder/'test-private.pem';public=self.folder/'test-public.pem'
        subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',str(private)],check=True,capture_output=True)
        subprocess.run(['openssl','pkey','-in',str(private),'-pubout','-out',str(public)],check=True,capture_output=True)
        prefix=str((self.folder/'signed').relative_to(within_root('.')))
        source=self.plan['source_sha256']
        with patch.object(p,'PREFIX',prefix),patch.object(p,'PUBLIC_KEY',str(public.relative_to(within_root('.')))),patch.object(p,'source_hashes',lambda:source):
            result=p.prepare(private)
            self.assertFalse(result['execution_authorized'])
            prepared=p.verified_document(within_root(prefix+'_PREPARED.json'),public)
            path=within_root(prefix+'_RELEASE.json')
            write_signed(path,{**prepared,'execution_authorized':True},private)
            release=p.load_release(path)
            self.assertEqual(release['tasks'],p.cases(release['development_master_seed']))
            with self.assertRaisesRegex(PilotStop,'PREPARATION_EXISTS'): p.prepare(private)
            with self.assertRaisesRegex(PilotStop,'EXECUTION_PERMISSION_MISMATCH'):
                p.load_release(within_root(prefix+'_PREPARED.json'))
            changed=within_root(prefix+'_CHANGED.json')
            write_signed(changed,{**release,'ceiling_usd':'6'},private)
            with self.assertRaises(PilotStop): p.load_release(changed)

if __name__=='__main__': unittest.main()
