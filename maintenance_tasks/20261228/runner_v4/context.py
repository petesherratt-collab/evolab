"""What the model is shown: everything it has looked up, without duplicates."""
from decimal import Decimal
from common import canonical, LIMITS, Stop
import provider

MAX_REQUEST_BYTES=20000
EVIDENCE_BYTES=10000
INDEX_BYTES=1000
PLAN_BYTES=300
EDIT_VIEW_BYTES=1800


def encoded_size(value):
    return len(canonical(value).encode())


def clipped(text,limit):
    low,high=0,len(text)
    while low<high:
        middle=(low+high+1)//2
        if encoded_size(text[:middle])<=limit:low=middle
        else:high=middle-1
    return text[:low]


def boundary(data,position):
    """Move back to the start of a UTF-8 character."""
    while 0<position<len(data) and data[position]&0xC0==0x80:position-=1
    return position


class Store:
    """Disjoint file chunks and completed lookups, evicted least recently used first."""
    def __init__(self):
        self.chunks=[];self.queries={};self.index=[];self.unlisted=0;self.tick=0;self.evictions=0

    def begin_turn(self):
        """Everything touched in one turn shares a tick, so all of it is protected."""
        self.tick+=1

    def covers(self,path,start,end):
        for c in sorted((c for c in self.chunks if c['path']==path),key=lambda c:c['start']):
            if c['start']<=start<c['start']+len(c['data']):start=c['start']+len(c['data'])
        return start>=end

    def add_text(self,path,start,data):
        """Store only bytes not already held; mark everything touched as recent."""
        position=start;end=start+len(data);new=[]
        for c in sorted((c for c in self.chunks if c['path']==path),key=lambda c:c['start']):
            finish=c['start']+len(c['data'])
            if finish<=start or c['start']>=end:continue
            c['tick']=self.tick
            if c['start']>position:new.append((position,c['start']))
            position=max(position,finish)
        if position<end:new.append((position,end))
        for a,b in new:self.chunks.append({'path':path,'start':a,'data':data[a-start:b-start],'tick':self.tick})
        self.index=[e for e in self.index if not (e[0]=='text' and e[1]==path and start<=e[2] and e[3]<=end)]

    def add_query(self,key,shown):
        self.queries[key]={'shown':shown,'tick':self.tick}
        self.index=[e for e in self.index if e!=('query',key)]

    def edited(self,path,position,old_bytes,new_bytes,data):
        """Keep unchanged text at its new offsets, and show the edit with its surroundings."""
        kept=[];end=position+old_bytes;shift=new_bytes-old_bytes
        for c in self.chunks:
            if c['path']!=path:kept.append(c);continue
            a,b=c['start'],c['start']+len(c['data'])
            for x,y,move in ((a,min(b,position),0),(max(a,end),b,shift)):
                if x<y:kept.append({**c,'start':x+move,'data':data[x+move:y+move]})
        self.chunks=kept;self.forget_lookups(path)
        # Old offsets for this file are no longer valid pointers.
        self.index=[e for e in self.index if not (e[0]=='text' and e[1]==path)]
        first=data.rfind(b'\n',0,max(0,position-200))+1
        last=data.find(b'\n',position+new_bytes+200);last=len(data) if last<0 else last+1
        if last-first>EDIT_VIEW_BYTES:
            first=boundary(data,max(first,position-200));last=boundary(data,min(last,first+EDIT_VIEW_BYTES))
        self.add_text(path,first,data[first:last])

    def replaced_file(self,path,data):
        self.chunks=[c for c in self.chunks if c['path']!=path];self.forget_lookups(path)
        self.index=[e for e in self.index if not (e[0]=='text' and e[1]==path)]
        self.add_text(path,0,data[:boundary(data,EDIT_VIEW_BYTES)])

    def forget_lookups(self,path):
        # A changed file can change any search or listing whose scope includes it.
        self.queries={k:q for k,q in self.queries.items() if not path.startswith(k[2])}

    def evict(self):
        """Drop the oldest item, but never the evidence just returned."""
        items=[(c['tick'],0,i) for i,c in enumerate(self.chunks)]+[(q['tick'],1,k) for k,q in self.queries.items()]
        items=[x for x in items if x[0]<self.tick]
        if not items:return False
        _,kind,which=min(items,key=lambda x:(x[0],x[1],str(x[2])))
        if kind==0:
            c=self.chunks.pop(which);self.index.append(('text',c['path'],c['start'],c['start']+len(c['data'])))
        else:self.queries.pop(which);self.index.append(('query',which))
        self.evictions+=1
        return True

    def render(self):
        files=[]
        for c in sorted(self.chunks,key=lambda c:(c['path'],c['start'])):
            if files and files[-1]['path']==c['path'] and files[-1]['end']==c['start']:
                files[-1]['data']+=c['data'];files[-1]['end']+=len(c['data'])
            else:files.append({'path':c['path'],'offset':c['start'],'end':c['start']+len(c['data']),'data':c['data']})
        removed=[f'{e[1]} bytes {e[2]}-{e[3]}' if e[0]=='text' else f'{e[1][0]} {e[1][1]!r} in {e[1][2]!r} from {e[1][3]}' for e in self.index]
        while encoded_size(removed)>INDEX_BYTES:
            removed.pop(0);self.index.pop(0);self.unlisted+=1
        view={'files':[{'path':f['path'],'offset':f['offset'],'end':f['end'],'text':f['data'].decode('utf-8')} for f in files],
              'lookups':[q['shown'] for q in sorted(self.queries.values(),key=lambda q:q['tick'])]}
        if removed:view['removed_reread_if_needed']=removed
        if self.unlisted:view['older_removals_not_listed']=self.unlisted
        return view

    def trim(self,limit=EVIDENCE_BYTES):
        while encoded_size(self.render())>limit and self.evict():pass


class Context:
    def __init__(self,pinned,reserve=provider.token_reserve):
        self.pinned=pinned;self.reserve=reserve;self.store=Store();self.plan='';self.turns=[]
        self.activity=[];self.calls=0;self.last_size=encoded_size(pinned)

    def append(self,raw,action,result,workspace):
        """Record one completed turn and return exactly what the model will be shown."""
        self.calls+=1;self.store.begin_turn();shown=dict(result)
        if action is not None:
            plan=action.get('plan','');self.plan=clipped(plan,PLAN_BYTES) if isinstance(plan,str) else ''
            if 'action_error' not in result:shown=self.absorb(action,result,workspace)
        text=raw if action is None else canonical({k:v for k,v in action.items() if k!='plan'})
        if encoded_size(text)>1000:text=clipped(text,600)+' [clipped; full reply is in the audit log]'
        self.turns=(self.turns+[[{'role':'assistant','content':text},{'role':'user','content':'Tool result: '+canonical(shown)}]])[-2:]
        self.store.trim()
        return shown

    def absorb(self,action,result,workspace):
        kind=action['kind'];store=self.store
        if kind=='read' and result['text']:
            data=result['text'].encode();start=result['offset'];end=start+len(data)
            known=store.covers(result['path'],start,end);store.add_text(result['path'],start,data)
            return {'path':result['path'],'offset':start,'end':end,'next_offset':result['next_offset'],
                    'evidence':'ALREADY SHOWN. Nothing new.' if known else 'Added to evidence.'}
        if kind=='search':
            key=('search',action['text'],action.get('prefix',''),action.get('offset',0))
            spans=[];hits=[]
            for m in result['matches']:
                data=m['excerpt'].encode();a=m['byte_offset']
                # An undecodable line is shown in the lookup, not stored as file text.
                exact=(workspace/m['path']).read_bytes()[a:a+len(data)]==data
                hits.append(f"{m['path']}:{m['line']}@{a}"+('' if exact else ' '+m['excerpt']))
                if exact and data:spans.append((m['path'],a,data))
            known=key in store.queries and all(store.covers(p,a,a+len(d)) for p,a,d in spans)
            for p,a,d in spans:store.add_text(p,a,d)
            entry={'search':key[1],'prefix':key[2],'offset':key[3],'hits':hits,'next_offset':result['next_offset']}
            if result['skipped_large_files']:entry['skipped_large_files']=result['skipped_large_files']
            store.add_query(key,entry)
            return {'hits':len(hits),'next_offset':result['next_offset'],
                    'evidence':'ALREADY SHOWN. Nothing new.' if known else 'Added to evidence.' if hits else 'No matches.'}
        if kind=='list':
            key=('list','',action.get('prefix',''),action.get('offset',0));known=key in store.queries
            store.add_query(key,{'list':key[2],'offset':key[3],**result})
            return {'paths':len(result['paths']),'next_offset':result['next_offset'],
                    'evidence':'ALREADY SHOWN. Nothing new.' if known else 'Added to evidence.'}
        if kind in ('replace','write'):
            data=(workspace/action['path']).read_bytes()
            if kind=='replace':store.edited(action['path'],result['position'],result['old_bytes'],result['new_bytes'],data)
            else:store.replaced_file(action['path'],data)
            self.note({'edit':action['path'],'call':self.calls})
            return {**result,'evidence':'Updated to the current source.'}
        if kind=='test':self.note({'test':action['module'],'exit_code':result['exit_code'],'call':self.calls})
        return dict(result)

    def note(self,entry):
        self.activity=(self.activity+[entry])[-8:]

    def select(self,billing):
        turns=self.turns
        while True:
            left=LIMITS['tokens']-billing['tokens']
            # A rough guide for the model; the limits themselves are checked below.
            typical=self.last_size*.21+100
            calls=min(LIMITS['calls']-billing['calls'],1+max(0,int((left-self.reserve(self.last_size))/typical)))
            state={'allowance':{'tokens_used':billing['tokens'],'tokens_left':left,'calls_used':billing['calls'],'calls_left_estimate':max(1,calls)},
                   'your_plan':self.plan,'edits_and_tests':self.activity,'evidence':self.store.render()}
            messages=[*self.pinned,{'role':'user','content':canonical(state)}]
            for turn in turns:messages.extend(turn)
            request=provider.payload(messages);size=encoded_size(request)
            if size<=MAX_REQUEST_BYTES:break
            if self.store.evict():continue
            if len(turns)>1:turns=turns[-1:];continue
            raise Stop('STOP_REQUEST_SIZE')
        quote=provider.quote(request,self.reserve)
        if billing['tokens']+quote['tokens']>LIMITS['tokens']:raise Stop('STOP_TOKENS')
        if billing['spent']+Decimal(quote['dollars'])>Decimal(LIMITS['dollars']):raise Stop('STOP_DOLLARS')
        self.last_size=size
        return request,quote,{'request_bytes':size,'evidence_bytes':encoded_size(state['evidence']),
                              'evictions':self.store.evictions,'retained_turns':len(turns)}
