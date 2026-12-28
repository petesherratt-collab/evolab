"""One nonstreaming OpenRouter call, with no retries, tools or model fallbacks."""
import json
import math
from decimal import Decimal
import urllib.request
import urllib.error
from common import MODEL, MODEL_VERSION, PROVIDER, MAX_OUTPUT, canonical, legacy

URL = 'https://openrouter.ai/api/v1/'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError('PROVIDER_REDIRECT_DENIED')


class HTTP:
    def __init__(self,key):
        if not isinstance(key,str) or not key.strip():
            raise ValueError('OPENROUTER_KEY_MISSING')
        self.key=key
        self.opener=urllib.request.build_opener(NoRedirect)

    def request(self,path,payload=None,timeout=60):
        if path not in ('models/'+MODEL+'/endpoints','credits','key','chat/completions'):
            raise ValueError('ENDPOINT_SCOPE')
        data=None if payload is None else canonical(payload).encode()
        request=urllib.request.Request(URL+path,data=data,headers={
            'Authorization':'Bearer '+self.key,'Content-Type':'application/json',
            'X-Title':'Evolab bounded maintenance repair'})
        try:
            with self.opener.open(request,timeout=timeout) as response:
                body=response.read(2*1024*1024+1)
        except urllib.error.HTTPError as exc:
            # Never retry a possibly billed failure. No request headers/key in logs.
            raise RuntimeError('OPENROUTER_HTTP_'+str(exc.code)) from None
        if len(body)>2*1024*1024:
            raise RuntimeError('PROVIDER_RESPONSE_TOO_LARGE')
        return body.decode('utf-8')


def validate_endpoint(raw):
    catalog=json.loads(raw)
    child_tags={e['tag'] for e in catalog['data']['endpoints'] if e['tag'].startswith('openai/')}
    if child_tags-{'openai/flex','openai/fast','openai/ultrafast'}:
        raise ValueError('UNRECOGNIZED_PROVIDER_SUBTIER')
    endpoints=[e for e in catalog['data']['endpoints'] if e['tag']==PROVIDER]
    if len(endpoints)!=1:
        raise ValueError('ENDPOINT_AMBIGUOUS')
    e=endpoints[0]
    if MODEL_VERSION not in e['name'] or e['provider_name']!='OpenAI' or e.get('service_tier') is not None:
        raise ValueError('MODEL_ENDPOINT_CHANGED')
    if not {'max_tokens','response_format','reasoning'}.issubset(e['supported_parameters']):
        raise ValueError('PARAMETERS_UNSUPPORTED')
    prices=e['pricing']
    limits={'prompt':'0.000002','completion':'0.00001','input_cache_read':'0.0000025','input_cache_write':'0.0000025'}
    for field,ceiling in limits.items():
        if legacy.money(prices[field])>Decimal(ceiling):
            raise ValueError('PRICE_CEILING: '+field)
    if legacy.money(prices.get('request',0))!=0:
        raise ValueError('REQUEST_FEE')
    # Reservation upper bounds are below 60k, so high-context pricing must not apply.
    for override in prices.get('overrides',[]):
        if legacy.integer(override['min_prompt_tokens'])<=60000:
            raise ValueError('LOW_CONTEXT_PRICE_OVERRIDE')
    if e.get('max_completion_tokens',0)<MAX_OUTPUT or e.get('context_length',0)<60000:
        raise ValueError('ENDPOINT_CONTEXT')
    return {'model':MODEL,'endpoint':PROVIDER,'version':MODEL_VERSION,
            'prompt_upper_usd':'0.0000025','output_upper_usd':'0.00001'}


def payload(messages):
    return {'model':MODEL,'messages':messages,'stream':False,'max_tokens':MAX_OUTPUT,
            'reasoning':{'effort':'low'},'response_format':{'type':'json_object'},
            'provider':{'only':[PROVIDER],'order':[PROVIDER],
                        'ignore':['openai/flex','openai/fast','openai/ultrafast'],
                        'allow_fallbacks':False,'require_parameters':True,
                        'max_price':{'prompt':2,'completion':10,'request':0}}}


def token_reserve(request_bytes):
    # Measured estimate, not a bound: v2 and v3 used at most 0.228 prompt tokens per byte.
    return math.ceil(request_bytes/3)+MAX_OUTPUT


def quote(request,reserve=token_reserve):
    # Money still uses the v3 worst case: one token per byte plus 4096 for framing.
    # Only the token allowance uses the measured estimate.
    size=len(canonical(request).encode('utf-8'));prompt=size+4096
    output=MAX_OUTPUT
    cost=Decimal(prompt)*Decimal('.0000025')+Decimal(output)*Decimal('.00001')
    return {'prompt':prompt,'output':output,'tokens':reserve(size),'dollars':str(cost)}


def receipt(body):
    usage=body['usage']
    if usage.get('is_byok') is not False or usage.get('deferred_tools_details'):
        raise ValueError('UNSUPPORTED_BILLING_MODE')
    prompt=legacy.integer(usage['prompt_tokens']);output=legacy.integer(usage['completion_tokens'])
    if legacy.integer(usage['total_tokens']) != prompt+output:
        raise ValueError('USAGE_TOTAL_MISMATCH')
    if body.get('model') not in (MODEL,MODEL_VERSION) or body.get('provider')!='OpenAI':
        raise ValueError('RESPONSE_ROUTE_CHANGED')
    details=usage.get('completion_tokens_details') or {}
    if legacy.integer(details.get('reasoning_tokens',0))>output:
        raise ValueError('REASONING_USAGE_MISMATCH')
    return {'id':body['id'],'cost':str(legacy.money(usage['cost'])),
            'prompt':prompt,'output':output,'tokens':prompt+output}


def action(body):
    choices=body['choices']
    if len(choices)!=1 or choices[0]['finish_reason']!='stop':
        raise ValueError('INCOMPLETE_MODEL_OUTPUT')
    message=choices[0]['message']
    if message.get('tool_calls') or not isinstance(message.get('content'),str):
        raise ValueError('INVALID_MODEL_ACTION')
    decoder=json.JSONDecoder();text=message['content'].strip();found=[]
    while text:
        # Every object must parse, so a malformed reply is still rejected whole.
        value,end=decoder.raw_decode(text)
        if not isinstance(value,dict):raise ValueError('ACTION_NOT_OBJECT')
        found.append(value);text=text[end:].strip()
    if not found:raise ValueError('ACTION_MISSING')
    return found[0],len(found)-1
