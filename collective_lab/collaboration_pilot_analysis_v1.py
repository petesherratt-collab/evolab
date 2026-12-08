"""Offline descriptive summaries for the completed proposal-review pilot."""
import json
from decimal import Decimal
from collections import Counter
from collective_lab import collaboration_pilot_v1 as p
from collective_lab.pilot_v16 import within_root,_sha256_file

def main():
    plan=p.load_release(within_root(p.PREFIX+'_RELEASE.json'))
    result=p.analyze(plan)
    rows=[json.loads(x)['payload'] for x in within_root(plan['ledger_path']).read_text().splitlines()]
    starts=[r for r in rows if r['kind']=='review_call_started']
    completions=[r['completion'] for r in rows if r['kind']=='review_completion']
    outputs=[r for r in rows if r['kind']=='review_output']
    stage_totals={}
    for stage in ('A','B','N','C','S0','S1','S2'):
     cs=[c for s,c in zip(starts,completions) if s['stage']==stage]
     scores=[pair['scores'][stage] for pair in result['pairs']]
     stage_totals[stage]=dict(calls=len(cs),cost_usd=str(sum((Decimal(str(c['usage']['cost'])) for c in cs),Decimal(0))),tokens=sum(c['usage']['total_tokens'] for c in cs),valid=sum(s['valid'] for s in scores),quality_suboptimal=sum(s['decision_regret']>1e-10 for s in scores),mean_loss=sum(s['decision_regret'] for s in scores)/12,quality_tied_excess_spend=sum((s.get('excess_spend_at_equal_quality') or 0) for s in scores))
    result['stage_totals']=stage_totals
    result['mean_N_minus_C']=sum(x['N_minus_C'] for x in result['pairs'])/12
    result['mean_S_minus_C']=sum(x['S_minus_C'] for x in result['pairs'])/12
    by={(x['task_index'],x['stage']):x for x in outputs}
    comparisons=[]
    for pair in result['pairs']:
     i=pair['task_index'];scores=pair['scores']; selected=('A','B')[i%2]
     def key(stage):
      v=by[i,stage]['value'];return (v.get('action'),tuple(sorted(v.get('items',[]))))
     comparisons.append(dict(task_index=i,draft_actions_agree=key('A')==key('B'),N_changed_visible=key('N')!=key(selected),C_matches_A=key('C')==key('A'),C_matches_B=key('C')==key('B'),N_corrects_visible=scores[selected]['decision_regret']>1e-10 and scores['N']['decision_regret']<=1e-10,C_corrects_visible=scores[selected]['decision_regret']>1e-10 and scores['C']['decision_regret']<=1e-10,N_harms_visible=scores[selected]['decision_regret']<=1e-10 and scores['N']['decision_regret']>1e-10,C_harms_visible=scores[selected]['decision_regret']<=1e-10 and scores['C']['decision_regret']>1e-10))
    result['proposal_comparisons']=comparisons
    result['release_sha256']=_sha256_file(within_root(p.PREFIX+'_RELEASE.json'))
    result['ledger_sha256']=_sha256_file(within_root(plan['ledger_path']))
    result['invalid_reasons']=dict(Counter(o['error'] for o in outputs if o['error']))
    result['logical_arm_costs_usd']={arm:str(sum(Decimal(stage_totals[s]['cost_usd']) for s in stages)) for arm,stages in {'N':('A','B','N'),'C':('A','B','C'),'S':('S0','S1','S2')}.items()}
    result['logical_cost_note']='N and C share A/B costs; do not sum logical arm costs as campaign spend.'
    with within_root(p.PREFIX+'_RESULTS.json').open('x') as f: json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('pairs','proposal_comparisons','ledger_verification')}))

if __name__=='__main__':
    main()
