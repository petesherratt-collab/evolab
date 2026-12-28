"""One solo attempt: bounded calls, persistent evidence, and one final score."""
import json
import time
from common import PACKAGE, LIMITS, Stop, assert_sources, legacy
import provider
import isolation
import evidence
from context import Context,clipped


def execute(workspace,action,remaining):
    kind=action.get('kind')
    if kind=='list':return evidence.listing(workspace,action)
    if kind=='search':return evidence.search(workspace,action)
    if kind=='read':return evidence.read(workspace,action)
    if kind in ('write','replace'):
        path=evidence.safe_path(workspace,action['path'],write=True);extra={}
        if kind=='replace':
            old,new=action['old'],action['new'];data=path.read_bytes()
            if not isinstance(old,str) or not old or not isinstance(new,str):raise ValueError('REPLACEMENT_TEXT')
            if data.count(old.encode())!=1:raise ValueError('REPLACEMENT_NOT_UNIQUE: found '+str(data.count(old.encode())))
            position=data.index(old.encode());content=data.replace(old.encode(),new.encode(),1)
            extra={'position':position,'old_bytes':len(old.encode()),'new_bytes':len(new.encode())}
        else:
            if not isinstance(action['content'],str):raise ValueError('CONTENT_TEXT')
            content=action['content'].encode()
        if len(content)>200000:raise ValueError('FILE_TOO_LARGE')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
        return {'written_bytes':len(content),**extra}
    if kind=='test':
        result=isolation.public_tests(workspace,action['module'],timeout=max(.1,min(90,remaining)))
        return {**evidence.bounded_test_result(result),'_audit_full_output':result['output']}
    if kind=='finish':return {'submitted':True}
    raise ValueError('ACTION_SCOPE')


def attempt(workspace,task,condition,transport,wallet,journal,plan,output,execution_mode='offline_fake_provider',make_context=Context):
    if execution_mode=='paid':
        if not isinstance(transport,provider.HTTP) or getattr(transport,'offline_only',False):raise ValueError('PAID_TRANSPORT_REQUIRED')
        if make_context is not Context:raise ValueError('PAID_CONTEXT_FIXED')
    elif execution_mode in ('offline_fake_provider','paid_path_simulation'):
        if getattr(transport,'offline_only',False) is not True:raise ValueError('OFFLINE_TRANSPORT_REQUIRED')
    else:raise ValueError('EXECUTION_MODE')
    if condition!='solo':raise ValueError('SOLO_ONLY')
    name=task+'_'+condition;wallet.begin(name);billing=wallet.attempts[name]
    brief=(workspace/'TASK.md').read_text();contract=(workspace/'ACCEPTANCE_CONTRACT.md').read_text()
    context=make_context([{'role':'system','content':(PACKAGE/'PROMPT.txt').read_text()},{'role':'user','content':brief+'\n\n'+contract}])
    status='incomplete';error=None;error_kind=None
    output.mkdir(parents=True,exist_ok=False)
    journal.append({'kind':'attempt_started','attempt':name})
    try:
        while status!='submitted':
            assert_sources(plan)
            if wallet.remaining_time(name)<=0:raise Stop('STOP_TIME')
            if billing['calls']>=LIMITS['calls']:raise Stop('STOP_CALLS')
            request,reservation,selection=context.select(billing)
            journal.append({'kind':'context_selected','attempt':name,**selection})
            # Endpoint metadata is free, but a failure prevents the next paid request.
            metadata=transport.request('models/'+provider.MODEL+'/endpoints',timeout=min(30,max(.1,wallet.remaining_time(name))))
            provider.validate_endpoint(metadata)
            journal.append({'kind':'endpoint_checked','attempt':name,'metadata':metadata})
            wallet.reserve(name,reservation)
            journal.append({'kind':'provider_request','attempt':name,'payload':request})
            raw=transport.request('chat/completions',request,timeout=min(120,max(.1,wallet.remaining_time(name))))
            journal.append({'kind':'provider_response','attempt':name,'raw':raw})
            body=json.loads(raw);wallet.observe_cost(body);wallet.settle(name,provider.receipt(body))
            # Settlement is preserved even when the reply is invalid or over the allowance.
            reply=body.get('choices',[{}])[0].get('message',{}).get('content') or ''
            wallet.tool(name);action=None
            try:
                action,ignored=provider.action(body)
                journal.append({'kind':'action','attempt':name,'action':action,'ignored_extra_actions':ignored})
                result=execute(workspace,action,wallet.remaining_time(name))
                if action['kind']=='finish':status='submitted'
                if ignored:result['notice']=str(ignored)+' extra action(s) ignored. Send one per turn.'
            except (ValueError,KeyError,TypeError,OSError) as exc:
                result={'action_error':clipped(type(exc).__name__+': '+str(exc),1800)}
            if '_audit_full_output' in result:
                journal.append({'kind':'public_test_output','attempt':name,'output':result.pop('_audit_full_output')})
            shown=context.append(reply,action,result,workspace)
            journal.append({'kind':'tool_result','attempt':name,'result':result,'shown':shown})
    except Stop as exc:status,error,error_kind='stopped',str(exc),'allowance'
    except Exception as exc:status,error,error_kind='stopped',type(exc).__name__+': '+str(exc),'infrastructure'
    wallet.end(name)
    scoring_started=time.monotonic()
    # No acceptance result is ever shown to the model.
    legacy.preserve_patch(workspace,plan['workspace_manifest'],output)
    score={'accepted':False,'status':'not_submitted'}
    if status=='submitted':
        assert_sources(plan)
        try:score=isolation.final_score(workspace,task)
        except Exception as exc:score={'accepted':False,'status':'evaluation_error','error':type(exc).__name__+': '+str(exc)}
    outcome={'attempt':name,'status':status,'error':error,'error_kind':error_kind,'score':score,'scoring_seconds':time.monotonic()-scoring_started}
    (output/'outcome.json').write_text(json.dumps(outcome,indent=2)+'\n')
    journal.append({'kind':'attempt_ended',**outcome})
    return outcome
