import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import runner as r


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.work=self.root/'work';self.work.mkdir()
        (self.work/'collective_lab').mkdir()
        (self.work/'collective_lab/a.py').write_text('value=1\n')

    def tearDown(self):
        self.temp.cleanup()

    def record(self, role='solo', kind='finish', **kwargs):
        return {'role':role,'reservation_usd':'.02','reservation_tokens':100,
                'receipt':{'id':'one','cost':'.01','input_tokens':20,'output_tokens':10},
                'action':{'kind':kind,**kwargs}}

    def test_solo_submission_and_durable_chain(self):
        result=r.replay(self.work,'solo',[self.record()],self.root/'out')
        self.assertEqual(result['status'],'submitted');self.assertEqual(result['new_paid_requests'],0)
        previous='0'*64
        for line in (self.root/'out/events.jsonl').read_text().splitlines():
            row=json.loads(line);digest=row.pop('hash')
            self.assertEqual(row['previous'],previous)
            self.assertEqual(hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':')).encode()).hexdigest(),digest)
            previous=digest
        with self.assertRaises(FileExistsError):r.replay(self.work,'solo',[],self.root/'out')

    def test_duplicate_receipt_retains_pending_and_blocks_edit(self):
        first=self.record(kind='read',path='collective_lab/a.py')
        second=self.record(kind='write',path='collective_lab/a.py',content='value=9')
        result=r.replay(self.work,'solo',[first,second],self.root/'out')
        self.assertEqual(result['status'],'stopped');self.assertIsNotNone(result['unresolved_reservation'])
        self.assertEqual((self.work/'collective_lab/a.py').read_text(),'value=1\n')
        self.assertEqual(result['simulated_cost_usd'],'0.01')

    def test_unknown_overcharge_and_invalid_usage_stop_before_action(self):
        for i,change in enumerate(({'cost':None},{'id':False},{'cost':'.03'},{'input_tokens':101},{'output_tokens':True},{'cost':'NaN'})):
            item=self.record();item['receipt'].update(change)
            result=r.replay(self.work,'solo',[item],self.root/f'o{i}')
            self.assertEqual(result['status'],'stopped');self.assertIsNotNone(result['unresolved_reservation'])
            self.assertEqual(result['tools'],0)

    def test_shared_budget_and_hard_limits(self):
        journal=r.Journal(self.root/'j');budget=r.Budget(journal)
        try:
            for i in range(3):
                budget.reserve('.10',20000)
                budget.settle({'id':str(i),'cost':'.10','input_tokens':10000,'output_tokens':10000})
            with self.assertRaisesRegex(ValueError,'BUDGET_LIMIT'):budget.reserve('.01',1)
            budget.tools=60
            with self.assertRaisesRegex(ValueError,'TOOL_LIMIT'):budget.tool()
            budget.started-=901
            with self.assertRaisesRegex(ValueError,'WALL_LIMIT'):budget.clock()
        finally:journal.close()

    def test_call_limit_and_pending_reservation(self):
        journal=r.Journal(self.root/'j');budget=r.Budget(journal)
        try:
            budget.reserve('.01',5)
            with self.assertRaisesRegex(ValueError,'UNRESOLVED'):budget.reserve('.01',5)
            budget.settle({'id':'a','cost':0,'input_tokens':0,'output_tokens':0})
            budget.calls=40
            with self.assertRaisesRegex(ValueError,'BUDGET_LIMIT'):budget.reserve(0,0)
        finally:journal.close()

    def test_team_role_order_review_and_submission(self):
        records=[self.record('implementer','message',to='reviewer',text='Inspect ledger boundary'),
                 self.record('reviewer','read',path='collective_lab/a.py'),self.record('integrator')]
        for i,item in enumerate(records):item['receipt']['id']=str(i)
        result=r.replay(self.work,'team',records,self.root/'ok')
        self.assertEqual(result['status'],'submitted');self.assertEqual(result['simulated_cost_usd'],'0.03')
        records[1]['action']={'kind':'write','path':'collective_lab/a.py','content':'bad'}
        result=r.replay(self.work,'team',records,self.root/'bad')
        self.assertIn('REVIEWER_WRITE_DENIED',result['error'])
        result=r.replay(self.work,'team',[self.record('solo')],self.root/'wrong')
        self.assertIn('ROLE_ORDER',result['error']);self.assertEqual(result['calls'],0)

    def test_path_and_test_scope(self):
        for name in ('../secret','/etc/passwd','.env','collective_runs/a','tests/x.py'):
            with self.assertRaises(ValueError):r.file_path(self.work,name,write=True)
        (self.work/'collective_lab/link.py').symlink_to('/etc/passwd')
        with self.assertRaisesRegex(ValueError,'SYMLINK'):r.file_path(self.work,'collective_lab/link.py')
        result=r.replay(self.work,'solo',[self.record(kind='test',module='os')],self.root/'out')
        self.assertIn('TEST_SCOPE',result['error'])

    def test_source_provenance_rejects_tampering(self):
        (self.work/'TASK.md').write_text('task');(self.work/'ACCEPTANCE_CONTRACT.md').write_text('contract')
        sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        manifest={'workspaces':[{'task':'M01','condition':'solo','path':str(self.work),'task_brief_sha256':sha(self.work/'TASK.md'),'acceptance_contract_sha256':sha(self.work/'ACCEPTANCE_CONTRACT.md')}],
                  'base_files_sha256':{'collective_lab/a.py':sha(self.work/'collective_lab/a.py')}}
        r.verify_workspace(self.work,manifest,'M01','solo')
        (self.work/'collective_lab/a.py').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'NONPRISTINE'):r.verify_workspace(self.work,manifest,'M01','solo')

    def test_frozen_contract_and_saved_patch(self):
        manifest=json.loads((r.ROOT/'collective_runs/MAINTENANCE_REPAIR_WORKSPACES_20261209.json').read_text())
        r.check_frozen_inputs(manifest)
        manifest['base_commit']='wrong'
        with self.assertRaisesRegex(ValueError,'BASE_PROVENANCE'):r.check_frozen_inputs(manifest)
        output=self.root/'artifact';output.mkdir()
        r.preserve_patch(self.work,{'base_commit':'test','base_files_sha256':{}},output)
        self.assertEqual((output/'changed_sources/collective_lab/a.py').read_text(),'value=1\n')

    @unittest.skipUnless(os.environ.get('REPAIR_ISOLATION_TEST')=='1','explicit host isolation check')
    def test_real_isolation_and_disposable_writes(self):
        canary=self.root/'host-private';canary.write_text('do not expose')
        code=f'''import os,socket
from pathlib import Path
assert not Path({str(canary)!r}).exists()
assert not Path({str(r.ROOT / 'maintenance_tasks/20261209/acceptance/reference_variants.py')!r}).exists()
assert not os.environ.get('OPENROUTER_API_KEY')
s=socket.socket();s.settimeout(.2)
assert s.connect_ex(('1.1.1.1',443)) != 0
Path('collective_lab/a.py').write_text('sandbox-only')
print('boundaries-ok')
'''
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':'test-only-canary'}):
            result=r.isolated(self.work,['-c',code])
        self.assertEqual(result['exit_code'],0,result)
        self.assertIn('boundaries-ok',result['output'])
        self.assertEqual((self.work/'collective_lab/a.py').read_text(),'value=1\n')
        timeout=r.isolated(self.work,['-c','import time;time.sleep(30)'],timeout=.1)
        self.assertTrue(timeout['timeout'])

if __name__=='__main__':unittest.main(verbosity=2)
