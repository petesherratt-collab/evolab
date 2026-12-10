import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from common import PACKAGE,ROOT,sha,legacy
import campaign
import provider
import engine


class Transport:
    offline_only=True
    def __init__(self,credits=10):self.calls=[];self.credits=credits
    def request(self,path,payload=None,timeout=60):
        self.calls.append(path)
        if path.startswith('models/'):return (PACKAGE/'provider_snapshot.json').read_text()
        if path=='credits':return json.dumps({'data':{'total_credits':self.credits,'total_usage':0}})
        if path=='key':return json.dumps({'data':{'limit_remaining':10}})
        raise AssertionError('Unexpected model request')


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.plan={'output':str(self.root/'out')};self.path=self.root/'release.json'
        self.path.write_text(json.dumps(self.plan,indent=2)+'\n')
    def tearDown(self):self.temp.cleanup()

    def test_wrong_digest_prevents_any_transport_access(self):
        t=Transport()
        with self.assertRaisesRegex(ValueError,'APPROVAL_DIGEST'):
            campaign.execute_release(self.path,'wrong',t)
        self.assertEqual(t.calls,[])

    def test_canonical_plan_digest_matches_written_release(self):
        self.assertEqual(campaign.plan_digest(self.plan),sha(self.path))
        self.path.write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError,'NONCANONICAL'):
            campaign.execute_release(self.path,sha(self.path),Transport())

    def test_consumed_output_prevents_preflight_and_reuse(self):
        Path(self.plan['output']).mkdir();t=Transport()
        with patch.object(campaign,'validate_plan'),self.assertRaises(FileExistsError):
            campaign.execute_release(self.path,sha(self.path),t)
        self.assertEqual(t.calls,[])

    def test_credit_failure_prevents_supervisor(self):
        t=Transport(credits=1)
        with patch.object(campaign,'validate_plan'),patch.object(campaign,'supervise') as supervise:
            with self.assertRaisesRegex(ValueError,'INSUFFICIENT_CREDIT'):
                campaign.execute_release(self.path,sha(self.path),t)
            supervise.assert_not_called()
        self.assertNotIn('chat/completions',t.calls)

    def test_paid_and_simulated_modes_are_explicit(self):
        with self.assertRaisesRegex(ValueError,'PAID_TRANSPORT'):
            campaign.supervise(self.plan,Transport(),'paid',campaign.plan_digest(self.plan))
        with self.assertRaisesRegex(ValueError,'APPROVAL_DIGEST'):
            campaign.supervise(self.plan,Transport(),'paid_path_simulation','bad')
        with self.assertRaisesRegex(ValueError,'EXECUTION_MODE'):
            campaign.supervise(self.plan,Transport(),'invented')

    def test_unchanged_validated_components(self):
        for name in ('accounting.py','provider.py','isolation.py','context.py','evidence.py','PROMPT.txt'):
            self.assertEqual((PACKAGE/name).read_bytes(),(PACKAGE.with_name('runner_v3')/name).read_bytes(),name)
        old=(PACKAGE.with_name('runner_v3')/'engine.py').read_text()
        new=(PACKAGE/'engine.py').read_text()
        old=old.replace('plan,output):','plan,output,execution_mode="offline_fake_provider"):')
        old=old.replace("    if getattr(transport,'offline_only',False) is not True:raise ValueError('V3_OFFLINE_ONLY')", """    if execution_mode=='paid':
        if not isinstance(transport,provider.HTTP) or getattr(transport,'offline_only',False):raise ValueError('PAID_TRANSPORT_REQUIRED')
    elif execution_mode in ('offline_fake_provider','paid_path_simulation'):
        if getattr(transport,'offline_only',False) is not True:raise ValueError('OFFLINE_TRANSPORT_REQUIRED')
    else:raise ValueError('EXECUTION_MODE')""")
        self.assertEqual(old,new)

    def fixture(self):
        w=self.root/'work';(w/'collective_lab').mkdir(parents=True)
        (w/'collective_lab/a.py').write_text('old\n');(w/'TASK.md').write_text('task');(w/'ACCEPTANCE_CONTRACT.md').write_text('contract')
        item={'task':'M04','condition':'solo','path':str(w),'task_brief_sha256':sha(w/'TASK.md'),'acceptance_contract_sha256':sha(w/'ACCEPTANCE_CONTRACT.md')}
        manifest={'base_commit':'test','base_files_sha256':{'collective_lab/a.py':sha(w/'collective_lab/a.py')},'workspaces':[item]}
        plan={'output':str(self.root/'run'),'workspace_manifest':manifest,'source_sha256':{}}
        return w,item,manifest,plan

    def test_secondary_after_primary_and_never_promotes_score(self):
        w,item,manifest,plan=self.fixture()
        def unfinished(workspace,task,condition,transport,wallet,journal,plan,output,execution_mode):
            wallet.begin('M04_solo');output.mkdir()
            (workspace/'collective_lab/a.py').write_text('fixed\n')
            legacy.preserve_patch(workspace,manifest,output);wallet.end('M04_solo')
            return {'attempt':'M04_solo','status':'stopped','error':'CONTEXT_LIMIT','score':{'accepted':False,'status':'not_submitted'}}
        with patch.object(campaign,'validate_plan'),patch.object(campaign,'ORDER',[('M04','solo')]),patch.object(campaign,'attempt',side_effect=unfinished),patch.object(campaign.isolation,'run',return_value={'exit_code':0,'output':'bounded-isolation-ok'}),patch.object(campaign.isolation,'final_score',return_value={'accepted':True,'status':'accepted'}):
            result=campaign.supervise(plan,Transport(),'offline_fake_provider')
        self.assertEqual(result['accepted_by_condition']['solo'],0)
        self.assertTrue(result['secondary_diagnostics'][0]['accepted'])
        self.assertFalse(result['secondary_changes_primary_score'])
        kinds=[json.loads(s)['event']['kind'] for s in (Path(plan['output'])/'events.jsonl').read_text().splitlines()]
        self.assertLess(kinds.index('primary_phase_closed'),kinds.index('secondary_diagnostic'))

    def test_secondary_checks_saved_and_current_sources(self):
        w,item,m,plan=self.fixture();out=self.root/'artifact';out.mkdir()
        (w/'collective_lab/a.py').write_text('fixed\n');legacy.preserve_patch(w,m,out)
        patch_manifest=json.loads((out/'patch_manifest.json').read_text())
        campaign.verify_final_artifact(w,item,m,patch_manifest,out)
        (w/'collective_lab/a.py').write_text('changed after closure\n')
        with self.assertRaisesRegex(ValueError,'FINAL_ARTIFACT_CHANGED'):
            campaign.verify_final_artifact(w,item,m,patch_manifest,out)

if __name__=='__main__':unittest.main(verbosity=2)
