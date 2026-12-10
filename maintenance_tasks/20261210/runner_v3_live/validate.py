"""Exercise release approval, preflight and full supervisor with fake HTTP responses."""
import argparse
import importlib.util
import io
import json
import math
from decimal import Decimal
from pathlib import Path
import re
import shutil
import sys
import unittest
from unittest.mock import patch
from common import ROOT,PACKAGE,ORDER,canonical,sha,legacy
import campaign
import provider
from test_launch import Tests

sys.path.append(str(PACKAGE.with_name('runner_v3')))
spec=importlib.util.spec_from_file_location('v3_fixture_helpers',PACKAGE.with_name('runner_v3')/'validate.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
TARGETS={'M01':('collective_lab/pilot_v16.py','class Wallet'),
         'M02':('collective_lab/distributed_pilot_v1.py','def analyze'),
         'M03':('evolutionary_lab/evidence.py','def append'),
         'M04':('evolutionary_lab/evidence.py','def verify_ledger'),
         'M05':('evolutionary_lab/outcomes.py','class FrozenOutcome')}


class FakeHTTP(provider.HTTP):
    offline_only=True
    def __init__(self,scripts):
        super().__init__('offline-placeholder-not-a-credential')
        self.scripts=scripts;self.indices={};self.requests=[]
    def request(self,path,payload=None,timeout=60):
        if path.startswith('models/'):return (PACKAGE/'provider_snapshot.json').read_text()
        if path=='credits':return canonical({'data':{'total_credits':10,'total_usage':0}})
        if path=='key':return canonical({'data':{'limit_remaining':10}})
        if path!='chat/completions':raise AssertionError(path)
        text=payload['messages'][1]['content']
        task=re.search(r'# (M0[1-5])',text).group(1)
        condition=re.search(r'Condition: (solo|team)',text).group(1)
        name=task+'_'+condition;index=self.indices.get(name,0)
        actions=self.scripts[name]
        action=actions[index] if index<len(actions) else {'kind':'note','text':'Offline incomplete-artifact fixture: retain this patch but deliberately do not submit.'}
        self.indices[name]=index+1;self.requests.append({'attempt':name,'payload':payload})
        content=canonical(action);prompt=math.ceil(len(canonical(payload).encode())/4)+256
        output=math.ceil(len(content.encode())/3)+32
        if output>4096:raise ValueError('SCRIPT_OUTPUT_TOO_LARGE')
        cost=Decimal(prompt)*Decimal('.000002')+Decimal(output)*Decimal('.00001')
        return canonical({'id':'offline-receipt-'+str(len(self.requests)), 'model':provider.MODEL,'provider':'OpenAI',
          'usage':{'prompt_tokens':prompt,'completion_tokens':output,'total_tokens':prompt+output,'cost':str(cost),'is_byok':False},
          'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':content}}]})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    stream=io.StringIO();unit=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    (out/'unit_tests.txt').write_text(stream.getvalue())
    if not unit.wasSuccessful():raise RuntimeError(stream.getvalue())
    manifest=json.loads(args.manifest.read_text());baseline=Path(manifest['baseline_path'])
    copied=json.loads(json.dumps(manifest))
    for item in copied['workspaces']:
        destination=out/'workspaces'/(item['task']+'_'+item['condition'])
        shutil.copytree(item['path'],destination);item['path']=str(destination)
    sys.path.insert(0,str(ROOT/'maintenance_tasks/20261209/acceptance'))
    from reference_variants import apply
    scripts={}
    for task,(path,needle) in TARGETS.items():
        reference=out/(task+'_reference');shutil.copytree(baseline,reference)
        (reference/'.MAINTENANCE_VALIDATION_ONLY').write_text('Evaluator fixture.\n')
        apply(task,reference,'good');edits=helpers.replacements(baseline,reference);shutil.rmtree(reference)
        for condition in ('solo','team'):
            name=task+'_'+condition;actions=helpers.trajectory(task,condition,edits)
            actions[:3]=[{'kind':'list','prefix':path.split('/')[0]+'/'},
                         {'kind':'search','text':needle,'prefix':path},
                         {'kind':'read','path':path,'offset':0,'length':1600}]
            if name in ('M03_solo','M05_team'):actions=actions[:-1]
            if name=='M04_team':actions=[{'kind':'message','to':'reviewer','text':'Original-code negative control.'},{'kind':'message','to':'integrator','text':'Submit unchanged original for negative control.'},{'kind':'finish'}]
            scripts[name]=actions
    release=campaign.prepare(copied,out/'campaign');path=out/'release.json'
    path.write_text(json.dumps(release,indent=2)+'\n')
    fake=FakeHTTP(scripts)
    # Any unexpected real HTTP request fails; no external network/credentials used.
    with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('VALIDATION_NETWORK_FORBIDDEN')):
        result=campaign.execute_release(path,sha(path),fake)
    assert result['status']=='complete',result['error']
    assert result['mode']=='paid_path_simulation' and result['new_paid_requests']==0
    assert result['accepted_by_condition']=={'solo':4,'team':3},result['accepted_by_condition']
    diagnostics={d['attempt']:d for d in result['secondary_diagnostics']}
    assert set(diagnostics)=={'M03_solo','M05_team'},diagnostics
    assert all(d['accepted'] for d in diagnostics.values())
    assert not result['secondary_changes_primary_score']
    rows=[json.loads(s)['event'] for s in (out/'campaign/events.jsonl').read_text().splitlines()]
    closed=next(i for i,e in enumerate(rows) if e['kind']=='primary_phase_closed')
    assert not any(e['kind']=='provider_request' for e in rows[closed:])
    assert all(i>closed for i,e in enumerate(rows) if e['kind']=='secondary_diagnostic')
    try:campaign.execute_release(path,sha(path),fake)
    except (FileExistsError,ValueError):pass
    else:raise AssertionError('CONSUMED_RELEASE_REUSED')
    for w in manifest['workspaces']:legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    summary={'schema':'maintenance-v3-live-validation-v1','unit_tests_passed':unit.testsRun,
             'complete_supervisor_attempts':10,'submitted_positive_controls':7,'submitted_negative_controls':1,
             'unsubmitted_diagnostic_positive_controls':2,'primary_accepted':result['accepted_by_condition'],
             'primary_unchanged_by_secondary':True,'no_provider_requests_after_primary_closed':True,
             'simulated_model_requests':len(fake.requests),'new_paid_requests':0,'model_attempts':0,
             'pristine_launch_workspaces_verified':True,'source_sha256':campaign.sources(),
             'limitation':'Known reference patches and synthetic billing; no real model repair results.'}
    (out/'validation.json').write_text(json.dumps(summary,indent=2)+'\n')
    shutil.rmtree(out/'workspaces')
    print(canonical({k:v for k,v in summary.items() if k!='source_sha256'}))

if __name__=='__main__':main()
