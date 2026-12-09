"""Offline reproduction of five maintenance candidates; does not repair code.

Uses disposable ledgers and fake provider responses. urllib networking is blocked.
The JSON records observed behavior, not a pass/fail repair acceptance suite.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from . import distributed_pilot_v1 as pilot
from .pilot_v16 import within_root, _sha256_file
from evolutionary_lab.evidence import EvidenceLedger, verify_ledger
from evolutionary_lab.outcomes import FrozenOutcome
from tests.test_distributed_pilot_v1 import FakeTransport

BASE_COMMIT = 'd812414a4fcc1a8b2db3e52b050ec92641f5610c'


class ResponseFault(FakeTransport):
    def __init__(self, fault):
        super().__init__()
        self.fault = fault

    def request(self, path, payload=None):
        body = super().request(path, payload)
        if path == 'chat/completions':
            if self.fault == 'duplicate_receipt':
                body['id'] = 'offline-repeated-receipt'
            elif self.fault == 'missing_receipt':
                body.pop('id')
            elif self.fault == 'missing_prompt_usage':
                body['usage'].pop('prompt_tokens')
        return body


def provider_probe(folder, fault):
    source = 'collective_lab/distributed_pilot_v1.py'
    plan = {**pilot.controls(), 'execution_authorized': True,
            'development_master_seed': 'maintenance-offline-fixture',
            'tasks': pilot.cases('maintenance-offline-fixture'),
            'source_sha256': {source: _sha256_file(within_root(source))},
            'ledger_path': str((folder/(fault+'.jsonl')).relative_to(within_root('.')))}
    transport = ResponseFault(fault)
    with contextlib.redirect_stdout(io.StringIO()):
        run = pilot.run(plan, transport_factory=lambda *_: transport)
    records = [json.loads(line)['payload'] for line in within_root(plan['ledger_path']).read_text().splitlines()]
    settled = [r for r in records if r['kind'] == 'request_settled']
    try:
        report = pilot.analyze(plan)
        analysis = {'returned': True, 'complete': report['complete'],
                    'unresolved_requests': report['unresolved_requests']}
    except Exception as exc:
        analysis = {'returned': False, 'exception': type(exc).__name__, 'message': str(exc)}
    return {'run': run, 'fake_paid_posts': len(transport.posts),
            'settled_receipts': len(settled),
            'unique_receipt_ids': len({r['request_id'] for r in settled}),
            'blank_receipt_ids': sum(not r['request_id'] for r in settled),
            'analysis': analysis, 'ledger_chain_valid': verify_ledger(within_root(plan['ledger_path']))['valid']}


def reproduce():
    with tempfile.TemporaryDirectory(dir=within_root('.'), prefix='.maintenance-audit-') as temp:
        folder = Path(temp)
        duplicate = provider_probe(folder, 'duplicate_receipt')
        missing_id = provider_probe(folder, 'missing_receipt')
        usage = provider_probe(folder, 'missing_prompt_usage')
        path = folder/'no-newline.jsonl'
        EvidenceLedger(path).append({'kind':'offline-fixture','value':1})
        path.write_bytes(path.read_bytes().rstrip(b'\n'))
        before = verify_ledger(path)
        EvidenceLedger(path).append({'kind':'offline-fixture','value':2})
        try:
            after = {'returned':True, 'verification':verify_ledger(path)}
        except Exception as exc:
            after = {'returned':False, 'exception':type(exc).__name__, 'message':str(exc)}
        missing_path = folder/'never-created.jsonl'
        missing_ledger = {'exists_before':missing_path.exists(), 'verification':verify_ledger(missing_path),
                          'exists_after':missing_path.exists()}
        frozen = FrozenOutcome(experiment_id='offline',phase='audit',candidate_id='fixture',
                               observation_cutoff_ms=1,observation_hash='fixture-hash',
                               metrics={'nested':{'score':1},'samples':[1,2]})
        identity_before = frozen.outcome_id()
        frozen.metrics['nested']['score'] = 99
        frozen.metrics['samples'].append(3)
        mutation = {'visible_nested_score':frozen.metrics['nested']['score'],
                    'visible_samples':list(frozen.metrics['samples']),
                    'payload_metrics':frozen.payload()['metrics'],
                    'outcome_id_unchanged':frozen.outcome_id()==identity_before}
    sources = ('collective_lab/pilot_v16.py','collective_lab/distributed_pilot_v1.py',
               'evolutionary_lab/evidence.py','evolutionary_lab/outcomes.py',
               'tests/test_distributed_pilot_v1.py')
    return {'schema':'maintenance-candidate-audit-v1','base_commit':BASE_COMMIT,
            'new_paid_requests':0,'production_code_modified':False,'evaluation_seeds':None,
            'source_sha256':{p:_sha256_file(within_root(p)) for p in sources},
            'audit_source_sha256':_sha256_file(Path(__file__)),
            'findings':{'M01_receipt_identity':{'duplicate':duplicate,'missing':missing_id},
                        'M02_interrupted_report':usage,
                        'M03_append_without_newline':{'before':before,'after':after},
                        'M04_missing_ledger':missing_ledger,
                        'M05_nested_frozen_metrics':mutation}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=within_root('collective_runs/MAINTENANCE_CANDIDATE_AUDIT_20261209.json'))
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    with patch('urllib.request.urlopen', side_effect=RuntimeError('OFFLINE_AUDIT_NETWORK_DISABLED')):
        result = reproduce()
    with args.output.open('x') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result['findings'],indent=2))


if __name__=='__main__':
    main()
