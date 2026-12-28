"""V4 unit gates, with the second test's own order, ceiling and success rule."""
from decimal import Decimal
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch
from common import ROOT,PACKAGE,LIMITS,Stop,canonical,sha,legacy
import accounting
import campaign
import context
from context import Context,Store,encoded_size
import engine
import evidence
import forgetful
import provider

V3=ROOT/'maintenance_tasks/20261210/runner_v3_live'
RUNS=('MAINTENANCE_REPAIR_CAMPAIGN_20261210','MAINTENANCE_V3_LIVE_CAMPAIGN_20261228')
OK={'exit_code':0,'output':'OK','timeout':False}


class Script(provider.HTTP):
    """Fake provider returning fixed reply texts; the last one repeats."""
    offline_only=True
    def __init__(self,replies,credits=10,scale=1,extra_prompt=0):
        self.replies=replies;self.credits=credits;self.scale=scale;self.extra=extra_prompt;self.paths=[];self.posts=[]
    def request(self,path,payload=None,timeout=60):
        self.paths.append(path)
        if path.startswith('models/'):return (PACKAGE/'provider_snapshot.json').read_text()
        if path=='credits':return canonical({'data':{'total_credits':self.credits,'total_usage':0}})
        if path=='key':return canonical({'data':{'limit_remaining':10}})
        self.posts.append(payload);reply=self.replies[min(len(self.posts),len(self.replies))-1]
        body=forgetful.body(len(self.posts),payload,reply if isinstance(reply,str) else canonical(reply),provider.MODEL,self.scale)
        body['usage']['prompt_tokens']+=self.extra;body['usage']['total_tokens']+=self.extra
        return canonical(body)


class Base(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.w=self.root/'work'
        for folder in ('collective_lab','evolutionary_lab','tests'):(self.w/folder).mkdir(parents=True)
        (self.w/'TASK.md').write_text('# M05\ntask');(self.w/'ACCEPTANCE_CONTRACT.md').write_text('contract');(self.w/'pyproject.toml').write_text('p')
        (self.w/'collective_lab/a.py').write_text(''.join(f'line_{i} = {i}\n' for i in range(900)))
        (self.w/'collective_lab/u.py').write_text(''.join(f'é🙂_{i} = "ü"\n' for i in range(500)))
        self.manifest={'base_commit':'t','base_files_sha256':{str(p.relative_to(self.w)):sha(p) for p in self.w.rglob('*.py')},'workspaces':[]}
        self.n=0
    def tearDown(self):self.temp.cleanup()
    def attempt(self,transport,**options):
        self.n+=1;out=self.root/f'run{self.n}';out.mkdir();journal=legacy.Journal(out/'events.jsonl');wallet=accounting.Wallet(journal)
        with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('NETWORK_FORBIDDEN')),\
             patch.object(engine.isolation,'public_tests',return_value=OK),patch.object(engine.isolation,'final_score',return_value={'accepted':False,'status':'rejected'}):
            outcome=engine.attempt(self.w,'M05','solo',transport,wallet,journal,{'workspace_manifest':self.manifest,'source_sha256':{}},out/'attempt',**options)
        journal.close();rows=[json.loads(l)['event'] for l in (out/'events.jsonl').read_text().splitlines()]
        return outcome,wallet,rows


class Gate1MoneyAndIsolation(Base):
    def test_frozen_v3_and_shared_parts_unchanged(self):
        for name in ('isolation.py','evidence.py','provider_snapshot.json'):self.assertEqual((PACKAGE/name).read_bytes(),(V3/name).read_bytes(),name)
        for name in ('MAINTENANCE_V3_LIVE_20261210_FREEZE.json','MAINTENANCE_CONTEXT_V3_FREEZE_20261210.json','MAINTENANCE_ACCEPTANCE_FREEZE_20261209.json','MAINTENANCE_RUNNER_FREEZE_20261209.json'):
            for f,h in json.loads((ROOT/'collective_runs'/name).read_text())['files_sha256'].items():self.assertEqual(sha(ROOT/f),h,f)
    def test_limits_model_and_routing(self):
        self.assertEqual(LIMITS,{'tokens':60000,'calls':40,'tools':60,'seconds':900,'dollars':'0.30'})
        self.assertEqual((campaign.CAMPAIGN_USD,campaign.ORDER),('0.90',[('M04','solo'),('M02','solo'),('M01','solo')]))
        p=provider.payload([]);self.assertEqual((p['model'],p['max_tokens'],p['reasoning']),('openai/gpt-6.1-sol',2048,{'effort':'low'}))
        self.assertFalse(p['provider']['allow_fallbacks']);self.assertEqual(p['provider']['max_price'],{'prompt':2,'completion':10,'request':0})
    def test_dollar_quote_keeps_v3_worst_case(self):
        request=provider.payload([{'role':'user','content':'x'*5000}]);q=provider.quote(request);size=len(canonical(request))
        self.assertEqual(q['prompt'],size+4096)
        self.assertEqual(Decimal(q['dollars']),Decimal(size+4096)*Decimal('.0000025')+2048*Decimal('.00001'))
        self.assertLess(q['tokens'],size+4096)
    def test_unknown_duplicate_and_oversized_charges_fail_closed(self):
        j=legacy.Journal(self.root/'j');w=accounting.Wallet(j);w.begin('a');q={'prompt':100,'output':100,'tokens':50,'dollars':'.01'}
        w.reserve('a',q)
        with self.assertRaisesRegex(ValueError,'UNRESOLVED'):w.begin('b')
        r={'id':'one','prompt':10,'output':10,'tokens':20,'cost':'.001'};w.settle('a',r);w.reserve('a',q)
        for bad,why in (({**r},'RECEIPT_IDENTITY'),({**r,'id':'two','cost':'.02'},'RESERVATION_EXCEEDED'),({**r,'id':'three','prompt':101},'RESERVATION_EXCEEDED')):
            with self.assertRaisesRegex(ValueError,why):w.settle('a',bad)
        self.assertIsNotNone(w.pending);j.close()
    def test_campaign_and_attempt_dollar_ceilings(self):
        j=legacy.Journal(self.root/'j');w=accounting.Wallet(j)
        for name,spent,total in (('a','.29','.29'),('b','.0','.895')):
            w.begin(name);w.attempts[name]['spent']=Decimal(spent);w.spent=Decimal(total)
            with self.assertRaisesRegex(Stop,'STOP_DOLLARS'):w.reserve(name,{'prompt':1,'output':1,'tokens':1,'dollars':'.02'})
        j.close()
    def test_paid_mode_needs_real_transport_fixed_context_and_gates(self):
        for options,why in (({'execution_mode':'paid'},'PAID_TRANSPORT'),({'execution_mode':'x'},'EXECUTION_MODE')):
            with self.assertRaisesRegex(ValueError,why):self.attempt(Script(['{}']),**options)
        with self.assertRaisesRegex(ValueError,'PAID_CONTEXT_FIXED'):self.attempt(provider.HTTP('placeholder'),execution_mode='paid',make_context=lambda p:None)
        plan={'output':str(self.root/'o'),'gates':None}
        with self.assertRaisesRegex(ValueError,'GATES_NOT_PASSED'):campaign.supervise(plan,provider.HTTP('placeholder'),'paid',campaign.plan_digest(plan))
        with self.assertRaisesRegex(ValueError,'APPROVAL_DIGEST'):campaign.supervise(plan,provider.HTTP('placeholder'),'paid','wrong')
        with self.assertRaisesRegex(ValueError,'GATES_SOURCE_CHANGED'):campaign.check_gates({'schema':'maintenance-v4-second-gates-v1','all_gates_pass':True,'source_sha256':{}})
        self.assertFalse((self.root/'o').exists())
    def test_release_digest_output_and_credit_checks(self):
        plan={'output':str(self.root/'o')};path=self.root/'r.json';path.write_text(json.dumps(plan,indent=2)+'\n');t=Script(['{}'])
        with self.assertRaisesRegex(ValueError,'APPROVAL_DIGEST'):campaign.execute_release(path,'wrong',t)
        self.assertEqual(t.paths,[])
        with patch.object(campaign,'validate_plan'),patch.object(campaign,'supervise') as run:
            with self.assertRaisesRegex(ValueError,'INSUFFICIENT_CREDIT'):campaign.execute_release(path,sha(path),Script(['{}'],credits=.5))
            (self.root/'o').mkdir()
            with self.assertRaises(FileExistsError):campaign.execute_release(path,sha(path),t)
            run.assert_not_called()
    def test_price_guard(self):
        raw=json.loads((PACKAGE/'provider_snapshot.json').read_text());provider.validate_endpoint(json.dumps(raw))
        next(e for e in raw['data']['endpoints'] if e['tag']=='openai')['pricing']['prompt']='0.000003'
        with self.assertRaisesRegex(ValueError,'PRICE_CEILING'):provider.validate_endpoint(json.dumps(raw))
    def outcome(self,task,status,accepted=False,kind=None,score='x',**detail):
        return {'attempt':task+'_solo','status':status,'error':'e','error_kind':kind,'score':{'accepted':accepted,'status':score,**detail}}
    def test_success_rule_table(self):
        import itertools
        want={():'STOP',('M04',):'SMALL_FIXES_ONLY',('M02',):'MIXED_STOP_EXPANDING',('M01',):'MIXED_STOP_EXPANDING'}
        for wins in itertools.chain.from_iterable(itertools.combinations(('M04','M02','M01'),n) for n in range(4)):
            for lost in ({'status':'submitted','score':'rejected'},{'status':'stopped','kind':'allowance'}):
                got=campaign.decide([self.outcome(t,'submitted',True) if t in wins else self.outcome(t,**lost) for t in ('M04','M02','M01')])
                self.assertEqual(got['decision'],want.get(wins,'TEST_ON_NEW_BUGS'),wins)
        partial=campaign.decide([self.outcome('M04','submitted',True),self.outcome('M02','stopped',kind='infrastructure')])
        self.assertEqual((partial['decision'],partial['accepted'],partial['to_replace_once_with_new_approval']),('INCOMPLETE',['M04_solo'],['M02_solo','M01_solo']))
        unscored=campaign.decide([self.outcome('M04','submitted',score='evaluation_error'),self.outcome('M02','submitted',True),self.outcome('M01','submitted',True)])
        self.assertEqual((unscored['decision'],unscored['to_score_offline'],unscored['to_replace_once_with_new_approval']),('INCOMPLETE',['M04_solo'],[]))
    def test_rejected_repairs_name_every_check(self):
        good={'failed_tests':[],'errored_tests':[]};ran={'exit_code':0,'timeout':False,'output':'Ran 38 tests\nOK'}
        broken={'exit_code':1,'timeout':False,'output':'FAIL: test_a (tests.x.T.test_a)\nERROR: test_b (tests.y.T.test_b)\nRan 38 tests'}
        rows=campaign.rejected_repairs([self.outcome('M04','submitted',score='rejected',acceptance={'failed_tests':['M04.one'],'errored_tests':['M04.two']},regression=ran),
            self.outcome('M02','submitted',score='rejected',acceptance=good,regression=broken),self.outcome('M01','stopped',kind='allowance')])
        self.assertEqual([r['attempt'] for r in rows],['M04_solo','M02_solo'])
        self.assertEqual((rows[0]['failed_task_checks'],rows[0]['errored_task_checks'],rows[0]['failed_regression_tests']),(['M04.one'],['M04.two'],[]))
        self.assertEqual(rows[1]['failed_regression_tests'],['test_a (tests.x.T.test_a)','test_b (tests.y.T.test_b)'])
        late=campaign.rejected_repairs([self.outcome('M01','submitted',score='rejected',acceptance=good,regression={**ran,'timeout':True,'exit_code':-9})])
        self.assertEqual(late[0]['failed_regression_tests'],['regression run timed out'])
    def test_runtime_is_byte_identical_to_v4(self):
        for name in ('context.py','engine.py','provider.py','accounting.py','evidence.py','isolation.py','PROMPT.txt','provider_snapshot.json','forgetful.py','cell.py'):
            self.assertEqual((PACKAGE/name).read_bytes(),(PACKAGE.with_name('runner_v4')/name).read_bytes(),name)


class Gate2Store(Base):
    seed=4
    def check(self,store):
        """Every stored byte equals the current file, exactly once."""
        held={}
        for c in store.chunks:
            data=(self.w/c['path']).read_bytes();self.assertEqual(data[c['start']:c['start']+len(c['data'])],c['data'])
            for i in range(c['start'],c['start']+len(c['data'])):
                self.assertNotIn((c['path'],i),held);held[c['path'],i]=1
        canonical(store.render())
    def turn(self,c,action):
        result=engine.execute(self.w,action,60);return c.append(canonical(action),action,result,self.w)
    def test_random_lookups_and_edits_never_duplicate_or_go_stale(self):
        rng=random.Random(self.seed);edits=0
        for trial in range(12):
            c=Context([{'role':'user','content':'t'}])
            for step in range(40):
                path=rng.choice(['collective_lab/a.py','collective_lab/u.py']);data=(self.w/path).read_bytes()
                starts=[0]+[i+1 for i,b in enumerate(data[:-1]) if b==10];start=rng.choice(starts);roll=rng.random()
                if roll<.6:self.turn(c,{'kind':'read','path':path,'offset':start,'length':rng.randint(50,1800)})
                elif roll<.8:self.turn(c,{'kind':'search','text':rng.choice(['line_1','ü','line_77','none']),'prefix':'collective_lab/','offset':rng.choice([0,8])})
                else:
                    # Three whole lines are unique here; the replacement may be longer, shorter or empty.
                    stop=start
                    for _ in range(3):stop=data.find(b'\n',stop)+1 or len(data)
                    old=data[start:stop].decode();new=rng.choice(['',f'edit_{trial}_{step}_é = 1\n',old+f'more_{trial}_{step} = "🙂"\n'*rng.randint(1,60)])
                    if roll>.98:self.turn(c,{'kind':'write','path':path,'content':data.decode()+f'# {step}\n'})
                    elif data.count(old.encode())==1:self.turn(c,{'kind':'replace','path':path,'old':old,'new':new});edits+=1
                self.check(c.store);self.assertLessEqual(encoded_size(c.store.render()),context.EVIDENCE_BYTES)
        self.assertGreater(edits,20)
    def test_repeat_is_flagged_and_evicted_text_is_served_again(self):
        c=Context([]);read={'kind':'read','path':'collective_lab/a.py','offset':0,'length':1800}
        self.assertEqual(self.turn(c,read)['evidence'],'Added to evidence.');self.assertIn('ALREADY SHOWN',self.turn(c,read)['evidence'])
        for i in range(1,8):self.turn(c,{**read,'offset':1800*i})
        view=c.store.render();self.assertIn('collective_lab/a.py bytes 0-1800',view['removed_reread_if_needed'])
        self.assertEqual(self.turn(c,read)['evidence'],'Added to evidence.')
        self.assertNotIn('collective_lab/a.py bytes 0-1800',c.store.render()['removed_reread_if_needed'])
        search={'kind':'search','text':'line_5','prefix':'collective_lab/','offset':0}
        self.turn(c,search);self.assertIn('ALREADY SHOWN',self.turn(c,search)['evidence'])
    def test_latest_lookup_is_never_evicted(self):
        c=Context([])
        for i in range(12):
            self.turn(c,{'kind':'read','path':'collective_lab/a.py','offset':1000*i,'length':1000})
            self.assertTrue(c.store.covers('collective_lab/a.py',1000*i,1000*i+900))
        hits=evidence.search(self.w,{'text':'line_8','prefix':'collective_lab/'})['matches'];self.turn(c,{'kind':'search','text':'line_8','prefix':'collective_lab/'})
        for h in hits:self.assertTrue(c.store.covers(h['path'],h['byte_offset'],h['byte_offset']+len(h['excerpt'])))
    def test_edit_updates_text_drops_stale_lookups_and_shows_change(self):
        c=Context([]);self.turn(c,{'kind':'search','text':'line_3','prefix':'collective_lab/a.py'});self.turn(c,{'kind':'search','text':'zzz','prefix':'tests/'})
        self.turn(c,{'kind':'read','path':'collective_lab/a.py','offset':0,'length':1800})
        shown=self.turn(c,{'kind':'replace','path':'collective_lab/a.py','old':'line_9 = 9\n','new':'line_9 = "changed"\nextra = 1\n'})
        text=canonical(c.store.render());self.assertIn('extra = 1',text);self.assertNotIn('line_9 = 9\\n',text);self.check(c.store)
        self.assertNotIn(('search','line_3','collective_lab/a.py',0),c.store.queries);self.assertIn(('search','zzz','tests/',0),c.store.queries)
        self.assertEqual(shown['evidence'],'Updated to the current source.')
    def test_long_run_keeps_request_plan_and_index_bounded(self):
        c=Context([{'role':'user','content':'x'*8000}]);billing={'tokens':0,'calls':0,'spent':Decimal(0)}
        for i in range(39):
            self.turn(c,{'kind':'read','path':'collective_lab/a.py','offset':(i*437)%12000,'length':1800,'plan':'é'*900})
            request,_,info=c.select(billing);self.assertLessEqual(info['request_bytes'],20000);self.assertLessEqual(encoded_size(c.plan),300)
            self.assertIn('é'*20,json.loads(request['messages'][1]['content'])['your_plan'])
        self.turn(c,{'kind':'list','prefix':'tests/'});self.assertEqual(c.plan,'')


class Gate3Reserve(Base):
    def test_every_v2_and_v3_receipt_fits(self):
        calls=0
        for run in RUNS:
            size=None
            for line in (ROOT/'collective_runs'/run/'events.jsonl').read_text().splitlines():
                e=json.loads(line)['event']
                if e['kind']=='provider_request':size=len(canonical(e['payload']).encode())
                if e['kind']=='provider_response':
                    u=json.loads(e['raw'])['usage'];calls+=1
                    self.assertLessEqual(u['prompt_tokens'],-(-size//3));self.assertLessEqual(u['completion_tokens'],2048)
        self.assertEqual(calls,275)
    def test_call_over_estimate_is_settled_then_stops_only_when_over_allowance(self):
        read={'kind':'read','path':'collective_lab/a.py'}
        outcome,wallet,rows=self.attempt(Script([read],extra_prompt=3500));a=wallet.attempts['M05_solo']
        self.assertEqual(outcome['error'],'STOP_TOKENS');self.assertIsNone(wallet.pending)
        self.assertEqual(sum(e['kind']=='settled' for e in rows),a['calls'])
        over=[e for e in rows if e['kind']=='settled'];held=[e for e in rows if e['kind']=='reserved']
        self.assertTrue(any(s['tokens']>r['tokens'] for s,r in zip(over,held)));self.assertGreater(a['calls'],1)
    def test_over_allowance_after_settlement(self):
        j=legacy.Journal(self.root/'j');w=accounting.Wallet(j);w.begin('a');w.attempts['a']['tokens']=59000
        w.reserve('a',{'prompt':5000,'output':2048,'tokens':900,'dollars':'.05'});w.settle('a',{'id':'x','prompt':3000,'output':50,'tokens':3050,'cost':'.01'})
        self.assertIsNone(w.pending);self.assertEqual(w.spent,Decimal('.01'))
        with self.assertRaisesRegex(Stop,'STOP_TOKENS'):w.tool('a')
        j.close()


class Gate6BadBehaviour(Base):
    search={'kind':'search','text':'line_1','prefix':'collective_lab/'}
    def test_repeated_search_ends_on_its_own_message(self):
        outcome,wallet,rows=self.attempt(Script([self.search]))
        self.assertIn(outcome['error'],('STOP_CALLS','STOP_TOKENS'));self.assertEqual((outcome['error_kind'],outcome['score']['accepted']),('allowance',False))
        self.assertTrue(all('ALREADY SHOWN' in e['shown']['evidence'] for e in rows if e['kind']=='tool_result' and e is not next(x for x in rows if x['kind']=='tool_result')))
    def test_each_limit_has_its_own_message(self):
        with patch.dict(LIMITS,{'calls':3}):self.assertEqual(self.attempt(Script([self.search]))[0]['error'],'STOP_CALLS')
        with patch.dict(LIMITS,{'tools':3}):self.assertEqual(self.attempt(Script([self.search]))[0]['error'],'STOP_ACTIONS')
        with patch.dict(LIMITS,{'tokens':9000}):self.assertEqual(self.attempt(Script([self.search]))[0]['error'],'STOP_TOKENS')
        with patch.dict(LIMITS,{'seconds':0}):self.assertEqual(self.attempt(Script([self.search]))[0]['error'],'STOP_TIME')
        self.assertEqual(self.attempt(Script([self.search],scale=8))[0]['error'],'STOP_DOLLARS')
        (self.w/'TASK.md').write_text('x'*21000);t=Script([self.search])
        self.assertEqual(self.attempt(t)[0]['error'],'STOP_REQUEST_SIZE');self.assertEqual(t.posts,[])
    def test_several_actions_run_only_the_first(self):
        two=canonical(self.search)+'\n\n'+canonical({'kind':'finish'});outcome,_,rows=self.attempt(Script([two,{'kind':'finish'}]))
        actions=[e for e in rows if e['kind']=='action'];self.assertEqual([(a['action']['kind'],a['ignored_extra_actions']) for a in actions],[('search',1),('finish',0)])
        self.assertEqual(outcome['status'],'submitted')
    def test_bad_replies_are_charged_errors_and_never_edit(self):
        bad=['not json','[]','{"kind":"list"} stray {"kind":"finish"}',{'kind':'read','path':'collective_lab/a.py','length':16000},{'kind':'read','path':'../x'},
             {'kind':'replace','path':'collective_lab/a.py','old':'line_1','new':'y'},{'kind':'replace','path':'tests/t.py','old':'a','new':'b'},{'kind':'message','to':'x','text':'y'},{'plan':1},{'kind':'finish'}]
        before=sha(self.w/'collective_lab/a.py');outcome,wallet,rows=self.attempt(Script(bad))
        results=[e['result'] for e in rows if e['kind']=='tool_result'];self.assertEqual(['action_error' in r for r in results],[True]*9+[False])
        self.assertEqual(sha(self.w/'collective_lab/a.py'),before);self.assertEqual(wallet.attempts['M05_solo']['calls'],10);self.assertIsNone(wallet.pending)
    def test_failed_edits_forever_stop_cleanly(self):
        outcome,_,rows=self.attempt(Script([{'kind':'replace','path':'collective_lab/a.py','old':'absent','new':'y'}]))
        self.assertIn(outcome['error'],('STOP_CALLS','STOP_TOKENS'));self.assertTrue(all('NOT_UNIQUE' in e['result']['action_error'] for e in rows if e['kind']=='tool_result'))

if __name__=='__main__':unittest.main(verbosity=2)
