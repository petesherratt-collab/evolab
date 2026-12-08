"""Exact offline information census for three distributed-evidence mechanisms.

No model calls, sampled evaluation seeds, task filtering or execution permission.
"""
from collections import Counter, defaultdict
from itertools import permutations, product
import json
from pathlib import Path

FAMILIES = ('calibration', 'provenance', 'routing')


def worlds(family, size):
    """Return equiprobable (target, left packet, right packet) worlds.

    Calibration: target -> raw <- offset, with offset observed on the left.
    Provenance: active source selects the target-bearing record.
    Routing: a trigger passes through two independently chosen bijections.
    All packets are immutable tuples; no selected target is included as a label.
    """
    if type(size) is not int or not 3 <= size <= 5:
        raise ValueError('SIZE_MUST_BE_3_TO_5')
    if family == 'calibration':
        return tuple((target, (offset,), ((target+offset) % size,))
                     for target, offset in product(range(size), repeat=2))
    if family == 'provenance':
        return tuple((target, (active,), (target, distractor) if active == 0 else (distractor, target))
                     for active, target, distractor in product(range(2), range(size), range(size)))
    if family == 'routing':
        maps = tuple(permutations(range(size)))
        return tuple((second[first[trigger]], first, (trigger, *second))
                     for first, second, trigger in product(maps, maps, range(size)))
    raise ValueError('UNKNOWN_FAMILY')


def solve(family, size, left, right):
    """Public deterministic integration reference, never a model input."""
    if family == 'calibration':
        return (right[0]-left[0]) % size
    if family == 'provenance':
        return right[left[0]]
    if family == 'routing':
        return right[1+left[right[0]]]
    raise ValueError('UNKNOWN_FAMILY')


def packet(family, size, side, values):
    """Public human-readable evidence, with no target/answer field."""
    if side not in ('left', 'right'):
        raise ValueError('UNKNOWN_SIDE')
    if family == 'calibration':
        return {'offset': values[0]} if side == 'left' else {'raw_reading': values[0]}
    if family == 'provenance':
        return {'active_source': values[0]} if side == 'left' else {'source_records': list(values)}
    if family == 'routing':
        return {'first_stage_map': list(values)} if side == 'left' else {'trigger': values[0], 'second_stage_map': list(values[1:])}
    raise ValueError('UNKNOWN_FAMILY')


def census(family, size):
    rows = worlds(family, size)
    groups = {side: defaultdict(Counter) for side in ('left', 'right', 'pooled')}
    assert all(solve(family, size, left, right) == target for target, left, right in rows)
    for target, left, right in rows:
        for side, key in (('left', left), ('right', right), ('pooled', (left, right))):
            groups[side][key][target] += 1
    results = {}
    for side, partitions in groups.items():
        uncertainty = error = ambiguous = 0.0
        for counts in partitions.values():
            mass = sum(counts.values())
            uncertainty += mass*(1-sum((count/mass)**2 for count in counts.values()))
            error += mass-max(counts.values())
            ambiguous += mass*(len(counts)>1)
        results[side] = {'distinct_packets': len(partitions),
                         'expected_brier_loss': uncertainty/len(rows),
                         'minimum_classification_error': error/len(rows),
                         'ambiguous_probability': ambiguous/len(rows)}
    # Exact information sufficiency is a grouping property, not a numerical threshold.
    assert all(len(counts)==1 for counts in groups['pooled'].values())
    return {'family': family, 'candidate_count': size, 'worlds': len(rows),
            'information': results,
            'gain_over_better_single_packet': min(results[s]['expected_brier_loss'] for s in ('left', 'right'))-results['pooled']['expected_brier_loss'],
            'all_deterministic_integrations_correct': True}


def audit():
    return {'schema': 'distributed-information-mechanics-v1',
            'cells': [census(family, size) for family in FAMILIES for size in (3,4,5)],
            'new_paid_requests': 0, 'execution_authorized': False,
            'evaluation_seeds': None, 'automatic_promotion': False,
            'limitations': ['Exact information complementarity is not measured LLM difficulty.',
                           'Candidate count scales state space; these are not validated easy/medium/hard bands.',
                           'A pooled solver has all the same information and also solves every world.',
                           'No collaboration advantage or model error has been observed in this new design.']}


if __name__ == '__main__':
    result = audit()
    path = Path('collective_runs/DISTRIBUTED_INFORMATION_AUDIT_20261208.json')
    with path.open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')
    print(json.dumps({'cells': len(result['cells']), 'worlds': sum(c['worlds'] for c in result['cells']),
                      'all_pooled_losses_zero': all(c['information']['pooled']['expected_brier_loss']==0 for c in result['cells']),
                      'every_cell_has_information_gain': all(c['gain_over_better_single_packet']>0 for c in result['cells']),
                      'paid_requests':0}))
