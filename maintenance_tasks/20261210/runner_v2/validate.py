"""Full offline campaign plus real isolated negative/positive scoring controls."""
import argparse
import io
import json
from pathlib import Path
import shutil
import sys
import unittest
from common import ROOT,PACKAGE,ORDER,legacy,sha
import campaign
import isolation
from test_v2 import Tests,Fake


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    manifest=json.loads(args.manifest.read_text())
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    (output/'unit_tests.txt').write_text(stream.getvalue())
    if not result.wasSuccessful():raise RuntimeError(stream.getvalue())
    work=Path(manifest['workspaces'][0]['path'])
    canary=output/'host-canary';canary.write_text('offline boundary marker')
    code="""import os,socket,errno
from pathlib import Path
assert not Path(CANARY).exists()
assert not Path('/home/peter').exists()
assert not Path('/evaluator').exists()
assert not os.environ.get('OPENROUTER_API_KEY')
s=socket.socket();s.settimeout(.1);assert s.connect_ex(('1.1.1.1',443))!=0
for path,limit in (('/tmp',64*1024**2),('/work',192*1024**2)):
 v=os.statvfs(path);assert v.f_blocks*v.f_frsize<=limit
full=False
try:
 for i in range(80):Path('/tmp/f'+str(i)).write_bytes(b'x'*1048576)
except OSError as e:full=e.errno==errno.ENOSPC
assert full
print('isolation-and-storage-quota-ok')
""".replace('CANARY',repr(str(canary)))
    boundary=isolation.run(work,['-c',code],timeout=30)
    if boundary['exit_code'] or 'quota-ok' not in boundary['output']:raise RuntimeError(str(boundary))
    timeout=isolation.run(work,['-c','import time;time.sleep(60)'],timeout=1)
    if not timeout['timeout']:raise RuntimeError('TIMEOUT_NOT_ENFORCED')
    (output/'isolation.json').write_text(json.dumps({'boundary':boundary,'timeout':timeout},indent=2)+'\n')
    actions=[]
    for task,condition in ORDER:
        actions.extend([{'kind':'finish'}] if condition=='solo' else [
            {'kind':'message','to':'reviewer','text':'Offline infrastructure check only; no repair.'},
            {'kind':'message','to':'integrator','text':'No repair attempted; submit original for negative control.'},
            {'kind':'finish'}])
    plan=campaign.prepare(manifest,output/'campaign')
    fake=Fake(actions);outcome=campaign.supervise(plan,fake,'offline_fake_provider')
    if outcome['status']!='complete' or len(outcome['outcomes'])!=10 or any(outcome['accepted_by_condition'].values()):
        raise RuntimeError('NEGATIVE_CAMPAIGN_CONTROL_FAILED: '+str(outcome.get('error')))
    for attempt in outcome['outcomes']:
        if attempt['status']!='submitted' or attempt['score']['status']!='rejected':raise RuntimeError('NEGATIVE_CONTROL_STATUS')
        score=attempt['score']
        if score['acceptance']['passed'] or score['regression']['exit_code']!=0 or 'Ran 38 tests' not in score['regression']['output']:
            raise RuntimeError('NEGATIVE_CONTROL_NOT_SPECIFIC')
    try:campaign.supervise(plan,Fake(actions),'offline_fake_provider')
    except FileExistsError:pass
    else:raise RuntimeError('OUTPUT_REUSED')
    control=output/'reference_control';shutil.copytree(work,control)
    (control/'.MAINTENANCE_VALIDATION_ONLY').write_text('Evaluator calibration only.\n')
    sys.path.insert(0,str(ROOT/'maintenance_tasks/20261209/acceptance'))
    from reference_variants import apply
    apply('M04',control,'good')
    positive=isolation.final_score(control,'M04')
    (output/'positive_control.json').write_text(json.dumps(positive,indent=2)+'\n')
    if not positive['accepted']:raise RuntimeError('POSITIVE_CONTROL_REJECTED')
    shutil.rmtree(control)  # Reference control never becomes a participant snapshot.
    for w in manifest['workspaces']:legacy.verify_workspace(Path(w['path']).resolve(),manifest,w['task'],w['condition'])
    summary={'unit_tests_passed':result.testsRun,'isolation_and_storage_quota_verified':True,
             'campaign_attempts':10,'all_originals_rejected':True,'positive_reference_accepted':True,
             'public_regression_executions':11*38,'provider_calls_simulated':len(fake.posts),
             'model_attempts':0,'new_paid_requests':0,'all_ten_workspaces_pristine':True,
             'source_sha256':campaign.sources()}
    (output/'validation.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='source_sha256'},indent=2))

if __name__=='__main__':main()
