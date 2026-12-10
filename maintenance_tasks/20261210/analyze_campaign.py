"""Read-only reconciliation and reconstruction of resource-limited repair attempts."""
import argparse
import copy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'runner_v2'))
from common import canonical,legacy,sha
import provider


def analyze(directory):
    directory=Path(directory)
    previous='0'*64;events=[]
    for line in (directory/'events.jsonl').read_text().splitlines():
        row=json.loads(line);digest=row.pop('hash')
        assert row['previous']==previous,'CHAIN_PREDECESSOR'
        assert hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':')).encode()).hexdigest()==digest,'CHAIN_DIGEST'
        previous=digest;events.append(row['event'])
    result=json.loads((directory/'result.json').read_text())
    assert events[-1]['kind']=='campaign_ended' and events[-1]['result']==result
    assert events[0]['kind']=='campaign_started' and events[0]['mode']=='paid'
    plan=events[0]['plan'];settled=[e for e in events if e['kind']=='settled']
    raw=[e for e in events if e['kind']=='provider_response']
    requests=[e for e in events if e['kind']=='provider_request']
    assert len(requests)==len(raw)==len(settled)==result['new_paid_requests']
    identities=[e['id'] for e in settled];assert len(set(identities))==len(identities)
    for response,settlement in zip(raw,settled):
        receipt=provider.receipt(json.loads(response['raw']))
        assert response['attempt']==settlement['attempt']
        assert all(settlement[k]==v for k,v in receipt.items())
    spent=sum((Decimal(e['cost']) for e in settled),Decimal(0))
    assert spent==Decimal(result['billing']['known_settled_usd'])
    assert result['billing']['unresolved'] is None
    attempts=[]
    for outcome in result['outcomes']:
        name=outcome['attempt'];condition=name.rsplit('_',1)[1]
        rows=[e for e in events if e.get('attempt')==name];contexts={}
        for e in rows:
            role=e.get('role')
            if e['kind']=='provider_request':contexts[role]=copy.deepcopy(e['payload']['messages'])
            elif e['kind']=='provider_response':
                body=json.loads(e['raw'])
                contexts[role].append({'role':'assistant','content':body.get('choices',[{}])[0].get('message',{}).get('content') or ''})
            elif e['kind']=='tool_result':contexts[role].append({'role':'user','content':'Tool result: '+canonical(e['result'])})
            elif e['kind']=='messages_delivered' and role in contexts:
                contexts[role].append({'role':'user','content':'Addressed messages: '+canonical(e['messages'])})
        billing=result['billing']['attempts'][name]
        assert billing['tokens']==sum(e['tokens'] for e in rows if e['kind']=='settled')
        assert Decimal(billing['spent'])==sum((Decimal(e['cost']) for e in rows if e['kind']=='settled'),Decimal(0))
        diagnosis=None
        if outcome['error']=='ValueError: RESOURCE_LIMIT':
            roles=legacy.ROLES[condition];next_role=roles[billing['calls']%len(roles)]
            q=provider.quote(provider.payload(contexts[next_role]))
            diagnosis={'next_role':next_role,'next_request_token_reservation':q['tokens'],
                       'used_plus_reservation':billing['tokens']+q['tokens'],
                       'token_ceiling':plan['limits']['tokens'],
                       'token_reservation_would_exceed_limit':billing['tokens']+q['tokens']>plan['limits']['tokens'],
                       'next_request_dollar_reservation':q['dollars'],
                       'dollars_would_exceed_attempt_cap':Decimal(billing['spent'])+Decimal(q['dollars'])>Decimal(plan['limits']['dollars'])}
            assert diagnosis['token_reservation_would_exceed_limit'] or billing['calls']>=plan['limits']['calls'] or billing['tools']>=plan['limits']['tools']
        patch=json.loads((directory/name/'patch_manifest.json').read_text())
        attempts.append({'attempt':name,'status':outcome['status'],'error':outcome['error'],
                         'score_status':outcome['score']['status'],'accepted':outcome['score']['accepted'],
                         'calls':billing['calls'],'billed_tokens':billing['tokens'],'cost_usd':billing['spent'],
                         'repair_seconds':billing['elapsed_seconds'],
                         'changed_source_files':len(patch['changed_sources_sha256']),
                         'successful_edits':sum(e['kind']=='tool_result' and isinstance(e['result'],dict) and 'written_bytes' in e['result'] for e in rows),
                         'action_errors':[e['result']['action_error'] for e in rows if e['kind']=='tool_result' and isinstance(e['result'],dict) and 'action_error' in e['result']],
                         'resource_diagnosis':diagnosis})
    by_condition={c:{'cost_usd':str(sum((Decimal(a['cost_usd']) for a in attempts if a['attempt'].endswith('_'+c)),Decimal(0))),
                     'calls':sum(a['calls'] for a in attempts if a['attempt'].endswith('_'+c)),
                     'tokens':sum(a['billed_tokens'] for a in attempts if a['attempt'].endswith('_'+c)),
                     'accepted':sum(a['accepted'] for a in attempts if a['attempt'].endswith('_'+c))} for c in ('solo','team')}
    return {'schema':'maintenance-paid-campaign-audit-v1','ledger_records':len(events),'ledger_head':previous,
            'ledger_sha256':sha(directory/'events.jsonl'),'campaign_result_sha256':sha(directory/'result.json'),
            'receipts_verified':len(settled),'total_cost_usd':str(spent),'unresolved_charges':0,
            'campaign_status':result['status'],'attempts':attempts,'by_condition':by_condition,
            'interpretation':'Development results under this frozen runner. Non-submissions are not acceptance-test failures. Diagnose reservation/tool constraints before drawing conclusions about collaboration.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();report=analyze(args.campaign)
    with args.output.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
