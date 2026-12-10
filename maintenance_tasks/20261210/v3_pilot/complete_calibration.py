"""Extend frozen v3 offline trajectories to M02, M03 and M05; never call a model."""
import argparse
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'maintenance_tasks/20261210/runner_v3'))
from common import legacy,canonical,sha
from accounting import Wallet
import importlib.util
spec=importlib.util.spec_from_file_location('v3_validation',ROOT/'maintenance_tasks/20261210/runner_v3/validate.py')
v3_validation=importlib.util.module_from_spec(spec);spec.loader.exec_module(v3_validation)
replacements=v3_validation.replacements;trajectory=v3_validation.trajectory;ScriptedProvider=v3_validation.ScriptedProvider
import campaign
import engine

TARGETS={'M02':('collective_lab/distributed_pilot_v1.py','def analyze'),
         'M03':('evolutionary_lab/evidence.py','def append'),
         'M05':('evolutionary_lab/outcomes.py','class FrozenOutcome')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    manifest=json.loads(args.manifest.read_text());baseline=Path(manifest['baseline_path'])
    plan=campaign.prepare(manifest,out/'unused_campaign')
    sys.path.insert(0,str(ROOT/'maintenance_tasks/20261209/acceptance'))
    from reference_variants import apply
    results=[]
    for task,(path,needle) in TARGETS.items():
        reference=out/(task+'_reference');shutil.copytree(baseline,reference)
        (reference/'.MAINTENANCE_VALIDATION_ONLY').write_text('Calibration only.\n')
        apply(task,reference,'good');edits=replacements(baseline,reference);shutil.rmtree(reference)
        for condition in ('solo','team'):
            name=task+'_'+condition
            w=next(w for w in manifest['workspaces'] if (w['task'],w['condition'])==(task,condition))
            workspace=out/(name+'_workspace');shutil.copytree(w['path'],workspace)
            actions=trajectory(task,condition,edits)
            actions[:3]=[{'kind':'list','prefix':path.split('/')[0]+'/'},
                         {'kind':'search','text':needle,'prefix':path},
                         {'kind':'read','path':path,'offset':0,'length':1600}]
            fake=ScriptedProvider(actions,4);journal=legacy.Journal(out/(name+'_events.jsonl'));wallet=Wallet(journal)
            try:result=engine.attempt(workspace,task,condition,fake,wallet,journal,plan,out/name)
            finally:journal.close()
            rows=[json.loads(s)['event'] for s in (out/(name+'_events.jsonl')).read_text().splitlines()]
            errors=[e['result'] for e in rows if e['kind']=='tool_result' and isinstance(e['result'],dict) and 'action_error' in e['result']]
            selections=[e for e in rows if e['kind']=='context_selected']
            record={'attempt':name,'status':result['status'],'error':result['error'],'accepted':result['score']['accepted'],
                    'calls':len(fake.posts),'script_actions':len(actions),'action_errors':errors,
                    'max_request_bytes':max(e['request_bytes'] for e in selections),'billing_simulated':wallet.summary()}
            results.append(record);print(canonical(record),flush=True);shutil.rmtree(workspace)
    for w in manifest['workspaces']:legacy.verify_workspace(Path(w['path']),manifest,w['task'],w['condition'])
    report={'schema':'v3-full-task-calibration-v1','results':results,
            'all_pass':all(r['accepted'] and not r['action_errors'] and r['calls']==r['script_actions'] for r in results),
            'input_usage_assumption':'ceil(serialized request bytes/4)+256',
            'output_usage_assumption':'ceil(scripted action bytes/3)+32',
            'new_paid_requests':0,'model_attempts':0,'participant_workspaces_pristine':True,
            'source_sha256':{**campaign.sources(),str(Path(__file__).resolve().relative_to(ROOT)):sha(__file__)},
            'limitation':'Known reference fixes and synthetic usage; not live repair outcomes.'}
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report['all_pass']:raise RuntimeError('CALIBRATION_FAILED')

if __name__=='__main__':main()
