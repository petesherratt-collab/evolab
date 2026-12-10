import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from common import PACKAGE,legacy,canonical
import provider
from accounting import Wallet
import engine
import campaign


class Fake:
    def __init__(self,actions=None,duplicate=False,timeout=False):
        self.actions=actions or [{'kind':'finish'}]
        self.posts=[];self.duplicate=duplicate;self.timeout=timeout
    def request(self,path,payload=None,timeout=60):
        if path.startswith('models/'):return (PACKAGE/'provider_snapshot.json').read_text()
        self.posts.append(copy.deepcopy(payload))
        if self.timeout:raise TimeoutError('OFFLINE_TIMEOUT')
        index=len(self.posts)-1
        action=self.actions[min(index,len(self.actions)-1)]
        return json.dumps({'id':'same' if self.duplicate else 'fake-'+str(index),
          'model':provider.MODEL,'provider':'OpenAI',
          'usage':{'cost':'.001','prompt_tokens':100,'completion_tokens':30,'total_tokens':130,'is_byok':False},
          'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':canonical(action)}}]})


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.work=self.root/'work';self.work.mkdir();(self.work/'collective_lab').mkdir()
        (self.work/'collective_lab/a.py').write_text('value=1\n')
        (self.work/'TASK.md').write_text('Fix the task');(self.work/'ACCEPTANCE_CONTRACT.md').write_text('Preserve behavior')
        self.j=legacy.Journal(self.root/'events');self.wallet=Wallet(self.j)
        self.plan={'source_sha256':{},'workspace_manifest':{'base_commit':'fake','base_files_sha256':{}}}
    def tearDown(self):self.j.close();self.tmp.cleanup()
    def attempt(self,fake,condition='solo',suffix='result'):
        with patch.object(engine.isolation,'final_score',return_value={'accepted':False,'status':'rejected'}):
            return engine.attempt(self.work,'M04',condition,fake,self.wallet,self.j,self.plan,self.root/suffix)

    def test_endpoint_and_route_price_guard(self):
        raw=(PACKAGE/'provider_snapshot.json').read_text();provider.validate_endpoint(raw)
        catalog=json.loads(raw)
        e=next(e for e in catalog['data']['endpoints'] if e['tag']=='openai');e['pricing']['completion']='.001'
        with self.assertRaisesRegex(ValueError,'PRICE_CEILING'):provider.validate_endpoint(json.dumps(catalog))
        request=provider.payload([{'role':'user','content':'text'}])
        self.assertFalse(request['provider']['allow_fallbacks']);self.assertEqual(request['provider']['only'],['openai'])
        self.assertNotIn('tools',request);self.assertNotIn('plugins',request)

    def test_byte_quote_and_real_usage_validation(self):
        request=provider.payload([{'role':'user','content':'é'*50}]);q=provider.quote(request)
        self.assertGreater(q['prompt'],len(canonical(request).encode()))
        body=json.loads(Fake().request('chat/completions',request))
        self.assertEqual(provider.receipt(body)['tokens'],130)
        for key,value in [('prompt_tokens',True),('total_tokens',131),('is_byok',True),('cost',None)]:
            broken=copy.deepcopy(body);broken['usage'][key]=value
            with self.assertRaises((ValueError,KeyError,ArithmeticError)):provider.receipt(broken)

    def test_global_ceiling_and_attempt_limit(self):
        # Nine other attempts may spend .30 each; the tenth shares the remaining .30.
        self.wallet.spent=legacy.money('2.95');self.wallet.begin('a')
        q={'prompt':10,'output':10,'tokens':20,'dollars':'.06'}
        with self.assertRaisesRegex(ValueError,'DOLLAR_LIMIT'):self.wallet.reserve('a',q)
        self.wallet.spent=legacy.money(0);self.wallet.attempts['a']['spent']=legacy.money('.29')
        with self.assertRaisesRegex(ValueError,'DOLLAR_LIMIT'):self.wallet.reserve('a',q)
        self.assertEqual(self.wallet.attempts['a']['calls'],0)

    def test_duplicate_across_attempts_blocks_campaign(self):
        q={'prompt':100,'output':100,'tokens':200,'dollars':'.01'}
        receipt={'id':'same','cost':'.001','prompt':10,'output':10,'tokens':20}
        self.wallet.begin('a');self.wallet.reserve('a',q);self.wallet.settle('a',receipt)
        self.wallet.begin('b');self.wallet.reserve('b',q)
        with self.assertRaisesRegex(ValueError,'RECEIPT_IDENTITY'):self.wallet.settle('b',receipt)
        with self.assertRaisesRegex(ValueError,'CAMPAIGN_UNRESOLVED'):self.wallet.begin('c')
        self.assertIsNotNone(self.wallet.summary()['unresolved'])

    def test_timeout_never_retries_and_keeps_reservation(self):
        fake=Fake(timeout=True);result=self.attempt(fake)
        self.assertEqual(result['status'],'stopped');self.assertEqual(len(fake.posts),1)
        self.assertIsNotNone(self.wallet.pending)

    def test_invalid_action_is_settled_and_can_be_corrected(self):
        fake=Fake([{'kind':'shell','command':'bad'},{'kind':'finish'}]);result=self.attempt(fake)
        self.assertEqual(result['status'],'submitted');self.assertEqual(str(self.wallet.spent),'0.002')
        self.assertIn('ACTION_SCOPE',fake.posts[1]['messages'][-1]['content'])
        self.assertEqual(result['score']['status'],'rejected')

    def test_team_private_contexts_and_addressed_messages(self):
        fake=Fake([{'kind':'message','to':'reviewer','text':'check receipt identity'},
                   {'kind':'message','to':'integrator','text':'reviewer finding'}, {'kind':'finish'}])
        result=self.attempt(fake,'team');self.assertEqual(result['status'],'submitted')
        reviewer=canonical(fake.posts[1]['messages']);integrator=canonical(fake.posts[2]['messages'])
        self.assertIn('check receipt identity',reviewer)
        self.assertIn('reviewer finding',integrator);self.assertNotIn('check receipt identity',integrator)
        self.assertEqual(self.wallet.attempts['M04_team']['calls'],3)

    def test_reviewer_cannot_edit_and_replace_requires_exact_match(self):
        action={'kind':'replace','path':'collective_lab/a.py','old':'value=1','new':'value=2'}
        with self.assertRaisesRegex(ValueError,'REVIEWER'):engine.execute(self.work,'reviewer','team',action,{},60)
        engine.execute(self.work,'solo','solo',action,{},60)
        with self.assertRaisesRegex(ValueError,'NOT_UNIQUE'):engine.execute(self.work,'solo','solo',action,{},60)
        with self.assertRaises(ValueError):engine.execute(self.work,'solo','solo',{'kind':'read','path':'../secrets'}, {},60)

    def test_overcharge_retains_raw_response_and_pending(self):
        fake=Fake();original=fake.request
        def over(path,payload=None,timeout=60):
            raw=original(path,payload,timeout)
            if payload is not None:
                obj=json.loads(raw);obj['usage']['cost']='.40';return json.dumps(obj)
            return raw
        fake.request=over;result=self.attempt(fake)
        self.assertIn('RESERVATION_EXCEEDED',result['error']);self.assertIsNotNone(self.wallet.pending)
        self.assertEqual(self.wallet.summary()['unresolved']['reported_charge_usd'],'0.40')
        rows=[json.loads(s)['event'] for s in (self.root/'events').read_text().splitlines()]
        self.assertTrue(any(e['kind']=='provider_response' and '.40' in e['raw'] for e in rows))

    def test_source_drift_stops_before_provider(self):
        self.plan['source_sha256']={'maintenance_tasks/20261210/runner_v2/PROMPT.txt':'wrong'}
        fake=Fake();result=self.attempt(fake)
        self.assertIn('SOURCE_CHANGED',result['error']);self.assertEqual(fake.posts,[])

    def test_reservation_cannot_exceed_remaining_tokens_or_calls(self):
        self.wallet.begin('a');a=self.wallet.attempts['a'];a['tokens']=59999
        q={'prompt':1,'output':1,'tokens':2,'dollars':'.0001'}
        with self.assertRaisesRegex(ValueError,'RESOURCE_LIMIT'):self.wallet.reserve('a',q)
        a['tokens']=0;a['calls']=40
        with self.assertRaisesRegex(ValueError,'RESOURCE_LIMIT'):self.wallet.reserve('a',q)

    def test_unknown_subtier_is_rejected(self):
        catalog=json.loads((PACKAGE/'provider_snapshot.json').read_text())
        entry=copy.deepcopy(catalog['data']['endpoints'][0]);entry['tag']='openai/new-tier'
        catalog['data']['endpoints'].append(entry)
        with self.assertRaisesRegex(ValueError,'UNRECOGNIZED_PROVIDER_SUBTIER'):provider.validate_endpoint(json.dumps(catalog))

    def test_attempt_elapsed_is_frozen_on_end(self):
        self.wallet.begin('a');self.wallet.end('a')
        first=self.wallet.summary()['attempts']['a']['elapsed_seconds']
        with patch('accounting.time.monotonic',return_value=10**12):
            self.assertEqual(self.wallet.summary()['attempts']['a']['elapsed_seconds'],first)

    def test_partial_attempt_is_not_mislabelled_unstarted(self):
        plan={'output':str(self.root/'supervised'),'workspace_manifest':{'workspaces':[{'task':'M04','condition':'solo','path':str(self.work)}]}}
        def interrupted(workspace,task,condition,transport,wallet,journal,plan,output):
            wallet.begin('M04_solo');raise OSError('injected artifact failure')
        with patch.object(campaign,'ORDER',[('M04','solo')]),patch.object(campaign,'validate_plan'),patch.object(legacy,'verify_workspace'),patch.object(campaign.isolation,'run',return_value={'exit_code':0,'output':'bounded-isolation-ok'}),patch.object(campaign,'attempt',side_effect=interrupted):
            result=campaign.supervise(plan,Fake(),'offline_fake_provider')
        self.assertEqual(result['status'],'stopped')
        self.assertEqual(result['outcomes'][0]['status'],'infrastructure_failure')
        self.assertEqual(result['not_started'],[])

    def test_zero_billing_missing_and_incomplete_output(self):
        body=json.loads(Fake().request('chat/completions',{}));body['usage']['cost']=0
        self.assertEqual(provider.receipt(body)['cost'],'0')
        del body['usage']['cost']
        with self.assertRaises(KeyError):provider.receipt(body)
        body['choices'][0]['finish_reason']='length'
        with self.assertRaisesRegex(ValueError,'INCOMPLETE'):provider.action(body)

if __name__=='__main__':unittest.main(verbosity=2)
