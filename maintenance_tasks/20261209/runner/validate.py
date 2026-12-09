"""Host integration validation: no provider, credentials or repair solutions."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import runner


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    os.environ['REPAIR_ISOLATION_TEST']='1'
    import test_runner
    log=io.StringIO()
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(test_runner.RunnerTests))
    (out/'unit_tests.txt').write_text(log.getvalue())
    if not result.wasSuccessful() or result.skipped:raise RuntimeError(log.getvalue())
    package=Path(__file__).resolve().parent
    conditions=[]
    for condition in ('solo','team'):
        command=[sys.executable,'-B',str(package/'runner.py'),'--manifest',str(args.manifest.resolve()),'--task','M04','--condition',condition,'--script',str(package/f'{condition}_smoke.json'),'--output',str(out/condition)]
        process=subprocess.run(command,capture_output=True,text=True,timeout=450)
        if process.returncode:raise RuntimeError(process.stdout+process.stderr)
        outcome=json.loads((out/condition/'result.json').read_text())
        rows=[json.loads(line)['event'] for line in (out/condition/'events.jsonl').read_text().splitlines()]
        tests=[row['result'] for row in rows if row['kind']=='tool_result' and isinstance(row['result'],dict) and 'exit_code' in row['result']]
        if len(tests)!=3 or any(t['exit_code']!=0 or t['timeout'] for t in tests):raise RuntimeError(str(tests))
        patch=json.loads((out/condition/'patch_manifest.json').read_text())
        if patch['changed_sources_sha256']:raise RuntimeError('SMOKE_TEST_CHANGED_SOURCE')
        conditions.append({'condition':condition,'status':outcome['status'],'public_test_modules_passed':3,'new_paid_requests':0,'source_changes':0})
    manifest=json.loads(args.manifest.read_text())
    for item in manifest['workspaces']:
        runner.verify_workspace(Path(item['path']).resolve(),manifest,item['task'],item['condition'])
    summary={'mode':'offline_scripted','unit_tests_passed':result.testsRun,'unit_tests_skipped':len(result.skipped),'integration':conditions,'all_ten_workspaces_pristine':True,'new_paid_requests':0,'model_attempts':0,'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(package.iterdir()) if p.is_file()}}
    (out/'validation.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
