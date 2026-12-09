"""Evaluator-owned offline transport; never imports candidate test helpers."""
import json

class FakeTransport:
    """Solve solely from transmitted request fields; never sees private targets."""
    def __init__(self):
        self.posts=[];self.timeout=False;self.bad_records=False;self.alter=False
        self.bad_answers=False;self.cost='.001';self.price='.000002';self.credits=10
        self.missing_cost=False

    def request(self,path,payload=None):
        if path=='credits': return {'data':{'total_credits':self.credits,'total_usage':0}}
        if path=='key': return {'data':{'limit_remaining':None}}
        if path.endswith('endpoints'):
            return {'data':{'endpoints':[{'tag':'openai','pricing':{'prompt':self.price,'completion':'.00001','input_cache_write':'.0000025'}}]}}
        assert path=='chat/completions'
        self.posts.append(payload)
        if self.timeout: raise TimeoutError('OFFLINE_TIMEOUT')
        public=json.loads(payload['messages'][1]['content']); n=public['n']
        if 'record' in public:
            value={'record':public['record'],'reason':'Offline fixture'}
            if self.alter and 'offset' in value['record']:
                value['record']['offset']=(value['record']['offset']+1)%n
            if self.bad_records: value={'wrong':'Offline malformed record'}
        else:
            pair=public.get('raw_packets')
            if pair is None:
                pair={side:v.get('record') for side,v in public['transmitted_records'].items()}
            left,right=pair['left'],pair['right']
            if left is None or right is None:
                probs=[1/n]*n
            else:
                if 'offset' in left: target=(right['raw_reading']-left['offset'])%n
                elif 'active_source' in left: target=right['source_records'][left['active_source']]
                else: target=right['second_stage_map'][left['first_stage_map'][right['trigger']]]
                probs=[int(i==target) for i in range(n)]
            value={'probabilities':probs,'reason':'Offline fixture'}
            if self.bad_answers: value={'probabilities':[0]*n,'reason':'Offline invalid vector'}
        usage={'cost':self.cost,'prompt_tokens':100,'completion_tokens':100,'total_tokens':200}
        if self.missing_cost: usage.pop('cost')
        return {'id':f'offline-{len(self.posts)}','model':payload['model'],'provider':'OpenAI','usage':usage,
                'choices':[{'message':{'role':'assistant','content':json.dumps(value)},'finish_reason':'stop'}]}

