"""Prepare a source-bound plan or explicitly execute a separately approved campaign."""
import argparse
from datetime import datetime,timezone,timedelta
import fcntl
import json
import os
from pathlib import Path
import sys
from common import ROOT,PACKAGE,ORDER,LIMITS,CAMPAIGN_USD,MODEL,MODEL_VERSION,PROVIDER,sha,assert_sources,legacy
from accounting import Wallet
from engine import attempt
import provider
import isolation


def sources():
    paths=[p for p in PACKAGE.iterdir() if p.is_file() and p.name!='PLAN.json']
    for name in ('MAINTENANCE_ACCEPTANCE_FREEZE_20261209.json','MAINTENANCE_RUNNER_FREEZE_20261209.json'):
        p=ROOT/'collective_runs'/name;paths.append(p)
        paths += [ROOT/n for n in json.loads(p.read_text())['files_sha256']]
    return {str(p.relative_to(ROOT)):sha(p) for p in sorted(set(paths))}


def prepare(manifest,output):
    legacy.check_frozen_inputs(manifest)
    for w in manifest['workspaces']:
        legacy.verify_workspace(Path(w['path']).resolve(),manifest,w['task'],w['condition'])
    provider.validate_endpoint((PACKAGE/'provider_snapshot.json').read_text())
    return {'schema':'maintenance-campaign-v2','execution_authorized':False,
            'prepared_utc':datetime.now(timezone.utc).isoformat(),
            'expires_utc':(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(),
            'model':MODEL,'model_version':MODEL_VERSION,'provider':PROVIDER,
            'campaign_ceiling_usd':CAMPAIGN_USD,'limits':LIMITS,'order':[list(x) for x in ORDER],
            'output':str(Path(output).resolve()),'workspace_manifest':manifest,'source_sha256':sources()}


def validate_plan(plan):
    if plan.get('schema')!='maintenance-campaign-v2' or plan.get('execution_authorized') is not False:
        raise ValueError('PLAN_SCHEMA')
    if plan['limits']!=LIMITS or plan['campaign_ceiling_usd']!=CAMPAIGN_USD or plan['order']!=[list(x) for x in ORDER]:
        raise ValueError('PLAN_LIMITS_OR_ORDER')
    if (plan['model'],plan['model_version'],plan['provider'])!=(MODEL,MODEL_VERSION,PROVIDER):
        raise ValueError('PLAN_MODEL')
    if datetime.now(timezone.utc)>datetime.fromisoformat(plan['expires_utc']):raise ValueError('PLAN_EXPIRED')
    if set(plan['source_sha256'])!=set(sources()):raise ValueError('SOURCE_LIST_CHANGED')
    assert_sources(plan);legacy.check_frozen_inputs(plan['workspace_manifest'])
    output=Path(plan['output']).resolve()
    for w in plan['workspace_manifest']['workspaces']:
        path=Path(w['path']).resolve()
        if output.is_relative_to(path) or path.is_relative_to(output):raise ValueError('OUTPUT_WORKSPACE_OVERLAP')
        legacy.verify_workspace(path,plan['workspace_manifest'],w['task'],w['condition'])


def supervise(plan,transport,mode):
    validate_plan(plan)
    output=Path(plan['output']);output.mkdir(parents=True,exist_ok=False)
    # Fixed output + exclusive lock is consumed on failure too; never auto-resume.
    lock=(output/'campaign.lock').open('x');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    journal=legacy.Journal(output/'events.jsonl');wallet=Wallet(journal);outcomes=[];failure=None
    try:
        journal.append({'kind':'campaign_started','mode':mode,'plan':plan})
        for task,condition in ORDER:
            w=next(w for w in plan['workspace_manifest']['workspaces'] if (w['task'],w['condition'])==(task,condition))
            workspace=Path(w['path']).resolve()
            legacy.verify_workspace(workspace,plan['workspace_manifest'],task,condition)
            probe=isolation.run(workspace,['-c','print("bounded-isolation-ok")'],timeout=30)
            if probe['exit_code']!=0 or probe['output'].strip()!='bounded-isolation-ok':raise RuntimeError('ISOLATION_PREFLIGHT')
            outcome=attempt(workspace,task,condition,transport,wallet,journal,plan,output/(task+'_'+condition))
            outcomes.append(outcome)
            if wallet.pending is not None:raise RuntimeError('UNRESOLVED_CHARGE_CAMPAIGN_STOP')
            if outcome['score']['status']=='evaluation_error':raise RuntimeError('EVALUATOR_FAILURE_CAMPAIGN_STOP')
            if outcome['error'] and ('ISOLATION_' in outcome['error'] or 'SOURCE_CHANGED' in outcome['error']):raise RuntimeError('INFRASTRUCTURE_CAMPAIGN_STOP')
    except Exception as exc:
        failure=type(exc).__name__+': '+str(exc)
    finally:
        recorded={o['attempt'] for o in outcomes}
        for name in wallet.attempts:
            if name not in recorded:
                wallet.end(name)
                outcomes.append({'attempt':name,'status':'infrastructure_failure','error':failure,
                                 'score':{'accepted':False,'status':'not_scored'}})
        attempted={o['attempt'] for o in outcomes}
        skipped=[{'attempt':t+'_'+c,'status':'not_started','accepted':False} for t,c in ORDER if t+'_'+c not in attempted]
        totals={c:sum(o['score']['accepted'] for o in outcomes if o['attempt'].endswith('_'+c)) for c in ('solo','team')}
        result={'mode':mode,'status':'complete' if failure is None else 'stopped','error':failure,
                'billing':wallet.summary(),'accepted_by_condition':totals,'outcomes':outcomes,'not_started':skipped,
                'model_attempts':len(outcomes) if mode=='paid' else 0,
                'new_paid_requests':sum(a['calls'] for a in wallet.attempts.values()) if mode=='paid' else 0}
        journal.append({'kind':'campaign_ended','result':result});journal.close();lock.close()
        (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def key_from_file(path):
    values=[]
    for line in path.read_text().splitlines():
        key,separator,value=line.strip().removeprefix('export ').partition('=')
        if separator and key=='OPENROUTER_API_KEY':values.append(value.strip().strip('\"\''))
    if len(values)!=1 or not values[0]:raise ValueError('KEY_FILE_INVALID')
    return values[0]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--manifest',type=Path,required=True);prep.add_argument('--plan',type=Path,required=True);prep.add_argument('--output',type=Path,required=True)
    run=sub.add_parser('execute-paid');run.add_argument('--plan',type=Path,required=True);run.add_argument('--approved-plan-sha256',required=True);run.add_argument('--env-file',type=Path)
    args=parser.parse_args()
    if args.command=='prepare':
        plan=prepare(json.loads(args.manifest.read_text()),args.output)
        with args.plan.open('x') as f:json.dump(plan,f,indent=2);f.write('\n')
        print(json.dumps({'plan_sha256':sha(args.plan),'ceiling_usd':CAMPAIGN_USD,'paid_requests':0}));return
    if sha(args.plan)!=args.approved_plan_sha256:raise ValueError('APPROVAL_DIGEST_MISMATCH')
    plan=json.loads(args.plan.read_text());validate_plan(plan)
    key=key_from_file(args.env_file) if args.env_file else os.environ.get('OPENROUTER_API_KEY')
    transport=provider.HTTP(key)
    provider.validate_endpoint(transport.request('models/'+MODEL+'/endpoints'))
    credit=json.loads(transport.request('credits'))['data']
    if legacy.money(credit['total_credits'])-legacy.money(credit['total_usage'])<legacy.money(CAMPAIGN_USD):raise ValueError('INSUFFICIENT_CREDIT')
    keymeta=json.loads(transport.request('key'))['data']
    if keymeta.get('limit_remaining') is not None and legacy.money(keymeta['limit_remaining'])<legacy.money(CAMPAIGN_USD):raise ValueError('KEY_LIMIT_TOO_LOW')
    result=supervise(plan,transport,'paid')
    print(json.dumps({k:result[k] for k in ('mode','status','error','accepted_by_condition','new_paid_requests')}))
    if result['status']!='complete':sys.exit(1)

if __name__=='__main__':main()
