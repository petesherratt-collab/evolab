"""Offline census of fixed public decision states; no model calls or seeds."""
import json
from itertools import combinations
from pathlib import Path
from .acquisition_revision_v2 import specification
from .collaboration_decision_audit_v1 import ActionValue


def screen():
    rows = []
    for family in ('direct', 'complementary', 'source_check'):
        for profile in range(4):
            for wallet in (3, 4, 6):
                scorer = ActionValue(specification(family, profile), wallet)
                p = scorer.planner
                initial = [((), 1.0, 'initial')]
                affordable = [i for i,c in enumerate(p.costs) if c <= wallet]
                conditioned = [(state, probability/len(affordable), 'after_one_observation')
                               for i in affordable for state, probability in p.transitions((), (i,))]
                for state, weight, stratum in initial + conditioned:
                    remaining = wallet-sum(p.costs[i] for i,_ in state)
                    available = [i for i in range(len(p.costs)) if i not in dict(state)]
                    bundles = [b for n in range(1,len(available)+1) for b in combinations(available,n)
                               if sum(p.costs[i] for i in b) <= remaining]
                    proposals = [{'action':'finish','items':[],'reason':''}] + [
                        {'action':'buy','items':[p.spec['items'][i]['id'] for i in b],'reason':''} for b in bundles]
                    scores = [scorer.score(a,state) for a in proposals]
                    regrets = [s['decision_regret'] for s in scores]
                    rows.append(dict(family=family, profile=profile, wallet=wallet, stratum=stratum,
                        state=state, conditional_weight=weight, remaining=remaining,
                        legal_actions=len(scores), optimal_actions=sum(r<=1e-10 for r in regrets),
                        worst_regret=max(regrets), finish_regret=regrets[0],
                        cost_inefficient_quality_ties=sum((s['excess_spend_at_equal_quality'] or 0)>1e-10 for s in scores)))
    summary = {}
    for stratum in ('initial','after_one_observation'):
        rs = [r for r in rows if r['stratum']==stratum]
        summary[stratum] = dict(states=len(rs),
            weighted_quality_consequential_fraction=sum(r['conditional_weight']*(r['worst_regret']>1e-10) for r in rs)/36,
            weighted_finish_optimal_fraction=sum(r['conditional_weight']*(r['finish_regret']<=1e-10) for r in rs)/36)
    return dict(schema='collaboration-state-screen-v1', new_paid_requests=0, evaluation_seeds=None,
                summary=summary, states=rows)

if __name__ == '__main__':
    result = screen()
    path = Path('collective_runs/COLLABORATION_STATE_SCREEN_20261208.json')
    with path.open('x') as stream:
        json.dump(result,stream,indent=2)
        stream.write('\n')
    print(json.dumps(result['summary']))
