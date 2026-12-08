"""Bounded proposal-review launcher. Preparation is offline; launch requires a signed release."""
from dataclasses import asdict
from decimal import Decimal
from evolutionary_lab.evidence import verify_ledger
from fractions import Fraction
from itertools import permutations
from math import lcm
import argparse
import hashlib
import json
import os
import random
import secrets
from pathlib import Path

from .acquisition_pilot_v2 import controls as old_controls, decision, digest, response_format, require
from .acquisition_revision_v2 import PublicPlanner, specification
from .acquisition_repair_v16 import RecordingTransport
from .collaboration_decision_audit_v1 import ActionValue
from .openrouter import Completion
from .pilot_v16 import (DurableLedger, Wallet, Transport, check_sources, money,
                       verified_document, write_signed, within_root, _sha256_file)
from .pilot_v16_local_cap import LocalCapClient
from .protocol_v16 import source_hashes

DESIGN = 'COLLABORATION_REVIEW_PILOT_PLAN_20261208.md'
PUBLIC_KEY = 'collective_runs/collective-freeze-ed25519-public.pem'
PREFIX = 'collective_runs/COLLABORATION_REVIEW_PILOT_20261208'
SYSTEM = within_root(DESIGN).read_text().split('## Exact common system instruction')[1].split('“',1)[1].split('”',1)[0].replace('\n',' ')
DRAFT = 'Choose the next action for the supplied public state.'
REVIEW = 'Review the supplied proposals and choose the next action for the same public state. Agreement and finish are valid. A change is not required.'
REVISE = 'Check your previous proposal for missed dependencies, opportunity costs, budget errors and better alternatives. Return a revised next-action proposal, keeping it unchanged if appropriate.'
FINAL = 'Review your draft and revised proposal and choose the next action for the same public state. Agreement and finish are valid. A change is not required.'
MISSING = {'proposal_unavailable': True}


def controls():
    return {**old_controls(), 'schema':'collaboration-review-pilot-v1', 'ceiling_usd':'7',
            'max_requests':84, 'ledger_path':'collective_runs/collaboration-review-pilot-20261208.jsonl'}


def rng(master, domain, index):
    return random.Random(int(hashlib.sha256(f'{master}|{domain}|{index}'.encode()).hexdigest(),16))


def tasks(master):
    result=[]
    for index in range(12):
        family=('direct','complementary','source_check')[index%3]
        cell=rng(master,'cell',index).randrange(12)
        profile,wallet=cell//3,(3,4,6)[cell%3]
        spec=specification(family,profile)
        state=()
        if index//3 in (1,3):
            p=PublicPlanner(spec)
            item=rng(master,'item',index).choice([i for i,c in enumerate(p.costs) if c<=wallet])
            outcomes=p.transitions((),(item,))
            weights=[Fraction(prob).limit_denominator(1000000) for _,prob in outcomes]
            require(sum(weights)==1,'INVALID_SAMPLING_MASS')
            denominator=lcm(*(w.denominator for w in weights))
            ticket=rng(master,'observation',index).randrange(denominator)
            for (candidate,_),weight in zip(outcomes,weights):
                ticket-=weight.numerator*(denominator//weight.denominator)
                if ticket<0:
                    state=candidate
                    break
        result.append(dict(index=index,spec=spec,wallet=wallet,state=[list(x) for x in state]))
    return result


def stages(index):
    tail=[]
    for arm in list(permutations(('N','C','S')))[index%6]:
        tail.extend(('S0','S1','S2') if arm=='S' else (arm,))
    return ['A','B',*tail]


def request(task, stage, outputs, master):
    state=task['state']; spec=task['spec']; i=task['index']
    packet={'task':spec,'observations':{spec['items'][j]['id']:v for j,v in state},
            'wallet':{'total':task['wallet'],'remaining':task['wallet']-sum(spec['items'][j]['cost'] for j,_ in state)}}
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(packet,sort_keys=True)},
              {'role':'user','content':DRAFT}]
    if stage in ('N','C'):
        order=[i%2] if stage=='N' else ([0,1] if (i//2)%2==0 else [1,0])
        messages[-1]={'role':'user','content':REVIEW+'\n'+json.dumps({'proposals':[outputs[('A','B')[j]] for j in order]},sort_keys=True)}
    if stage in ('S1','S2'):
        messages.extend([{'role':'assistant','content':json.dumps(outputs['S0'],sort_keys=True)}, {'role':'user','content':REVISE}])
    if stage=='S2':
        messages.extend([{'role':'assistant','content':json.dumps(outputs['S1'],sort_keys=True)}, {'role':'user','content':FINAL}])
    return dict(messages=messages,response_format=response_format(spec),max_tokens=1800,
                seed=rng(master,'request-'+stage,i).randrange(2**32))


def normalize(completion, task):
    require(completion.provider=='OpenAI' and completion.model==controls()['model'] and bool(completion.request_id),'PROVIDER_IDENTITY_CHANGED')
    require(type(completion.usage.get('total_tokens')) is int and completion.usage['total_tokens']>0,'USAGE_MISSING')
    try:
        if completion.finish_reason not in ('stop','end_turn') or completion.message.get('tool_calls'):
            raise ValueError('UNFINISHED_OR_TOOL_CALL')
        remaining=task['wallet']-sum(task['spec']['items'][i]['cost'] for i,_ in task['state'])
        value,new=decision(completion.message.get('content'),task['spec'],task['state'],remaining)
        if value['action']=='buy' and not new:
            raise ValueError('NO_NEW_OBSERVATION')
        return value,None
    except ValueError as exc:
        return dict(MISSING),str(exc)


def prepare(private_key):
    blueprint=within_root(PREFIX+'_BLUEPRINT.json'); prepared=within_root(PREFIX+'_PREPARED.json')
    require(not blueprint.exists() and not prepared.exists(),'PREPARATION_EXISTS_NO_RESAMPLING')
    sources={**source_hashes(), **{p:_sha256_file(within_root(p)) for p in (DESIGN,'COLLABORATION_REVIEW_DESIGN_20261208.md','COLLABORATION_STATE_POPULATION_20261208.md')}}
    base={**controls(),'source_sha256':sources,'public_key_sha256':_sha256_file(within_root(PUBLIC_KEY))}
    write_signed(blueprint,base,private_key)
    master=secrets.token_hex(32)
    write_signed(prepared,{**base,'blueprint_sha256':_sha256_file(blueprint),'development_master_seed':master,'tasks':tasks(master)},private_key)
    return {'prepared':True,'execution_authorized':False,'paid_requests':0}


def load_release(path):
    plan=verified_document(path,within_root(PUBLIC_KEY))
    require(plan.get('execution_authorized') is True,'SIGNED_EXECUTION_PERMISSION_REQUIRED')
    require(all(plan.get(k)==v for k,v in controls().items() if k!='execution_authorized'),'CONTROLS_CHANGED')
    require(plan['public_key_sha256']==_sha256_file(within_root(PUBLIC_KEY)),'KEY_CHANGED')
    blueprint=verified_document(within_root(PREFIX+'_BLUEPRINT.json'),within_root(PUBLIC_KEY))
    prepared=verified_document(within_root(PREFIX+'_PREPARED.json'),within_root(PUBLIC_KEY))
    require(plan['blueprint_sha256']==_sha256_file(within_root(PREFIX+'_BLUEPRINT.json')),'BLUEPRINT_CHANGED')
    require(all(prepared.get(k)==v for k,v in blueprint.items()),'PREPARED_BLUEPRINT_CHANGED')
    require(all(plan.get(k)==v for k,v in prepared.items() if k!='execution_authorized'),'PREPARED_CHANGED')
    require(plan['tasks']==tasks(plan['development_master_seed']),'TASKS_CHANGED')
    check_sources(plan['source_sha256'])
    return plan


def run(plan, transport_factory=Transport):
    require(plan.get('execution_authorized') is True and all(plan.get(k)==v for k,v in controls().items() if k not in ('execution_authorized','ledger_path')),'EXECUTION_NOT_AUTHORIZED')
    check_sources(plan['source_sha256'])
    with DurableLedger(within_root(plan['ledger_path'])) as ledger:
        rows=ledger.records(); header={'kind':'review_started','plan_sha256':digest(plan)}
        require(not rows or rows[0]==header,'PLAN_CHANGED')
        wallet=Wallet(ledger,ceiling_usd=plan['ceiling_usd'],max_requests=84)
        if rows and rows[-1]['kind']=='review_complete':
            return {'already_complete':True,'cost_usd':str(wallet.spent)}
        require(not rows,'INTERRUPTED_RUN_NO_AUTOMATIC_RESUME')
        ledger.append(header)
        try:
            transport=RecordingTransport(transport_factory(os.environ.get('OPENROUTER_API_KEY'),300),ledger)
            credits=transport.request('credits')['data']
            require(money(credits['total_credits'])-money(credits['total_usage'])>=7,'INSUFFICIENT_CREDIT')
            client=LocalCapClient(transport,wallet,plan,source_check=lambda:check_sources(plan['source_sha256']))
            for task in plan['tasks']:
                outputs={}
                for stage in stages(task['index']):
                    req=request(task,stage,outputs,plan['development_master_seed'])
                    ledger.append({'kind':'review_call_started','task_index':task['index'],'stage':stage,'request':req})
                    completion=client.complete(**req)
                    ledger.append({'kind':'review_completion','completion':asdict(completion)})
                    value,error=normalize(completion,task)
                    outputs[stage]=value
                    ledger.append({'kind':'review_output','task_index':task['index'],'stage':stage,'value':value,'error':error})
        except Exception as exc:
            ledger.append({'kind':'review_stopped','reason':str(exc),'cost_usd':str(wallet.spent)})
            return {'complete':False,'reason':str(exc),'cost_usd':str(wallet.spent)}
        ledger.append({'kind':'review_complete','requests':wallet.requests,'cost_usd':str(wallet.spent)})
        return {'complete':True,'requests':wallet.requests,'cost_usd':str(wallet.spent)}


def analyze(plan):
    with DurableLedger(within_root(plan['ledger_path'])) as ledger:
        rows=ledger.records()
    require(rows and rows[0]=={'kind':'review_started','plan_sha256':digest(plan)},'PLAN_CHANGED')
    chain=verify_ledger(within_root(plan['ledger_path']))
    reserves=[r for r in rows if r['kind']=='request_reserved']
    receipts=[r for r in rows if r['kind']=='request_settled']
    require(len(receipts)<=len(reserves)<=len(receipts)+1,'INVALID_ACCOUNTING')
    spent=Decimal(0)
    for i,r in enumerate(reserves):
        require(r['request_number']==i+1 and money(r['confirmed_spent_usd'])==spent and spent+money(r['reserved_usd'])<=7,'INVALID_RESERVATION')
        if i<len(receipts):
            receipt=receipts[i]
            require(receipt['request_number']==i+1 and money(receipt['cost_usd'])<=money(r['reserved_usd']),'INVALID_SETTLEMENT')
            spent+=money(receipt['cost_usd'])
    require(len({r['request_id'] for r in receipts})==len(receipts),'DUPLICATE_RECEIPT')
    wires=[r['payload'] for r in rows if r['kind']=='wire_request']
    responses=[r['body'] for r in rows if r['kind']=='wire_response']
    starts=[r for r in rows if r['kind']=='review_call_started']
    completions=[r for r in rows if r['kind']=='review_completion']
    recorded=[r for r in rows if r['kind']=='review_output']
    require(len(recorded)<=len(completions)<=len(recorded)+1,'INVALID_OUTPUT_COUNT')
    for i,c in enumerate(completions):
        c=c['completion']; body=responses[i]
        require(c['request_id']==receipts[i]['request_id']==body['id'] and c['usage']==body['usage'] and c['message']==body['choices'][0]['message'] and c['finish_reason']==body['choices'][0]['finish_reason'] and money(c['usage']['cost'])==money(receipts[i]['cost_usd']),'RESPONSE_RECEIPT_CHANGED')
        require(all(wires[i][k]==starts[i]['request'][k] for k in ('messages','response_format','max_tokens','seed')) and wires[i]['provider']['only']==['openai'] and wires[i]['provider']['allow_fallbacks'] is False and wires[i]['model']==plan['model'],'WIRE_CHANGED')
    if rows[-1]['kind']=='review_complete':
        require(len(recorded)==len(completions)==len(receipts)==len(reserves)==len(wires)==len(responses)==84 and money(rows[-1]['cost_usd'])==spent and rows[-1]['requests']==84,'INCOMPLETE_TERMINAL_RECORD')
    pairs=[]; position=0
    for task in plan['tasks']:
        outputs={}; scores={}
        for stage in stages(task['index']):
            if position>=len(recorded):
                scores[stage]={'valid':False,'decision_regret':2.0,'cause':'uncompleted'}
                continue
            req=request(task,stage,outputs,plan['development_master_seed'])
            require(starts[position]=={'kind':'review_call_started','task_index':task['index'],'stage':stage,'request':req},'REQUEST_CHANGED')
            value,error=normalize(Completion(**completions[position]['completion']),task)
            require(recorded[position]=={'kind':'review_output','task_index':task['index'],'stage':stage,'value':value,'error':error},'OUTPUT_CHANGED')
            outputs[stage]=value
            scores[stage]=ActionValue(task['spec'],task['wallet']).score(value,task['state'])
            position+=1
        pairs.append({'task_index':task['index'],'scores':scores,'N_minus_C':scores['N']['decision_regret']-scores['C']['decision_regret'],'S_minus_C':scores['S2']['decision_regret']-scores['C']['decision_regret']})
    return {'complete':rows[-1]['kind']=='review_complete','cost_usd':str(spent),'unresolved_requests':len(reserves)-len(receipts),'ledger_verification':chain,'pairs':pairs}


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
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    main()
