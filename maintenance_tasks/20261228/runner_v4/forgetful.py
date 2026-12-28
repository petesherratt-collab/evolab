"""A simulated model that knows only what is in its current prompt.

It is given the informative lookups the real v3 solo attempt made and the reference
edits. Until every lookup is visible at once it repeats the first missing one, as the
v3 logs show. It tests what the runner keeps in view, not repair skill. Imports nothing
from either runner, so the frozen v3 engine can use it unchanged.
"""
import json
import math


def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True)


class View:
    """Facts readable from one request, in the v3 or the v4 layout."""
    def __init__(self,messages):
        self.files={};self.lookups=set();self.done=[];action=None
        for m in messages[1:]:
            if m['role']=='assistant':
                try:action=json.loads(m['content'])
                except ValueError:action=None
                continue
            text=m['content']
            if text.startswith('Tool result: '):
                result=json.loads(text[13:])
                if 'action_error' in result or not isinstance(action,dict):continue
                if 'text' in result:self.add(result['path'],result['offset'],result['text'])
                for h in result.get('matches',[]):self.add(h['path'],h['byte_offset'],h['excerpt'])
                if action.get('kind') in ('search','list') and ('matches' in result or 'total' in result):self.lookups.add(self.key(action))
                if action.get('kind') in ('replace','test'):self.done.append((action,result))
            elif text.startswith('{'):
                try:state=json.loads(text)
                except ValueError:continue
                for f in state.get('evidence',{}).get('files',[]):self.add(f['path'],f['offset'],f['text'])
                for q in state.get('evidence',{}).get('lookups',[]):
                    self.lookups.add(('search',q['search'],q['prefix'],q['offset']) if 'search' in q else ('list','',q['list'],q['offset']))
                self.activity=state.get('edits_and_tests',[])
    activity=()
    @staticmethod
    def key(a):return (a['kind'],a.get('text','') if a['kind']=='search' else '',a.get('prefix',''),a.get('offset',0))
    def add(self,path,offset,text):
        for i,b in enumerate(text.encode()):self.files.setdefault(path,{})[offset+i]=b
    def text(self,path):
        """Visible source with a gap marker between separate ranges."""
        out=bytearray();last=None
        for i,b in sorted(self.files.get(path,{}).items()):
            if last is not None and i!=last+1:out+=b'\x00'
            out.append(b);last=i
        return bytes(out)


class Forgetful:
    def __init__(self,lookups,edits,sizes):self.lookups=lookups;self.edits=edits;self.sizes=sizes

    def visible(self,view,a):
        if a['kind']=='read':
            known=view.files.get(a['path'],{});end=min(self.sizes[a['path']],a.get('offset',0)+a.get('length',1600))
            return all(i in known for i in range(a.get('offset',0),end))
        return view.key(a) in view.lookups

    def choose(self,messages):
        view=View(messages)
        applied=[e for e in self.edits if e['new'].encode() in view.text(e['path'])
                 or any(a.get('kind')=='replace' and a.get('new')==e['new'] for a,_ in view.done)]
        if not applied:
            for a in self.lookups:
                if not self.visible(view,a):return a
        for e in self.edits:
            if e in applied:continue
            if e['old'].encode() in view.text(e['path']):return {'kind':'replace','path':e['path'],'old':e['old'],'new':e['new']}
            return next(a for a in self.lookups if a['kind']=='read' and a['path']==e['path'])
        last_edit=max([x['call'] for x in view.activity if 'edit' in x],default=0)
        tested=any('test' in x and x['exit_code']==0 and x['call']>last_edit for x in view.activity)
        tested=tested or (bool(view.done) and view.done[-1][0]['kind']=='test' and view.done[-1][1].get('exit_code')==0)
        return {'kind':'finish'} if tested else {'kind':'test','module':'tests.test_framework'}


def lookups_from_v3(journal,attempt):
    """Distinct informative lookups from one real v3 attempt, in order."""
    seen={};done=set();found=[];action=None
    for line in open(journal):
        e=json.loads(line)['event']
        if e.get('attempt')!=attempt:continue
        if e['kind']=='action':action=e['action']
        if e['kind']!='tool_result' or 'action_error' in e['result']:continue
        r=e['result'];new=False
        blocks=[(r['path'],r['offset'],r['text'])] if 'text' in r else [(h['path'],h['byte_offset'],h['excerpt']) for h in r.get('matches',[])]
        for path,start,text in blocks:
            known=seen.setdefault(path,set());span=set(range(start,start+len(text.encode())))
            if not span<=known:new=True;known|=span
        if action['kind']=='search' and not blocks and View.key(action) not in done:new=True
        if action['kind']=='search':done.add(View.key(action))
        if new:found.append({k:v for k,v in action.items() if k in ('kind','path','text','prefix','offset','length')})
    return found


def body(number,payload,content,model,cost_scale=1):
    # The v3 receipts used 0.19-0.211 prompt tokens per request byte.
    prompt=math.ceil(len(canonical(payload).encode())*.2115);output=math.ceil(len(content.encode())/3)+32
    return {'id':'offline-receipt-'+str(number),'model':model,'provider':'OpenAI',
      'usage':{'prompt_tokens':prompt,'completion_tokens':output,'total_tokens':prompt+output,
               'cost':format((prompt*.000002+output*.00001)*cost_scale,'.10f'),'is_byok':False},
      'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':content}}]}
