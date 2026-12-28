"""Offline counterfactuals from the v3 paid journal. No network, no model calls.

Each cause is changed alone, then both together:
  reserve  - same calls and same forgetting; only the token set-aside changes
  memory   - same v3 set-aside; calls that returned nothing new to that role are
             dropped and everything distinct it saw stays in its prompt
These replay logged evidence. They cannot show what the model would have done next.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'collective_runs/MAINTENANCE_V3_LIVE_CAMPAIGN_20261228'
BASE='d812414a4fcc1a8b2db3e52b050ec92641f5610c'
sys.path.insert(0,str(ROOT/'maintenance_tasks/20261209/acceptance'))
import reference_variants
TOKENS=60000;CALLS=40;ROLES={'solo':['solo'],'team':['implementer','reviewer','integrator']}


def size(v):return len(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
def v3_reserve(request_bytes):return request_bytes+4096+4096
def tight_reserve(request_bytes):return math.ceil(request_bytes/3)+2048
def no_reserve(request_bytes):return 0


def required_spans(task):
    """Source bytes the known reference fix replaces; other valid fixes may differ."""
    found=[];original=reference_variants.replace
    reference_variants.replace=lambda root,path,old,new:found.append((path,old))
    marker=Path(__import__('tempfile').mkdtemp())
    (marker/'.MAINTENANCE_VALIDATION_ONLY').write_text('')
    try:reference_variants.apply(task,marker)
    finally:
        reference_variants.replace=original;(marker/'.MAINTENANCE_VALIDATION_ONLY').unlink();marker.rmdir()
    spans=[]
    for path,old in found:
        data=subprocess.run(['git','show',BASE+':'+path],cwd=ROOT,capture_output=True,check=True).stdout
        if data.count(old.encode())!=1:raise ValueError('REFERENCE_SPAN')
        start=data.index(old.encode());spans.append((path,start,start+len(old.encode())))
    return spans


class Seen:
    """Distinct evidence returned to one role."""
    def __init__(self):self.bytes={};self.other=set();self.text={}
    def add(self,action,result):
        new=False
        def cover(path,start,text):
            nonlocal new
            known=self.bytes.setdefault(path,{})
            for i,b in enumerate(text.encode()):
                if start+i not in known:known[start+i]=b;new=True
        if action['kind']=='read' and 'text' in result:cover(result['path'],result['offset'],result['text'])
        elif action['kind']=='search' and 'matches' in result:
            query=('query',action['text'],action.get('prefix',''),action.get('offset',0))
            if not result['matches'] and query not in self.other:new=True
            self.other.add(query)
            for m in result['matches']:cover(m['path'],m['byte_offset'],m['excerpt'])
        else:
            key=(json.dumps(action,sort_keys=True),json.dumps(result,sort_keys=True))
            if key not in self.other:new=True
            self.other.add(key)
        return new
    def covers(self,spans):return all(all(i in self.bytes.get(p,{}) for i in range(a,b)) for p,a,b in spans)
    def carried(self):
        """Prompt bytes for all distinct evidence, merged into file ranges."""
        blocks=[]
        for path,known in self.bytes.items():
            keys=sorted(known);start=previous=None;run=[]
            for k in keys+[None]:
                if previous is None or k!=previous+1:
                    if run:blocks.append({'path':path,'offset':start,'text':bytes(run).decode('utf-8','replace')})
                    start=k;run=[]
                if k is not None:run.append(known[k])
                previous=k
        return size([blocks,sorted(map(str,self.other))])


def prompt_view(messages):
    seen=Seen()
    for m in messages:
        if m['role']=='user' and m['content'].startswith('Tool result: '):
            r=json.loads(m['content'][13:])
            if 'text' in r:seen.add({'kind':'read'},r)
            elif 'matches' in r:seen.add({'kind':'search','text':''},r)
    return seen


def load():
    rows=[json.loads(l)['event'] for l in (RUN/'events.jsonl').read_text().splitlines()];attempts={};step=None
    for e in rows:
        k=e['kind']
        if k=='context_selected':step={'role':e['role'],'bytes':e['request_bytes'],'action':None}
        elif k=='provider_request':step['messages']=e['payload']['messages']
        elif k=='provider_response':
            u=json.loads(e['raw'])['usage'];step.update(prompt=u['prompt_tokens'],output=u['completion_tokens'])
        elif k=='action':step['action']=e['action']
        elif k=='tool_result':step['result']=e['result'];attempts.setdefault(e['attempt'],[]).append(step)
    return attempts


def continue_same(used,done,per_call,request_bytes,reserve):
    """Further calls possible at the attempt's own average size and cost."""
    extra=0
    while done+extra<CALLS and used+max(per_call,reserve(request_bytes))<=TOKENS:
        used+=per_call;extra+=1
    return extra


def memory_replay(steps,fit,reserve,spans):
    roles=list(dict.fromkeys(s['role'] for s in steps));seen={r:Seen() for r in roles}
    base={r:next(s['bytes'] for s in steps if s['role']==r) for r in roles}
    used=calls=0;all_seen_at=None;stopped=False;largest=0;output=statistics.mean(s['output'] for s in steps)
    for s in steps:
        r=s['role'];request=base[r]+seen[r].carried();largest=max(largest,request)
        trial=Seen();trial.bytes={p:dict(v) for p,v in seen[r].bytes.items()};trial.other=set(seen[r].other)
        # Invalid replies stay: better memory does not fix them.
        if s['action'] is not None and not trial.add(s['action'],s['result']):continue
        cost=fit(request)+s['output']
        if used+max(cost,reserve(request))>TOKENS or calls>=CALLS:stopped=True;break
        used+=cost;calls+=1;seen[r]=trial
        if all_seen_at is None and trial.covers(spans):all_seen_at=calls
    request=max(base[r]+seen[r].carried() for r in roles)
    spare=0 if stopped else continue_same(used,calls,fit(request)+output,request,reserve)
    return {'useful_calls':calls,'tokens':round(used),'stopped_before_end_of_log':stopped,
            'target_code_seen_at_call':all_seen_at,'calls_left':spare,'largest_request_bytes':largest}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    attempts=load();flat=[s for v in attempts.values() for s in v]
    xs=[s['bytes'] for s in flat];ys=[s['prompt'] for s in flat]
    line=statistics.linear_regression(xs,ys);fit=lambda b:line.slope*b+line.intercept
    result={'schema':'maintenance-v4-design-counterfactuals-v1','paid_requests':0,'source_journal':str((RUN/'events.jsonl').relative_to(ROOT)),
      'reserve_accuracy':{'calls':len(flat),'prompt_tokens_per_byte_max':max(y/x for x,y in zip(xs,ys)),
        'v3_prompt_reserve_over_actual_mean':statistics.mean((x+4096)/y for x,y in zip(xs,ys)),
        'largest_output_tokens':max(s['output'] for s in flat),
        'calls_exceeding_tight_token_reserve':sum(s['prompt']+s['output']>tight_reserve(s['bytes']) for s in flat),
        'fit_max_abs_error_tokens':max(abs(fit(x)-y) for x,y in zip(xs,ys))},'attempts':{}}
    for name,steps in attempts.items():
        task,condition=name.split('_');spans=required_spans(task)
        used=sum(s['prompt']+s['output'] for s in steps);per=used/len(steps);avg=statistics.mean(s['bytes'] for s in steps)
        seen={};new=0;first=None;view=[]
        for i,s in enumerate(steps,1):
            if prompt_view(s['messages']).covers(spans):view.append(i)
            q=seen.setdefault(s['role'],Seen())
            if s['action'] is not None:new+=q.add(s['action'],s['result'])
            if first is None and q.covers(spans):first=i
        result['attempts'][name]={'calls':len(steps),'tokens':used,'calls_returning_something_new':new,
          'invalid_replies':sum(s['action'] is None for s in steps),
          'reference_edits':len(spans),'minimum_repair_calls':len(spans)+2,
          'calls_after_target_code_seen':None if first is None else len(steps)-first,
          'control_extra_calls_v3_reserve':continue_same(used,len(steps),per,steps[-1]['bytes'],v3_reserve),'target_code_seen_by_one_role_at_call':first,'requests_with_all_target_code_in_view':view,
          'reserve_only':{'extra_calls_tight':continue_same(used,len(steps),per,avg,tight_reserve),
                          'extra_calls_no_reserve':continue_same(used,len(steps),per,avg,no_reserve)},
          'memory_only':memory_replay(steps,fit,v3_reserve,spans),'both':memory_replay(steps,fit,tight_reserve,spans)}
    assert all(r['control_extra_calls_v3_reserve']==0 for r in result['attempts'].values()),'CONTROL'
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['reserve_accuracy']))
    for n,r in result['attempts'].items():
        m,b=r['memory_only'],r['both']
        print(n,'| calls',r['calls'],'new',r['calls_returning_something_new'],'seen@',r['target_code_seen_by_one_role_at_call'],'after',r['calls_after_target_code_seen'],'in view',len(r['requests_with_all_target_code_in_view']),'need',r['minimum_repair_calls'],
              '| reserve +',r['reserve_only']['extra_calls_tight'],'/',r['reserve_only']['extra_calls_no_reserve'],
              '| memory',m['useful_calls'],m['tokens'],'left',m['calls_left'],'| both left',b['calls_left'],'bytes',b['largest_request_bytes'])

if __name__=='__main__':main()
