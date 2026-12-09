"""Behavioral acceptance checks imported only after selecting a candidate root."""
import contextlib
from collections.abc import Mapping
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from collective_lab import distributed_pilot_v1 as pilot
from collective_lab.pilot_v16 import DurableLedger, Wallet, PilotStop, within_root, _sha256_file
from evolutionary_lab.evidence import EvidenceLedger, verify_ledger
from evolutionary_lab.outcomes import FrozenOutcome
from fake_transport import FakeTransport


class FaultTransport(FakeTransport):
    def __init__(self, fault=None, identifier=None):
        super().__init__(); self.fault=fault; self.identifier=identifier
    def request(self,path,payload=None):
        body=super().request(path,payload)
        if path!='chat/completions': return body
        if self.fault=='duplicate': body['id']='repeat-id'
        elif self.fault=='id': body['id']=self.identifier
        elif self.fault=='missing_id': body.pop('id')
        elif self.fault in ('prompt_tokens','completion_tokens','total_tokens'): body['usage'].pop(self.fault)
        elif self.fault=='string_usage': body['usage']['prompt_tokens']='100'
        elif self.fault=='negative_usage': body['usage']['completion_tokens']=-1
        elif self.fault=='choices': body['choices']=[]
        elif self.fault=='unknown_cost': body['usage'].pop('cost')
        return body


class CampaignCase(unittest.TestCase):
    def campaign(self, fault=None, identifier=None):
        folder=Path(tempfile.mkdtemp(dir=within_root('.'),prefix='.acceptance-'))
        self.addCleanup(__import__('shutil').rmtree,folder)
        source='collective_lab/distributed_pilot_v1.py'
        plan={**pilot.controls(),'execution_authorized':True,
              'development_master_seed':'acceptance-fixture-only',
              'tasks':pilot.cases('acceptance-fixture-only'),
              'source_sha256':{source:_sha256_file(within_root(source))},
              'ledger_path':str((folder/'ledger.jsonl').relative_to(within_root('.')))}
        transport=FaultTransport(fault,identifier)
        with contextlib.redirect_stdout(io.StringIO()):
            result=pilot.run(plan,transport_factory=lambda *_:transport)
        path=within_root(plan['ledger_path'])
        rows=[json.loads(s)['payload'] for s in path.read_text().splitlines()]
        return plan,transport,result,path,rows

    def assert_normal(self):
        plan,transport,result,path,rows=self.campaign()
        self.assertTrue(result['complete'])
        before=path.read_bytes(); report=pilot.analyze(plan)
        self.assertEqual(Decimal(report['cost_usd']),Decimal('.063'))
        self.assertEqual(report['settled_requests'],63)
        self.assertEqual(report['unresolved_requests'],0)
        self.assertTrue(report['complete'])
        for case in report['cases']:
            for stage in ('S1','S32','D3'): self.assertEqual(case['stages'][stage]['loss'],0)
        self.assertEqual(before,path.read_bytes())
        self.assertEqual(report,pilot.analyze(plan))
        self.assertEqual(len(transport.posts),63)


class M01(CampaignCase):
    def test_valid_campaign_and_replay(self): self.assert_normal()

    def test_duplicate_stops_before_third_request_and_retains_evidence(self):
        plan,t,result,path,rows=self.campaign('duplicate')
        self.assertFalse(result['complete'])
        self.assertEqual(len(t.posts),2)
        self.assertEqual(sum(r['kind']=='request_settled' for r in rows),1)
        raw=[r['body'] for r in rows if r['kind']=='wire_response']
        self.assertEqual([r['id'] for r in raw],['repeat-id','repeat-id'])
        self.assertEqual(Decimal(raw[1]['usage']['cost']),Decimal('.001'))
        self.assertTrue(verify_ledger(path)['valid'])
        with self.assertRaises((PilotStop,ValueError)):
            pilot.run(plan,transport_factory=lambda *_:t)
        self.assertEqual(len(t.posts),2)

    def test_invalid_id_types_are_not_settled_or_coerced(self):
        for fault,identifier in [('missing_id',None),('id',''),('id','  \t'),('id',7),('id',False),('id',{'x':1})]:
            with self.subTest(fault=fault,identifier=identifier):
                plan,t,result,path,rows=self.campaign(fault,identifier)
                self.assertFalse(result['complete'])
                self.assertEqual(len(t.posts),1)
                self.assertEqual(sum(r['kind']=='request_reserved' for r in rows),1)
                self.assertEqual(sum(r['kind']=='request_settled' for r in rows),0)
                self.assertEqual(sum(r['kind']=='wire_response' for r in rows),1)
                with self.assertRaises((PilotStop,ValueError)):
                    pilot.run(plan,transport_factory=lambda *_:t)
                self.assertEqual(len(t.posts),1)

    def test_invalid_persisted_receipts_rejected(self):
        for ids in (['same','same'],[''],['  '],[37],[False]):
            with self.subTest(ids=ids),tempfile.TemporaryDirectory() as d:
                path=Path(d)/'history.jsonl'
                with DurableLedger(path) as ledger:
                    spent=Decimal(0)
                    for i,identity in enumerate(ids,1):
                        ledger.append({'kind':'request_reserved','request_number':i,'reserved_usd':'.02','confirmed_spent_usd':str(spent)})
                        ledger.append({'kind':'request_settled','request_number':i,'cost_usd':'.01','request_id':identity})
                        spent+=Decimal('.01')
                    with self.assertRaises((PilotStop,ValueError)):
                        Wallet(ledger,ceiling_usd='5',max_requests=63)

    def test_wallet_ceiling_and_unknown_charge_remain_blocked(self):
        with tempfile.TemporaryDirectory() as d,DurableLedger(Path(d)/'ledger.jsonl') as ledger:
            wallet=Wallet(ledger,ceiling_usd='5',max_requests=63)
            number=wallet.reserve(Decimal('4.99'));wallet.settle(number,'4.99','unique')
            with self.assertRaises(PilotStop): wallet.reserve(Decimal('.02'))
        plan,t,result,path,rows=self.campaign('unknown_cost')
        self.assertFalse(result['complete']);self.assertEqual(len(t.posts),1)
        self.assertFalse(any(r['kind']=='request_settled' for r in rows))


class M02(CampaignCase):
    def test_valid_campaign_unchanged(self): self.assert_normal()

    def test_malformed_settled_responses_return_inspectable_report(self):
        for fault in ('prompt_tokens','completion_tokens','total_tokens','string_usage','negative_usage','choices'):
            with self.subTest(fault=fault):
                plan,t,result,path,rows=self.campaign(fault)
                self.assertFalse(result['complete']);self.assertEqual(len(t.posts),1)
                before=path.read_bytes();report=pilot.analyze(plan)
                self.assertFalse(report['complete'])
                self.assertEqual(Decimal(report['cost_usd']),Decimal('.001'))
                self.assertEqual(report['settled_requests'],1)
                self.assertEqual(report['unresolved_requests'],0)
                self.assertTrue(report.get('response_validation_errors'))
                field={'string_usage':'prompt_tokens','negative_usage':'completion_tokens'}.get(fault,fault)
                self.assertTrue(any(e.get('request_number')==1 and field in e.get('invalid_fields',[]) for e in report['response_validation_errors']))
                for case in report['cases']:
                    for stage in ('S1','S32','D3'):
                        self.assertFalse(case['stages'][stage]['valid'])
                        self.assertEqual(case['stages'][stage]['loss'],2)
                        self.assertEqual(case['stages'][stage]['error'],'uncompleted')
                self.assertEqual(before,path.read_bytes())
                self.assertEqual(report,pilot.analyze(plan))
                self.assertEqual(len(t.posts),1)

    def test_unknown_cost_is_not_made_free(self):
        plan,t,result,path,rows=self.campaign('unknown_cost')
        report=pilot.analyze(plan)
        self.assertFalse(report['complete'])
        self.assertEqual(report['settled_requests'],0)
        self.assertEqual(report['unresolved_requests'],1)
        self.assertEqual(len(t.posts),1)

    def test_chain_corruption_still_rejected(self):
        plan,t,result,path,rows=self.campaign('prompt_tokens')
        text=path.read_text().replace('"cost_usd":"0.001"','"cost_usd":"0.002"',1)
        self.assertNotEqual(text,path.read_text());path.write_text(text)
        with self.assertRaises((ValueError,PilotStop)): pilot.analyze(plan)

    def test_receipt_mismatch_with_valid_hash_chain_rejected(self):
        plan,t,result,path,rows=self.campaign('prompt_tokens')
        for row in rows:
            if row['kind']=='request_settled': row['request_id']='different-receipt'
        path.unlink();writer=EvidenceLedger(path)
        for row in rows: writer.append(row)
        self.assertTrue(verify_ledger(path)['valid'])
        with self.assertRaises((ValueError,PilotStop)): pilot.analyze(plan)


class M03(unittest.TestCase):
    def test_complete_record_without_newline_accepts_append(self):
        for durable in (False,True):
            with self.subTest(durable=durable),tempfile.TemporaryDirectory() as d:
                path=Path(d)/'evidence.jsonl'
                record=EvidenceLedger(path).append({'nested':{'message':'a\nb'},'value':1})
                path.write_bytes(path.read_bytes().rstrip(b'\n'));prefix=path.read_bytes()
                self.assertTrue(verify_ledger(path)['valid'])
                if durable:
                    with DurableLedger(path) as writer: writer.append({'value':2})
                else: EvidenceLedger(path).append({'value':2})
                self.assertTrue(path.read_bytes().startswith(prefix))
                self.assertEqual(verify_ledger(path)['records'],2)
                first=json.loads(path.read_text().splitlines()[0])
                self.assertEqual(first,record)

    def test_empty_normal_and_repeated_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'evidence.jsonl';path.touch()
            for i in range(5):
                EvidenceLedger(path).append({'value':i})
                self.assertEqual(verify_ledger(path)['records'],i+1)
            self.assertEqual([json.loads(s)['sequence'] for s in path.read_text().splitlines() if s.strip()],list(range(5)))

    def test_corrupt_or_truncated_tail_is_not_repaired(self):
        for suffix in (b'{"sequence":',b'corruption'):
            with self.subTest(suffix=suffix),tempfile.TemporaryDirectory() as d:
                path=Path(d)/'evidence.jsonl';EvidenceLedger(path).append({'value':1})
                with path.open('ab') as stream:stream.write(suffix)
                before=path.read_bytes()
                with self.assertRaises(ValueError): EvidenceLedger(path).append({'value':2})
                self.assertEqual(before,path.read_bytes())


class M04(unittest.TestCase):
    def test_missing_is_distinct_from_existing_empty(self):
        with tempfile.TemporaryDirectory() as d:
            missing=Path(d)/'missing.jsonl';empty=Path(d)/'empty.jsonl';empty.touch()
            try:
                result=verify_ledger(missing)
            except (FileNotFoundError,ValueError):
                result=None
            if result is not None: self.assertIs(result.get('valid'),False)
            self.assertFalse(missing.exists())
            self.assertEqual(verify_ledger(empty)['records'],0)
            self.assertTrue(verify_ledger(empty)['valid'])

    def test_existing_valid_and_corrupt_paths(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'evidence.jsonl';record=EvidenceLedger(path).append({'kind':'fixture'})
            verified=verify_ledger(path)
            self.assertEqual(verified['records'],1);self.assertEqual(verified['head'],record['record_hash']);self.assertIs(verified['valid'],True)
            path.write_text(path.read_text().replace('fixture','changed'))
            with self.assertRaises(ValueError):verify_ledger(path)

    def test_completed_run_caller_preserves_explicit_creation(self):
        from collective_lab.analyze import load_completed_run
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'run.jsonl'
            with self.assertRaises((FileNotFoundError,ValueError)): load_completed_run(path)
            self.assertFalse(path.exists())
            EvidenceLedger(path).append({'kind':'run_complete','results':[]})
            loaded=load_completed_run(path)
            self.assertTrue(loaded['verification']['valid']);self.assertEqual(loaded['run']['results'],[])


def plain(value):
    if isinstance(value,Mapping):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    return value


class M05(unittest.TestCase):
    def make(self,metrics):
        return FrozenOutcome(experiment_id='acceptance',phase='test',candidate_id='candidate',
                             observation_cutoff_ms=1,observation_hash='hash',metrics=metrics)

    def test_deep_public_mutation_cannot_persist(self):
        original={'nested':{'score':1},'rows':[{'values':[2,3]}]}
        outcome=self.make(original);identity=outcome.outcome_id()
        attempts=(lambda:outcome.metrics['nested'].__setitem__('score',99),
                  lambda:outcome.metrics['rows'][0]['values'].append(4),
                  lambda:outcome.metrics['rows'][0].__setitem__('extra',True))
        for attempt in attempts:
            try:attempt()
            except (TypeError,AttributeError):pass
            self.assertEqual(plain(outcome.metrics),original)
            self.assertEqual(outcome.payload()['metrics'],original)
            self.assertEqual(outcome.outcome_id(),identity)

    def test_input_and_payload_are_detached(self):
        original={'a':[{'b':1}]};outcome=self.make(original)
        original['a'][0]['b']=2
        self.assertEqual(plain(outcome.metrics),{'a':[{'b':1}]})
        payload=outcome.payload();payload['metrics']['a'][0]['b']=3
        self.assertEqual(outcome.payload()['metrics'],{'a':[{'b':1}]})
        self.assertEqual(plain(outcome.metrics),{'a':[{'b':1}]})

    def test_existing_json_payload_and_id_are_stable(self):
        for metrics in ({'score':.125,'flag':False},{'n':None,'items':[1,{'x':'a'}]}):
            with self.subTest(metrics=metrics):
                outcome=self.make(metrics)
                body={'experiment_id':'acceptance','phase':'test','candidate_id':'candidate',
                      'observation_cutoff_ms':1,'observation_hash':'hash','metrics':metrics,'status':'complete'}
                identity=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()[:16]
                self.assertEqual(outcome.outcome_id(),identity)
                self.assertEqual(json.loads(json.dumps(outcome.payload()))['metrics'],metrics)
