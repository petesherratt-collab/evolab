"""Run one fixed task's external checks against a selected working copy.

This controls imports and blocks urllib in the test process. It is not an OS
security boundary for arbitrary untrusted patches. No provider keys are needed.
"""
import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--task',choices=('M01','M02','M03','M04','M05'),required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();root=args.workspace.resolve();args.output=args.output.resolve()
    if args.output.exists(): raise FileExistsError(args.output)
    if not (root/'collective_lab/distributed_pilot_v1.py').is_file():raise ValueError('INVALID_WORKSPACE')
    os.environ.pop('OPENROUTER_API_KEY',None)
    os.environ.pop('OPENAI_API_KEY',None)
    os.chdir(root);sys.path.insert(0,str(root))
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    path=Path(__file__).resolve().with_name('checks.py')
    spec=importlib.util.spec_from_file_location('maintenance_acceptance_checks',path)
    module=importlib.util.module_from_spec(spec)
    log=io.StringIO()
    with patch('urllib.request.urlopen',side_effect=RuntimeError('ACCEPTANCE_NETWORK_DISABLED')):
        spec.loader.exec_module(module)
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(getattr(module,args.task))
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    payload={'task':args.task,'tests_run':result.testsRun,'failures':len(result.failures),
             'errors':len(result.errors),'skipped':len(result.skipped),'passed':result.wasSuccessful(),
             'failed_tests':[test.id() for test,_ in result.failures],
             'errored_tests':[test.id() for test,_ in result.errors],'log':log.getvalue(),
             'new_paid_requests':0}
    with args.output.open('x') as stream:json.dump(payload,stream,indent=2);stream.write('\n')
    print(json.dumps({k:v for k,v in payload.items() if k!='log'}))
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
