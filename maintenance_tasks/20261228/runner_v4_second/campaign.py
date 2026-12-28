"""Prepare a source-bound plan or explicitly execute a separately approved campaign."""
import argparse
import hashlib
from datetime import datetime,timezone,timedelta
import fcntl
import json
import os
import re
from pathlib import Path
import sys
from common import ROOT,PACKAGE,ORDER,LIMITS,CAMPAIGN_USD,MODEL,MODEL_VERSION,PROVIDER,sha,assert_sources,legacy
from accounting import Wallet
from engine import attempt
import provider
import isolation


def sources():
    paths=[p for p in PACKAGE.iterdir() if p.is_file() and p.name!='PLAN.json']
    paths += [PACKAGE.with_name('v4_second_test')/'PLAN.md',PACKAGE.with_name('v4_second_test')/'feasibility.py']
    for name in ('MAINTENANCE_ACCEPTANCE_FREEZE_20261209.json','MAINTENANCE_RUNNER_FREEZE_20261209.json'):
        p=ROOT/'collective_runs'/name;paths.append(p)
        paths += [ROOT/n for n in json.loads(p.read_text())['files_sha256']]
    return {str(p.relative_to(ROOT)):sha(p) for p in sorted(set(paths))}


def check_gates(record):
    """Every offline gate must have passed on exactly the current sources."""
    if record.get('schema')!='maintenance-v4-second-gates-v1' or record.get('all_gates_pass') is not True:raise ValueError('GATES_NOT_PASSED')
    if record.get('source_sha256')!=sources():raise ValueError('GATES_SOURCE_CHANGED')


def prepare(manifest,output,gates=None):
    """gates is None only for offline simulations; paid execution rejects that."""
    if gates is not None:check_gates(gates)
    legacy.check_frozen_inputs(manifest)
    for w in manifest['workspaces']:
        legacy.verify_workspace(Path(w['path']).resolve(),manifest,w['task'],w['condition'])
    provider.validate_endpoint((PACKAGE/'provider_snapshot.json').read_text())
    return {'schema':'maintenance-campaign-v4-second-release','execution_authorized':False,
            'prepared_utc':datetime.now(timezone.utc).isoformat(),
            'expires_utc':(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(),
            'model':MODEL,'model_version':MODEL_VERSION,'provider':PROVIDER,
            'campaign_ceiling_usd':CAMPAIGN_USD,'limits':LIMITS,'order':[list(x) for x in ORDER],
            'output':str(Path(output).resolve()),'workspace_manifest':manifest,'gates':gates,'source_sha256':sources()}


def validate_plan(plan):
    if plan.get('schema')!='maintenance-campaign-v4-second-release' or plan.get('execution_authorized') is not False:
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


def plan_digest(plan):
    return hashlib.sha256((json.dumps(plan,indent=2)+'\n').encode()).hexdigest()


def supervise(plan,transport,mode,approved_digest=None):
    if mode not in ('paid','paid_path_simulation','offline_fake_provider'):raise ValueError('EXECUTION_MODE')
    if mode in ('paid','paid_path_simulation') and approved_digest!=plan_digest(plan):raise ValueError('APPROVAL_DIGEST_MISMATCH')
    if mode=='paid' and (not isinstance(transport,provider.HTTP) or getattr(transport,'offline_only',False)):
        raise ValueError('PAID_TRANSPORT_REQUIRED')
    if mode!='paid' and getattr(transport,'offline_only',False) is not True:raise ValueError('OFFLINE_TRANSPORT_REQUIRED')
    if mode=='paid':check_gates(plan.get('gates') or {})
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
            outcome=attempt(workspace,task,condition,transport,wallet,journal,plan,output/(task+'_'+condition),execution_mode=mode)
            outcomes.append(outcome)
            if wallet.pending is not None:raise RuntimeError('UNRESOLVED_CHARGE_CAMPAIGN_STOP')
            if outcome['score']['status']=='evaluation_error':raise RuntimeError('EVALUATOR_FAILURE_CAMPAIGN_STOP')
            if outcome['error_kind']=='infrastructure':raise RuntimeError('INFRASTRUCTURE_CAMPAIGN_STOP: '+outcome['error'])
    except Exception as exc:
        failure=type(exc).__name__+': '+str(exc)
    finally:
        recorded={o['attempt'] for o in outcomes}
        for name in wallet.attempts:
            if name not in recorded:
                wallet.end(name)
                outcomes.append({'attempt':name,'status':'infrastructure_failure','error':failure,'error_kind':'infrastructure',
                                 'score':{'accepted':False,'status':'not_scored'}})
        journal.append({'kind':'primary_phase_closed','failure':failure})
        primary_digest=hashlib.sha256(json.dumps(outcomes,sort_keys=True).encode()).hexdigest()
        diagnostics=[]
        for outcome in outcomes:
            if outcome['status']=='submitted':continue
            name=outcome['attempt'];patch_path=output/name/'patch_manifest.json'
            if not patch_path.exists():
                diagnostics.append({'attempt':name,'status':'artifact_unavailable','accepted':False});continue
            patch=json.loads(patch_path.read_text())
            if not patch['changed_sources_sha256']:
                diagnostics.append({'attempt':name,'status':'no_edits','accepted':False});continue
            task,condition=name.rsplit('_',1)
            w=next(w for w in plan['workspace_manifest']['workspaces'] if (w['task'],w['condition'])==(task,condition))
            try:
                assert_sources(plan)
                verify_final_artifact(Path(w['path']),w,plan['workspace_manifest'],patch,output/name)
                score=isolation.final_score(Path(w['path']),task)
                diagnostics.append({'attempt':name,'status':score['status'],'accepted':score['accepted'],'score':score})
                journal.append({'kind':'secondary_diagnostic','attempt':name,'score':score})
                if score['status']=='evaluation_error':
                    failure=failure or 'SECONDARY_EVALUATOR_FAILURE';break
            except Exception as exc:
                failure=failure or type(exc).__name__+': '+str(exc)
                diagnostics.append({'attempt':name,'status':'evaluation_error','accepted':False,'error':str(exc)});break
        assert hashlib.sha256(json.dumps(outcomes,sort_keys=True).encode()).hexdigest()==primary_digest
        attempted={o['attempt'] for o in outcomes}
        skipped=[{'attempt':t+'_'+c,'status':'not_started','accepted':False} for t,c in ORDER if t+'_'+c not in attempted]
        result={'mode':mode,'status':'complete' if failure is None else 'stopped','error':failure,
                'billing':wallet.summary(),'accepted':sum(o['score']['accepted'] for o in outcomes),'decision':decide(outcomes),'submitted_but_rejected':rejected_repairs(outcomes),'secondary_diagnostics':diagnostics,'secondary_changes_primary_score':False,'outcomes':outcomes,'not_started':skipped,
                'model_attempts':len(outcomes) if mode=='paid' else 0,
                'new_paid_requests':sum(a['calls'] for a in wallet.attempts.values()) if mode=='paid' else 0,
                'simulated_model_requests':sum(a['calls'] for a in wallet.attempts.values()) if mode!='paid' else 0}
        journal.append({'kind':'campaign_ended','result':result});journal.close();lock.close()
        (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def decide(outcomes):
    """The success rule accepted on 28 December 2026, before this package was written."""
    done={o['attempt']:o for o in outcomes};names=[t+'_'+c for t,c in ORDER]
    unscored=[n for n in names if n in done and done[n]['score']['status']=='evaluation_error']
    void=[n for n in names if n not in done or done[n].get('error_kind')=='infrastructure']
    accepted=[n for n in names if n in done and done[n]['score']['accepted']]
    base={'accepted':accepted,'to_replace_once_with_new_approval':void,'to_score_offline':unscored}
    if void or unscored:return {'decision':'INCOMPLETE','reason':'Finished attempts stand. A second infrastructure fault means stop.',**base}
    if len(accepted)>=2:return {'decision':'TEST_ON_NEW_BUGS','reason':'V4 is worth testing on new, unseen bugs.',**base}
    if accepted==['M04_solo']:return {'decision':'SMALL_FIXES_ONLY','reason':'V4 is for small fixes only. Stop expanding it.',**base}
    if accepted:return {'decision':'MIXED_STOP_EXPANDING','reason':'Mixed result. Stop expanding v4.',**base}
    return {'decision':'STOP','reason':'M05 and M03 do not carry over to other tasks.',**base}


def rejected_repairs(outcomes):
    """Submitted repairs that failed, and every check that caught each one."""
    found=[]
    for o in outcomes:
        score=o['score']
        if o['status']!='submitted' or score['status']!='rejected':continue
        checks=score['acceptance'];regression=score['regression']
        names=re.findall(r'^(?:FAIL|ERROR): (.+)$',regression['output'],re.M)
        broken=regression['exit_code']!=0 or regression['timeout'] or 'Ran 38 tests' not in regression['output']
        if broken and not names:names=['regression run timed out' if regression['timeout'] else 'regression run did not complete all 38 tests']
        caught=checks['failed_tests']+checks['errored_tests']
        if not caught and not names:names=['acceptance run was incomplete']
        found.append({'attempt':o['attempt'],'failed_task_checks':checks['failed_tests'],'errored_task_checks':checks['errored_tests'],'failed_regression_tests':names})
    return found


def verify_final_artifact(workspace,item,manifest,patch,output):
    expected=dict(manifest['base_files_sha256'])
    for name,digest in patch['changed_sources_sha256'].items():
        legacy.file_path(workspace,name,write=True)
        if sha(output/'changed_sources'/name)!=digest:raise ValueError('SAVED_PATCH_CHANGED')
        expected[name]=digest
    expected.update({'TASK.md':item['task_brief_sha256'],'ACCEPTANCE_CONTRACT.md':item['acceptance_contract_sha256']})
    actual={}
    for p in workspace.rglob('*'):
        if p.is_symlink():raise ValueError('ARTIFACT_SYMLINK')
        if p.is_file():actual[str(p.relative_to(workspace))]=sha(p)
    if actual!=expected:raise ValueError('FINAL_ARTIFACT_CHANGED')


def execute_release(path,approved_digest,transport):
    if sha(path)!=approved_digest:raise ValueError('APPROVAL_DIGEST_MISMATCH')
    plan=json.loads(path.read_text())
    if plan_digest(plan)!=approved_digest:raise ValueError('NONCANONICAL_RELEASE')
    validate_plan(plan)
    if Path(plan['output']).exists():raise FileExistsError('RELEASE_OUTPUT_ALREADY_CONSUMED')
    provider.validate_endpoint(transport.request('models/'+MODEL+'/endpoints'))
    credit=json.loads(transport.request('credits'))['data']
    if legacy.money(credit['total_credits'])-legacy.money(credit['total_usage'])<legacy.money(CAMPAIGN_USD):raise ValueError('INSUFFICIENT_CREDIT')
    keymeta=json.loads(transport.request('key'))['data']
    if keymeta.get('limit_remaining') is not None and legacy.money(keymeta['limit_remaining'])<legacy.money(CAMPAIGN_USD):raise ValueError('KEY_LIMIT_TOO_LOW')
    mode='paid_path_simulation' if getattr(transport,'offline_only',False) else 'paid'
    return supervise(plan,transport,mode,approved_digest)


def key_from_file(path):
    values=[]
    for line in path.read_text().splitlines():
        key,separator,value=line.strip().removeprefix('export ').partition('=')
        if separator and key=='OPENROUTER_API_KEY':values.append(value.strip().strip('"').strip("'"))
    if len(values)!=1 or not values[0]:raise ValueError('KEY_FILE_INVALID')
    return values[0]


def main():
    p=argparse.ArgumentParser(description='Prepare or explicitly launch the source-bound second v4 test.')
    sub=p.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--manifest',type=Path,required=True);prep.add_argument('--plan',type=Path,required=True);prep.add_argument('--output',type=Path,required=True);prep.add_argument('--gates',type=Path,required=True)
    run=sub.add_parser('execute-paid');run.add_argument('--plan',type=Path,required=True);run.add_argument('--approved-plan-sha256',required=True);run.add_argument('--env-file',type=Path)
    args=p.parse_args()
    if args.command=='prepare':
        plan=prepare(json.loads(args.manifest.read_text()),args.output,json.loads(args.gates.read_text()))
        with args.plan.open('x') as f:json.dump(plan,f,indent=2);f.write('\n')
        print(json.dumps({'plan_sha256':sha(args.plan),'ceiling_usd':CAMPAIGN_USD,'paid_requests':0}));return
    # Check approval, source binding and output consumption before reading credentials.
    if sha(args.plan)!=args.approved_plan_sha256:raise ValueError('APPROVAL_DIGEST_MISMATCH')
    plan=json.loads(args.plan.read_text());validate_plan(plan)
    if Path(plan['output']).exists():raise FileExistsError('RELEASE_OUTPUT_ALREADY_CONSUMED')
    key=key_from_file(args.env_file) if args.env_file else os.environ.get('OPENROUTER_API_KEY')
    result=execute_release(args.plan,args.approved_plan_sha256,provider.HTTP(key))
    print(json.dumps({k:result[k] for k in ('mode','status','error','accepted','decision','submitted_but_rejected','new_paid_requests')}))
    if result['status']!='complete':sys.exit(1)

if __name__=='__main__':main()
