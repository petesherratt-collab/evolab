"""Persistent role contexts, explicitly delivered messages, and one final score."""
import json
from pathlib import Path
import time
from common import PACKAGE, LIMITS, canonical, assert_sources, legacy
import provider
import isolation


def execute(workspace,role,condition,action,mailboxes,remaining):
    kind=action['kind']
    if kind=='read':
        path=legacy.file_path(workspace,action['path'])
        with path.open('rb') as f:
            f.seek(legacy.integer(action.get('offset',0)));return f.read(16000).decode(errors='replace')
    if kind in ('write','replace'):
        if role=='reviewer':raise ValueError('REVIEWER_WRITE_DENIED')
        path=legacy.file_path(workspace,action['path'],write=True)
        if kind=='replace':
            old=action['old'];text=path.read_text()
            if not isinstance(old,str) or not old or text.count(old)!=1:raise ValueError('REPLACEMENT_NOT_UNIQUE')
            content=text.replace(old,action['new'],1).encode()
        else:content=action['content'].encode()
        if len(content)>200000:raise ValueError('FILE_TOO_LARGE')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
        return {'written_bytes':len(content)}
    if kind=='test':
        result=isolation.public_tests(workspace,action['module'],timeout=max(.1,min(90,remaining)))
        result['output']=result['output'][:32000]
        return result
    if kind=='message':
        recipient=action['to'];text=action['text']
        if condition!='team' or recipient not in mailboxes or not isinstance(text,str) or len(text.encode())>16000:
            raise ValueError('MESSAGE_SCOPE')
        mailboxes[recipient].append({'from':role,'text':text})
        return {'delivered_to':recipient}
    if kind=='finish':
        if role not in ('solo','integrator'):raise ValueError('SUBMIT_ROLE')
        return {'submitted':True}
    raise ValueError('ACTION_SCOPE')


def attempt(workspace,task,condition,transport,wallet,journal,plan,output):
    name=task+'_'+condition;wallet.begin(name)
    roles=legacy.ROLES[condition]
    brief=(workspace/'TASK.md').read_text();contract=(workspace/'ACCEPTANCE_CONTRACT.md').read_text()
    prompt=(PACKAGE/'PROMPT.txt').read_text()
    contexts={r:[{'role':'system','content':prompt},{'role':'user','content':f'Role: {r}. Condition: {condition}.\n\n'+brief+'\n\n'+contract}] for r in roles}
    mail={r:[] for r in roles};status='incomplete';error=None
    output.mkdir(parents=True,exist_ok=False)
    journal.append({'kind':'attempt_started','attempt':name})
    try:
        for index in range(LIMITS['calls']):
            role=roles[index%len(roles)]
            assert_sources(plan)
            if wallet.remaining_time(name)<=0:raise ValueError('WALL_LIMIT')
            if mail[role]:
                contexts[role].append({'role':'user','content':'Addressed messages: '+canonical(mail[role])})
                journal.append({'kind':'messages_delivered','attempt':name,'role':role,'messages':mail[role]})
                mail[role]=[]
            request=provider.payload(contexts[role]);reservation=provider.quote(request)
            # Endpoint metadata is free, but a failure prevents the next paid request.
            metadata=transport.request('models/'+provider.MODEL+'/endpoints',timeout=min(30,max(.1,wallet.remaining_time(name))))
            provider.validate_endpoint(metadata)
            journal.append({'kind':'endpoint_checked','attempt':name,'metadata':metadata})
            wallet.reserve(name,reservation)
            journal.append({'kind':'provider_request','attempt':name,'role':role,'payload':request})
            raw=transport.request('chat/completions',request,timeout=min(120,max(.1,wallet.remaining_time(name))))
            journal.append({'kind':'provider_response','attempt':name,'role':role,'raw':raw})
            body=json.loads(raw);wallet.observe_cost(body);wallet.settle(name,provider.receipt(body))
            # Preserve actual settlement even when the model's action is invalid.
            contexts[role].append({'role':'assistant','content':body.get('choices',[{}])[0].get('message',{}).get('content') or ''})
            wallet.tool(name)
            try:
                action=provider.action(body)
                journal.append({'kind':'action','attempt':name,'role':role,'action':action})
                result=execute(workspace,role,condition,action,mail,wallet.remaining_time(name))
                if action['kind']=='finish' and result.get('submitted'):status='submitted'
            except (ValueError,KeyError,TypeError,OSError) as exc:
                result={'action_error':type(exc).__name__+': '+str(exc)}
            journal.append({'kind':'tool_result','attempt':name,'role':role,'result':result})
            contexts[role].append({'role':'user','content':'Tool result: '+canonical(result)})
            if status=='submitted':break
    except Exception as exc:
        status='stopped';error=type(exc).__name__+': '+str(exc)
    wallet.end(name)
    scoring_started=time.monotonic()
    # No acceptance result is ever appended to model contexts.
    legacy.preserve_patch(workspace,plan['workspace_manifest'],output)
    score={'accepted':False,'status':'not_submitted'}
    if status=='submitted':
        assert_sources(plan)
        try:score=isolation.final_score(workspace,task)
        except Exception as exc:score={'accepted':False,'status':'evaluation_error','error':type(exc).__name__+': '+str(exc)}
    outcome={'attempt':name,'status':status,'error':error,'score':score,'scoring_seconds':time.monotonic()-scoring_started}
    (output/'outcome.json').write_text(json.dumps(outcome,indent=2)+'\n')
    journal.append({'kind':'attempt_ended',**outcome})
    return outcome
