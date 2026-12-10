"""Scripted complete repair trajectories with explicit synthetic usage assumptions."""
import argparse
import difflib
from decimal import Decimal
import io
import json
import math
from pathlib import Path
import shutil
import sys
import unittest
from common import ROOT,PACKAGE,canonical,legacy
from context import encoded_size
from accounting import Wallet
import campaign
import engine
import isolation
import provider
from test_v3 import Tests


class ScriptedProvider:
    offline_only=True
    def __init__(self,actions,input_divisor):
        self.actions=actions;self.input_divisor=input_divisor;self.posts=[]
    def request(self,path,payload=None,timeout=60):
        if path.startswith('models/'):return (PACKAGE/'provider_snapshot.json').read_text()
        assert path=='chat/completions'
        index=len(self.posts)
        if index>=len(self.actions):raise ValueError('SCRIPT_EXHAUSTED')
        self.posts.append(payload);content=canonical(self.actions[index])
        prompt=math.ceil(encoded_size(payload)/self.input_divisor)+256
        output=math.ceil(len(content.encode())/3)+32
        if output>4096:raise ValueError('SCRIPT_OUTPUT_TOO_LARGE')
        cost=Decimal(prompt)*Decimal('.000002')+Decimal(output)*Decimal('.00001')
        return canonical({'id':'offline-'+str(index),'model':provider.MODEL,'provider':'OpenAI',
          'usage':{'prompt_tokens':prompt,'completion_tokens':output,'total_tokens':prompt+output,'cost':str(cost),'is_byok':False},
          'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':content}}]})


def replacements(baseline,corrected):
    edits=[]
    for folder in ('collective_lab','evolutionary_lab'):
        for p in sorted((corrected/folder).rglob('*.py')):
            name=str(p.relative_to(corrected));before=(baseline/name).read_text();after=p.read_text()
            if before==after:continue
            a=before.splitlines(keepends=True);b=after.splitlines(keepends=True)
            selected=None
            for context in (3,6,12):
                groups=list(difflib.SequenceMatcher(None,a,b,autojunk=False).get_grouped_opcodes(context))
                candidates=[]
                for group in groups:
                    old=''.join(a[group[0][1]:group[-1][2]]);new=''.join(b[group[0][3]:group[-1][4]])
                    if not old or before.count(old)!=1:break
                    candidates.append({'kind':'replace','path':name,'old':old,'new':new})
                else:selected=candidates;break
            if selected is None:raise RuntimeError('NONUNIQUE_REFERENCE_DIFF')
            edits.extend(selected)
    return edits


def trajectory(task,condition,edits):
    path='collective_lab/pilot_v16.py' if task=='M01' else 'evolutionary_lab/evidence.py'
    needle='class Wallet' if task=='M01' else 'def verify_ledger'
    prefix=[{'kind':'list','prefix':path.split('/')[0]+'/'},
            {'kind':'search','text':needle,'prefix':path},
            {'kind':'read','path':path,'offset':0,'length':1600}]
    if condition=='solo':
        return prefix+[{'kind':'note','text':'Relevant source located; apply the fixture correction, run public tests, then submit.'}]+edits+[
            {'kind':'test','module':'tests.test_framework'},{'kind':'finish'}]
    actions=list(prefix);pending=list(edits);tested=False
    while True:
        role=legacy.ROLES['team'][len(actions)%3]
        if role=='reviewer':
            if not pending:
                actions.append({'kind':'test','module':'tests.test_framework'});tested=True
            else:actions.append({'kind':'message','to':'integrator','text':'Inspect the shared edit and preserve normal behavior; run regression tests before submission.'})
        elif pending:actions.append(pending.pop(0))
        elif role=='integrator' and tested:actions.append({'kind':'finish'});break
        else:actions.append({'kind':'note','text':'All scripted edits applied. Waiting for regression test and integrator submission.'})
    return actions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    stream=io.StringIO();tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    (out/'unit_tests.txt').write_text(stream.getvalue())
    if not tests.wasSuccessful():raise RuntimeError(stream.getvalue())
    manifest=json.loads(args.manifest.read_text());baseline=Path(manifest['baseline_path'])
    plan=campaign.prepare(manifest,out/'unused_campaign_output')
    sys.path.insert(0,str(ROOT/'maintenance_tasks/20261209/acceptance'))
    from reference_variants import apply
    fixtures={}
    for task in ('M01','M04'):
        reference=out/(task+'_reference');shutil.copytree(baseline,reference)
        (reference/'.MAINTENANCE_VALIDATION_ONLY').write_text('Calibration control only.\n')
        apply(task,reference,'good');fixtures[task]=replacements(baseline,reference)
        shutil.rmtree(reference)
    results=[]
    scenarios=[('M01',c,4) for c in ('solo','team')]+[('M04',c,d) for d in (4,2) for c in ('solo','team')]
    for task,condition,divisor in scenarios:
        label=f'{task}_{condition}_div{divisor}';workspace=out/(label+'_workspace')
        original=next(w for w in manifest['workspaces'] if w['task']==task and w['condition']==condition)
        shutil.copytree(original['path'],workspace)
        actions=trajectory(task,condition,fixtures[task]);fake=ScriptedProvider(actions,divisor)
        journal=legacy.Journal(out/(label+'_events.jsonl'));wallet=Wallet(journal)
        try:result=engine.attempt(workspace,task,condition,fake,wallet,journal,plan,out/label)
        finally:journal.close()
        rows=[json.loads(s)['event'] for s in (out/(label+'_events.jsonl')).read_text().splitlines()]
        errors=[e['result'] for e in rows if e['kind']=='tool_result' and isinstance(e['result'],dict) and 'action_error' in e['result']]
        selection=[e for e in rows if e['kind']=='context_selected']
        summary={'scenario':label,'input_usage_assumption':f'ceil(serialized request bytes / {divisor}) + 256',
                 'status':result['status'],'error':result['error'],'accepted':result['score']['accepted'],
                 'calls':len(fake.posts),'script_actions':len(actions),'action_errors':errors,
                 'max_request_bytes':max(e['request_bytes'] for e in selection),
                 'omitted_turns_max':max(e['omitted_turns'] for e in selection),
                 'billing_simulated':wallet.summary()}
        results.append(summary);print(canonical(summary),flush=True)
        shutil.rmtree(workspace)
    negative=isolation.final_score(Path(next(w['path'] for w in manifest['workspaces'] if w['task']=='M04' and w['condition']=='solo')),'M04')
    (out/'negative_control.json').write_text(json.dumps(negative,indent=2)+'\n')
    if negative['accepted'] or negative['status']!='rejected':raise RuntimeError('NEGATIVE_CONTROL_FAILED')
    for w in manifest['workspaces']:legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    report={'schema':'maintenance-v3-feasibility-v1','unit_tests_passed':tests.testsRun,'scenarios':results,
            'all_scenarios_pass':all(r['accepted'] and not r['action_errors'] and r['calls']==r['script_actions'] for r in results),
            'negative_control_rejected':True,'all_ten_new_workspaces_pristine':True,
            'new_paid_requests':0,'model_attempts':0,'source_sha256':campaign.sources(),
            'limitation':'Known reference edits and synthetic token usage test workflow feasibility, not model repair ability or future billing.'}
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['all_scenarios_pass']:raise RuntimeError('TRAJECTORY_CALIBRATION_FAILED')

if __name__=='__main__':main()
