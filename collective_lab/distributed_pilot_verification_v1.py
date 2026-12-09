"""Read-only independent public-target and Brier checks for saved pilot results."""
from collections import Counter
from decimal import Decimal
import json
import math
from pathlib import Path

from evolutionary_lab.evidence import verify_ledger
from .distributed_pilot_v1 import PREFIX, PUBLIC_KEY, load_release
from .pilot_v16 import within_root, _sha256_file


def public_target(task):
    """Recover target by satisfying the disclosed relations, without solve()."""
    left,right,n=task['left'],task['right'],task['size']
    if task['family']=='calibration':
        compatible=[y for y in range(n) if (y+left['offset']) % n==right['raw_reading']]
    elif task['family']=='provenance':
        compatible=[value for source,value in enumerate(right['source_records']) if source==left['active_source']]
    elif task['family']=='routing':
        compatible=[out for middle,out in enumerate(right['second_stage_map']) if middle==left['first_stage_map'][right['trigger']]]
    else:
        raise ValueError('UNKNOWN_FAMILY')
    assert len(compatible)==1
    return compatible[0]


def verify():
    plan=load_release(within_root(PREFIX+'_RELEASE.json'))
    result_path=within_root(PREFIX+'_RESULTS.json')
    results=json.loads(result_path.read_text())
    assert results['complete'] and results['unresolved_requests']==0
    ledger_path=within_root(plan['ledger_path'])
    chain=verify_ledger(ledger_path)
    assert results['ledger_sha256']==_sha256_file(ledger_path)
    rows=[json.loads(x)['payload'] for x in ledger_path.read_text().splitlines()]
    starts=[r for r in rows if r['kind']=='distributed_call_started']
    completed=[r for r in rows if r['kind']=='distributed_completion']
    outputs=[r for r in rows if r['kind']=='distributed_output']
    receipts=[r for r in rows if r['kind']=='request_settled']
    assert len(starts)==len(completed)==len(outputs)==len(receipts)==63
    assert sum((Decimal(r['cost_usd']) for r in receipts),Decimal(0))==Decimal(results['cost_usd'])
    assert len(set(r['request_id'] for r in receipts))==63
    inspected=0;predictions=0;specialists=0
    for task,case in zip(plan['tasks'],results['cases']):
        assert task['index']==case['task_index']
        target=public_target(task)
        assert target==task['target']
        actual={}
        for start,completion,out in zip(starts,completed,outputs):
            if start['task_index']!=task['index']: continue
            stage=start['stage'];saved=case['stages'][stage]
            public=json.loads(start['request']['messages'][1]['content'])
            common={'n','candidates','rules'}
            assert public['n']==task['size'] and public['candidates']==list(range(task['size']))
            assert plan['development_master_seed'] not in '\n'.join(m['content'] for m in start['request']['messages'])
            if stage in ('left','right'):
                assert set(public)==common|{'record'} and public['record']==task[stage]
                specialists+=1
            elif stage=='D3':
                assert set(public)==common|{'transmitted_records'}
                assert public['transmitted_records']=={s:actual[s] for s in ('left','right')}
            else:
                assert set(public)==common|{'raw_packets'}
                assert public['raw_packets']=={s:task[s] for s in ('left','right')}
            if saved['valid']:
                raw=json.loads(completion['completion']['message']['content'])
                if stage in ('left','right'):
                    assert raw==out['value']
                    assert saved['faithful']==(raw['record']==task[stage])
                    assert saved['loss'] is None
                else:
                    values=raw['probabilities'];total=sum(values)
                    assert len(values)==task['size'] and abs(total-1)<=1e-6
                    assert all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in values)
                    normalized=[v/total for v in values]
                    independent=sum(v*v for v in normalized)+1-2*normalized[target]
                    assert abs(independent-saved['loss'])<1e-12
                    assert normalized==out['value']['probabilities']
                    predictions+=1
            else:
                marker={'record_unavailable':True} if stage in ('left','right') else {'answer_unavailable':True}
                assert out['value']==marker
                assert saved['loss']==(None if stage in ('left','right') else 2.0)
            actual[stage]=out['value'];inspected+=1
    assert inspected==63 and specialists==18
    summary={}
    arm_stages={'S1':('S1',),'S3':('S30','S31','S32'),'D3':('left','right','D3')}
    finals={'S1':'S1','S3':'S32','D3':'D3'}
    for arm,stages in arm_stages.items():
        values=[case['stages'][stage] for case in results['cases'] for stage in stages]
        final=[case['stages'][finals[arm]] for case in results['cases']]
        summary[arm]={'calls':len(values),'cost_usd':str(sum((Decimal(v['cost_usd']) for v in values),Decimal(0))),
                      'tokens':sum(v['tokens'] for v in values),'serial_request_elapsed_seconds':sum(v['elapsed_seconds'] for v in values),
                      'valid_finals':sum(v['valid'] for v in final),'zero_loss_finals':sum(v['valid'] and v['loss']<1e-12 for v in final),
                      'mean_final_loss':sum(v['loss'] for v in final)/9}
    assert sum((Decimal(v['cost_usd']) for v in summary.values()),Decimal(0))==Decimal(results['cost_usd'])
    specialist_results=[case['stages'][stage] for case in results['cases'] for stage in ('left','right')]
    return {'schema':'distributed-independent-verification-v1','verified_request_positions':inspected,
            'verified_valid_probability_vectors':predictions,'verified_specialist_outputs':specialists,
            'faithful_specialist_outputs':sum(v['faithful'] for v in specialist_results),
            'invalid_specialist_outputs':sum(not v['valid'] for v in specialist_results),
            'arm_summary':summary,'invalid_reasons':dict(Counter(o['error'] for o in outputs if o['error'])),
            'mean_S3_minus_D3':results['mean_S3_minus_D3'],'mean_S1_minus_D3':results['mean_S1_minus_D3'],
            'ledger_verification':chain,'ledger_sha256':_sha256_file(ledger_path),
            'results_sha256':_sha256_file(result_path),'release_sha256':_sha256_file(within_root(PREFIX+'_RELEASE.json')),
            'verifier_sha256':_sha256_file(Path(__file__)),'new_paid_requests':0,
            'method':'Derive each target from public packet relations without the generator solver; independently calculate squared probability loss from raw response vectors and check visibility/fidelity. Shares signed task data and ledger format.'}


if __name__=='__main__':
    result=verify()
    with within_root(PREFIX+'_VERIFICATION.json').open('x') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result))
