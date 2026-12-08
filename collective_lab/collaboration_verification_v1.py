"""Independent posterior calculation for completed collaboration pilot decisions.

Read-only verification of saved outputs. No provider access or paid-run entry point.
"""
from functools import lru_cache
import json
from pathlib import Path
from .acquisition_revision_v2 import compile_public_model
from .collaboration_pilot_v1 import PREFIX, load_release
from .pilot_v16 import within_root, _sha256_file
from evolutionary_lab.evidence import verify_ledger


def independent_scores(task, proposals):
    spec=task['spec']; worlds=compile_public_model(spec)
    costs=[x['cost'] for x in spec['items']]
    ids={x['id']:i for i,x in enumerate(spec['items'])}
    faith=spec['regime_faithfulness']; base=spec['other_regime_probability']
    targets=[tuple(faith if f==r else base for f in range(5)) for r in range(5)]
    wallet=task['wallet']

    @lru_cache(None)
    def subset(state):
        return tuple((r,obs,w) for r,obs,w in worlds if all(obs[i]==v for i,v in state))

    @lru_cache(None)
    def gap(state):
        selected=subset(state); mass=sum(w for _,_,w in selected)
        posterior=[sum(w*targets[r][f] for r,_,w in selected)/mass for f in range(5)]
        return sum(w*sum((posterior[f]-targets[r][f])**2 for f in range(5)) for r,_,w in selected)/mass

    def after(state, bundle):
        masses={}
        for _,obs,w in subset(state):
            values=tuple(obs[i] for i in bundle)
            masses[values]=masses.get(values,0)+w
        total=sum(masses.values())
        children=[(w/total,best(tuple(sorted((*state,*zip(bundle,values)))))) for values,w in masses.items()]
        return tuple(sum(prob*value[j] for prob,value in children) for j in (0,1))

    @lru_cache(None)
    def best(state):
        owned=dict(state); spent=sum(costs[i] for i in owned)
        options=[(gap(state),float(spent))]
        for i,cost in enumerate(costs):
            if i not in owned and spent+cost<=wallet:
                options.append(after(state,(i,)))
        return min(options,key=lambda x:(round(x[0],12),round(x[1],12)))

    state=tuple(tuple(x) for x in task['state']); owned=dict(state)
    optimum=best(state); result={}
    for stage,value in proposals.items():
        if value=={'proposal_unavailable':True}:
            result[stage]={'regret':2.0,'excess':None}
            continue
        assert set(value)=={'action','items','reason'}
        assert isinstance(value['reason'],str) and len(value['reason'])<=500
        assert isinstance(value['items'],list) and len(set(value['items']))==len(value['items'])
        assert all(x in ids for x in value['items'])
        bundle=tuple(ids[x] for x in value['items'] if ids[x] not in owned)
        spent=sum(costs[i] for i in owned)
        if value['action']=='finish':
            assert value['items']==[]
            chosen=(gap(state),float(spent))
        else:
            assert value['action']=='buy' and bundle and spent+sum(costs[i] for i in bundle)<=wallet
            chosen=after(state,bundle)
        regret=max(0,chosen[0]-optimum[0])
        result[stage]={'regret':regret,'excess':max(0,chosen[1]-optimum[1]) if regret<=1e-10 else None}
    return result


def verify():
    plan=load_release(within_root(PREFIX+'_RELEASE.json'))
    result_path=within_root(PREFIX+'_RESULTS.json')
    result=json.loads(result_path.read_text())
    path=within_root(plan['ledger_path']); chain=verify_ledger(path)
    assert result['complete'] and not result['unresolved_requests']
    assert result['ledger_sha256']==_sha256_file(path)
    rows=[json.loads(line)['payload'] for line in path.read_text().splitlines()]
    outputs=[r for r in rows if r['kind']=='review_output']
    wires=[r['payload'] for r in rows if r['kind']=='wire_request']
    assert len(outputs)==len(wires)==84
    for req in wires:
        assert req['provider']['only']==['openai'] and req['provider']['allow_fallbacks'] is False
        assert req['reasoning']=={'effort':'medium'} and req['max_tokens']==1800
        assert req['model']==plan['model'] and 'tools' not in req
    comparisons=[]
    for task,pair in zip(plan['tasks'],result['pairs']):
        assert task['index']==pair['task_index']
        values={o['stage']:o['value'] for o in outputs if o['task_index']==task['index']}
        independent=independent_scores(task,values)
        for stage,value in independent.items():
            saved=pair['scores'][stage]
            assert abs(value['regret']-saved['decision_regret'])<1e-10
            if value['excess'] is None:
                assert saved['excess_spend_at_equal_quality'] is None
            else:
                assert abs(value['excess']-saved['excess_spend_at_equal_quality'])<1e-10
        comparisons.append({'task_index':task['index'],'verified_decisions':len(independent)})
    return {'schema':'collaboration-independent-verification-v1','verified_decisions':sum(x['verified_decisions'] for x in comparisons),
            'ledger_verification':chain,'ledger_sha256':_sha256_file(path),'results_sha256':_sha256_file(result_path),
            'verifier_sha256':_sha256_file(Path(__file__)),'new_paid_requests':0,
            'method':'Expand latent-fault masses directly from public scenarios; independently recurse over affordable continuation actions. Shares the public scenario compiler, not the posterior or action scorer.'}

if __name__=='__main__':
    result=verify()
    with within_root(PREFIX+'_VERIFICATION.json').open('x') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result))
