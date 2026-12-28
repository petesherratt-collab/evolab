"""Signed, bounded complementary-information development pilot.

Preparation is offline and disabled for execution. The paid CLI requires a separate
signed executable release; completed/interrupted ledgers cannot launch new calls.
"""
import argparse
from dataclasses import asdict
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
import os
from pathlib import Path
import random
import secrets
import time

from evolutionary_lab.evidence import verify_ledger
from . import distributed_pilot_contract_v1 as contract
from .distributed_information_v1 import worlds, packet, solve
from .acquisition_pilot_v2 import controls as prior_controls, digest, require
from .acquisition_repair_v16 import RecordingTransport
from .openrouter import Completion
from .pilot_v16 import (DurableLedger, Wallet, Transport, within_root, money,
                       check_sources, verified_document, write_signed, _sha256_file)
from .pilot_v16_local_cap import LocalCapClient
from .protocol_v16 import source_hashes

PREFIX = 'collective_runs/DISTRIBUTED_INFORMATION_PILOT_20261209'
PUBLIC_KEY = 'collective_runs/collective-freeze-ed25519-public.pem'
DOCUMENTS = ('DISTRIBUTED_INFORMATION_DESIGN_20261208.md',
             'DISTRIBUTED_INFORMATION_PILOT_PLAN_20261208.md')


def controls():
    # This protocol has seven fixed stages, not iterative acquisition episodes.
    inherited = {k:v for k,v in prior_controls().items()
                 if k not in ('episode_token_cap', 'max_decisions')}
    return {**inherited, 'schema':'distributed-information-pilot-v1',
            'ceiling_usd':'5', 'max_requests':63,
            'ledger_path':'collective_runs/distributed-information-pilot-20261209.jsonl'}


def seed(master, domain, index):
    return int(hashlib.sha256(f'{domain}|{master}|{index}'.encode()).hexdigest(),16)


def cases(master):
    result=[]
    for cell in contract.allocation():
        choices=worlds(cell['family'],cell['size'])
        selected=random.Random(seed(master,'distributed-information-world-v1',cell['index'])).randrange(len(choices))
        target,left,right=choices[selected]
        require(solve(cell['family'],cell['size'],left,right)==target,'REFERENCE_FAILED')
        result.append({**cell,'selected_world_index':selected,'target':target,
                       'left':packet(cell['family'],cell['size'],'left',left),
                       'right':packet(cell['family'],cell['size'],'right',right)})
    return result


def stages(task):
    result=[]
    for arm in task['arm_order']:
        result.extend({'S1':['S1'],'S3':['S30','S31','S32'],
                       'D3':[*task['specialist_order'],'D3']}[arm])
    return result


def request(task, stage, prior, master):
    return {'messages':contract.messages(task['family'],task['size'],stage,
                                         task['left'],task['right'],prior),
            'response_format':contract.response_format(task['family'],task['size'],stage),
            'max_tokens':1800,
            'seed':seed(master,'distributed-information-request-v1-'+stage,task['index']) % 2**32}


def normalize(completion,task,stage):
    require(completion.model==controls()['model'] and completion.provider=='OpenAI'
            and bool(completion.request_id),'PROVIDER_IDENTITY_CHANGED')
    require(type(completion.usage.get('total_tokens')) is int and completion.usage['total_tokens']>0,'USAGE_MISSING')
    try:
        if completion.finish_reason not in ('stop','end_turn') or completion.message.get('tool_calls'):
            raise ValueError('UNFINISHED_OR_TOOL_CALL')
        text=completion.message.get('content')
        value=(contract.validate_record(text,task['family'],task['size'],stage)
               if stage in ('left','right') else contract.validate_answer(text,task['size']))
        return value,None
    except ValueError as exc:
        return ({'record_unavailable':True} if stage in ('left','right') else {'answer_unavailable':True}),str(exc)


def validate_plan(plan, *, execution):
    require(all(plan.get(k)==v for k,v in controls().items() if k not in ('execution_authorized','ledger_path')),'CONTROLS_CHANGED')
    require(plan.get('execution_authorized') is execution,'EXECUTION_PERMISSION_MISMATCH')
    require(plan['tasks']==cases(plan['development_master_seed']),'TASKS_CHANGED')
    check_sources(plan['source_sha256'])


def prepare(private_key):
    blueprint=within_root(PREFIX+'_BLUEPRINT.json'); prepared=within_root(PREFIX+'_PREPARED.json')
    require(not blueprint.exists() and not prepared.exists(),'PREPARATION_EXISTS_NO_RESAMPLING')
    base={**controls(),'source_sha256':{**source_hashes(),**{p:_sha256_file(within_root(p)) for p in DOCUMENTS}},
          'public_key_sha256':_sha256_file(within_root(PUBLIC_KEY)), 'allocation':contract.allocation()}
    write_signed(blueprint,base,private_key)
    master=secrets.token_hex(32)
    plan={**base,'development_master_seed':master,'tasks':cases(master),
          'blueprint_sha256':_sha256_file(blueprint)}
    validate_plan(plan,execution=False)
    write_signed(prepared,plan,private_key)
    return {'prepared':True,'execution_authorized':False,'paid_requests':0,'tasks':9}


def load_release(path):
    key=within_root(PUBLIC_KEY)
    plan=verified_document(path,key)
    blue=verified_document(within_root(PREFIX+'_BLUEPRINT.json'),key)
    prepared=verified_document(within_root(PREFIX+'_PREPARED.json'),key)
    require(blue['execution_authorized'] is False and prepared['execution_authorized'] is False,'PREPARATION_PERMISSION_CHANGED')
    require(plan['public_key_sha256']==_sha256_file(key),'PUBLIC_KEY_CHANGED')
    require(plan['blueprint_sha256']==_sha256_file(within_root(PREFIX+'_BLUEPRINT.json')),'BLUEPRINT_CHANGED')
    require(all(prepared.get(k)==v for k,v in blue.items()),'PREPARED_BLUEPRINT_CHANGED')
    require(all(plan.get(k)==v for k,v in prepared.items() if k!='execution_authorized'),'PREPARED_CHANGED')
    require(plan['ledger_path']==controls()['ledger_path'],'LEDGER_PATH_CHANGED')
    validate_plan(plan,execution=True)
    return plan


def run(plan, *, transport_factory=Transport):
    validate_plan(plan,execution=True)
    header={'kind':'distributed_started','plan_sha256':digest(plan)}
    with DurableLedger(within_root(plan['ledger_path'])) as ledger:
        rows=ledger.records()
        require(not rows or rows[0]==header,'PLAN_CHANGED')
        wallet=Wallet(ledger,ceiling_usd='5',max_requests=63)
        if rows and rows[-1]['kind']=='distributed_complete':
            return {'already_complete':True,'cost_usd':str(wallet.spent)}
        require(not rows,'INTERRUPTED_RUN_NO_AUTOMATIC_RESUME')
        ledger.append(header)
        try:
            transport=RecordingTransport(transport_factory(os.environ.get('OPENROUTER_API_KEY'),300),ledger)
            credit=transport.request('credits')['data']
            require(money(credit['total_credits'])-money(credit['total_usage'])>=5,'INSUFFICIENT_CREDIT')
            client=LocalCapClient(transport,wallet,plan,source_check=lambda:check_sources(plan['source_sha256']))
            for task in plan['tasks']:
                prior={}
                for stage in stages(task):
                    req=request(task,stage,prior,plan['development_master_seed'])
                    identity={'task_index':task['index'],'stage':stage}
                    ledger.append({'kind':'distributed_call_started',**identity,'request':req,'time_ns':time.time_ns()})
                    started=time.monotonic()
                    completion=client.complete(**req)
                    ledger.append({'kind':'distributed_completion',**identity,'completion':asdict(completion),
                                   'elapsed_seconds':time.monotonic()-started})
                    value,error=normalize(completion,task,stage)
                    prior[stage]=value
                    ledger.append({'kind':'distributed_output',**identity,'value':value,'error':error})
                print(json.dumps({'task_complete':task['index'],'settled_calls':wallet.requests,'cost_usd':str(wallet.spent)}),flush=True)
        except Exception as exc:
            ledger.append({'kind':'distributed_stopped','reason':str(exc),'cost_usd':str(wallet.spent)})
            return {'complete':False,'reason':str(exc),'cost_usd':str(wallet.spent)}
        ledger.append({'kind':'distributed_complete','requests':wallet.requests,'cost_usd':str(wallet.spent)})
        return {'complete':True,'requests':wallet.requests,'cost_usd':str(wallet.spent)}


def analyze(plan):
    """Reconstruct messages, evidence fidelity and scores from the immutable ledger."""
    validate_plan(plan,execution=True)
    path=within_root(plan['ledger_path'])
    with DurableLedger(path) as ledger:
        rows=ledger.records(); chain=verify_ledger(path)
    require(rows and rows[0]=={'kind':'distributed_started','plan_sha256':digest(plan)},'PLAN_CHANGED')
    kinds=lambda kind:[r for r in rows if r['kind']==kind]
    reserves=kinds('request_reserved'); receipts=kinds('request_settled')
    starts=kinds('distributed_call_started'); completed=kinds('distributed_completion'); outputs=kinds('distributed_output')
    wires=[r['payload'] for r in kinds('wire_request')]; responses=[r['body'] for r in kinds('wire_response')]
    require(len(outputs)<=len(completed)<=len(receipts)<=len(reserves)<=63,'INVALID_COUNTS')
    require(len(reserves)-len(receipts)<=1 and len(completed)-len(outputs)<=1,'INVALID_INTERRUPTION')
    require(len(reserves)==len(wires) and len(responses)<=len(wires) and len(completed)<=len(responses),'INVALID_WIRE_COUNTS')
    require(len(reserves)<=len(starts)<=len(reserves)+1,'INVALID_START_COUNTS')
    require(len({r['request_id'] for r in receipts})==len(receipts),'DUPLICATE_RECEIPT')
    spent=Decimal(0)
    response_validation_errors=[]
    for i,reservation in enumerate(reserves):
        require(reservation['request_number']==i+1 and money(reservation['confirmed_spent_usd'])==spent,'RESERVATION_ORDER_CHANGED')
        req=starts[i]['request']
        raw=json.dumps({k:req[k] for k in ('messages','response_format')},ensure_ascii=False).encode()
        require(len(raw)<=20000 and req['max_tokens']==1800,'REQUEST_LIMIT_CHANGED')
        bound=len(raw)+4096
        expected=((bound*Decimal('2.5')+1800*Decimal('10'))/1000000).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
        require(money(reservation['reserved_usd'])==expected and spent+expected<=5,'RESERVATION_CHANGED')
        wire=wires[i]
        require(all(wire[k]==v for k,v in req.items()) and wire['model']==plan['model']
                and wire['provider']['only']==['openai'] and wire['provider']['allow_fallbacks'] is False
                and wire['reasoning']=={'effort':'medium'} and 'tools' not in wire,'WIRE_CHANGED')
        if i<len(receipts):
            receipt=receipts[i]; body=responses[i]
            require(receipt['request_number']==i+1 and money(receipt['cost_usd'])<=expected
                    and receipt['request_id']==body['id'] and money(receipt['cost_usd'])==money(body['usage']['cost']),'RECEIPT_CHANGED')
            # A settled charge is evidence of payment, not of a valid completion.
            # Keep receipt verification strict while reporting malformed provider data.
            usage=body['usage']; invalid=[]
            for field in ('prompt_tokens','completion_tokens','total_tokens'):
                value=usage.get(field)
                if type(value) is not int or value<0:
                    invalid.append(field)
            for field,limit in (('prompt_tokens',bound),('completion_tokens',1800)):
                if field not in invalid and usage[field]>limit:
                    invalid.append(field)
            choices=body.get('choices')
            if (not isinstance(choices,list) or not choices or not isinstance(choices[0],dict)
                    or not isinstance(choices[0].get('message'),dict)
                    or not isinstance(choices[0]['message'].get('content'),str)):
                invalid.append('choices')
            if invalid:
                response_validation_errors.append({'request_number':i+1,'invalid_fields':invalid})
            spent+=money(receipt['cost_usd'])
        if i<len(completed):
            require(not any(e['request_number']==i+1 for e in response_validation_errors),'INVALID_COMPLETION_RESPONSE')
            c=completed[i]['completion'];body=responses[i]
            require(c['request_id']==body['id'] and c['usage']==body['usage'] and c['model']==body['model']
                    and c['provider']==body['provider'] and c['message']==body['choices'][0]['message']
                    and c['finish_reason']==body['choices'][0]['finish_reason'],'COMPLETION_CHANGED')
    table=[]; position=0
    for task in plan['tasks']:
        prior={}; stage_results={}
        for stage in stages(task):
            if position>=len(outputs):
                stage_results[stage]={'valid':False,'error':'uncompleted','loss':None if stage in ('left','right') else 2.0}
                continue
            identity={'task_index':task['index'],'stage':stage}
            require(all(starts[position][k]==v and completed[position][k]==v for k,v in identity.items()),'ORDER_CHANGED')
            req=request(task,stage,prior,plan['development_master_seed'])
            require(req==starts[position]['request'],'REQUEST_CHANGED')
            c=Completion(**completed[position]['completion'])
            value,error=normalize(c,task,stage)
            require(outputs[position]=={'kind':'distributed_output',**identity,'value':value,'error':error},'OUTPUT_CHANGED')
            prior[stage]=value
            stage_results[stage]={'valid':error is None,'error':error,
                'loss':None if stage in ('left','right') else (2.0 if error else contract.brier(value,task['target'])),
                'faithful':value.get('record')==task[stage] if stage in ('left','right') else None,
                'cost_usd':str(money(c.usage['cost'])),'tokens':c.usage['total_tokens'],
                'elapsed_seconds':completed[position]['elapsed_seconds']}
            position+=1
        table.append({'task_index':task['index'],'family':task['family'],'size':task['size'],'stages':stage_results,
                      'S3_minus_D3':stage_results['S32']['loss']-stage_results['D3']['loss'],
                      'S1_minus_D3':stage_results['S1']['loss']-stage_results['D3']['loss']})
    complete=rows[-1]['kind']=='distributed_complete'
    if complete:
        require(len(outputs)==len(completed)==len(receipts)==len(reserves)==len(starts)==len(responses)==63
                and rows[-1]['requests']==63 and money(rows[-1]['cost_usd'])==spent,'INCOMPLETE_TERMINAL_RECORD')
    return {'schema':'distributed-information-results-v1','complete':complete,'cost_usd':str(spent),
            'settled_requests':len(receipts),'unresolved_requests':len(reserves)-len(receipts),
            'response_validation_errors':response_validation_errors,
            'ledger_verification':chain,'ledger_sha256':_sha256_file(path),'plan_sha256':digest(plan),'cases':table,
            'mean_S3_minus_D3':sum(r['S3_minus_D3'] for r in table)/9,
            'mean_S1_minus_D3':sum(r['S1_minus_D3'] for r in table)/9}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('prepare','run','analyze'))
    parser.add_argument('--private-key',type=Path)
    parser.add_argument('--release',type=Path)
    args=parser.parse_args()
    if args.mode=='prepare':
        require(args.private_key is not None,'PRIVATE_KEY_REQUIRED')
        result=prepare(args.private_key)
    else:
        require(args.release is not None,'SIGNED_RELEASE_REQUIRED')
        plan=load_release(args.release)
        result=run(plan) if args.mode=='run' else analyze(plan)
        if args.mode=='analyze':
            with within_root(PREFIX+'_RESULTS.json').open('x') as f:
                json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__': main()
