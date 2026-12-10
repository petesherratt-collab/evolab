import copy
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from context import Context,encoded_size,MAX_REQUEST_BYTES
from common import canonical,legacy
import evidence
import engine
import provider
from accounting import Wallet


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.work=self.root/'work';self.work.mkdir()
        for folder in ('collective_lab','evolutionary_lab','tests'):(self.work/folder).mkdir()
        (self.work/'TASK.md').write_text('task');(self.work/'ACCEPTANCE_CONTRACT.md').write_text('contract')
        (self.work/'pyproject.toml').write_text('project')
        (self.work/'collective_lab/a.py').write_text('unique needle\n'+'x=1\n'*1000)
        self.j=legacy.Journal(self.root/'journal');self.wallet=Wallet(self.j)
    def tearDown(self):self.j.close();self.temp.cleanup()

    def context(self):return Context([{'role':'system','content':'Instructions'},{'role':'user','content':'Task contract'}])
    def billing(self):return {'tokens':0,'spent':Decimal(0)}

    def test_discovery_and_exact_search_offsets(self):
        listing=evidence.listing(self.work,{'prefix':'collective_lab/'})
        self.assertEqual(listing['paths'],['collective_lab/a.py'])
        match=evidence.search(self.work,{'text':'unique needle'})['matches'][0]
        data=evidence.read(self.work,{'path':match['path'],'offset':match['byte_offset'],'length':100})
        self.assertTrue(data['text'].startswith('unique needle'))
        self.assertLessEqual(encoded_size(data),evidence.MAX_RESULT_BYTES)

    def test_pagination_no_missing_or_duplicated_hits(self):
        seen=[];offset=0
        while offset is not None:
            page=evidence.search(self.work,{'text':'x=1','offset':offset})
            self.assertLessEqual(encoded_size(page),evidence.MAX_RESULT_BYTES)
            seen.extend(m['line'] for m in page['matches']);offset=page['next_offset']
        self.assertEqual(seen,list(range(2,1002)))

    def test_utf8_read_continuation_and_invalid_boundary(self):
        p=self.work/'collective_lab/u.py';p.write_text('é🙂'*1000)
        data=p.read_bytes();offset=0;parts=[]
        while offset is not None:
            page=evidence.read(self.work,{'path':'collective_lab/u.py','offset':offset,'length':99})
            parts.append(page['text']);offset=page['next_offset']
        self.assertEqual(''.join(parts).encode(),data)
        with self.assertRaisesRegex(ValueError,'UTF8_BOUNDARY'):
            evidence.read(self.work,{'path':'collective_lab/u.py','offset':1})

    def test_path_symlink_and_read_limits(self):
        for name in ('../secret','/etc/passwd','.env'):
            with self.assertRaises(ValueError):evidence.read(self.work,{'path':name})
        with self.assertRaisesRegex(ValueError,'READ_LENGTH'):
            evidence.read(self.work,{'path':'collective_lab/a.py','length':16000})
        (self.work/'collective_lab/link.py').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):evidence.listing(self.work,{})

    def test_context_preserves_latest_note_contract_and_reports_eviction(self):
        c=self.context();c.remember('important private finding')
        for i in range(30):c.append('{"kind":"read"}',{'text':str(i)+'x'*1800})
        request,q,selection=c.select([],self.billing())
        text=canonical(request)
        self.assertIn('important private finding',text);self.assertIn('Task contract',text)
        self.assertIn('29'+('x'*100),text);self.assertGreaterEqual(selection['omitted_turns'],28)
        self.assertLessEqual(selection['request_bytes'],MAX_REQUEST_BYTES)
        self.assertEqual(q,provider.quote(request))
        self.assertLessEqual(len(c.turns),2)

    def test_budget_pressure_discards_only_older_complete_turn(self):
        c=self.context();c.append('old',{'text':'x'*3000});c.append('latest',{'text':'y'*1000})
        two=c.select([],self.billing())[1]['tokens']
        billing={'tokens':60000-two+100,'spent':Decimal(0)}
        request,q,selection=c.select([],billing)
        self.assertEqual(selection['retained_turns'],1);self.assertNotIn('xxx',canonical(request))
        self.assertIn('latest',canonical(request));self.assertLessEqual(billing['tokens']+q['tokens'],60000)
        with self.assertRaisesRegex(ValueError,'REQUIRED_EVIDENCE'):
            c.select([],{'tokens':59000,'spent':Decimal(0)})

    def test_private_notes_messages_and_inbox_bounds(self):
        a=self.context();b=self.context();a.remember('secret-to-a')
        boxes={'implementer':[],'reviewer':[],'integrator':[]}
        engine.execute(self.work,'implementer','team',{'kind':'message','to':'reviewer','text':'shared'},boxes,60,a)
        request,_,_=b.select(boxes['reviewer'],self.billing())
        self.assertIn('shared',canonical(request));self.assertNotIn('secret-to-a',canonical(request))
        with self.assertRaisesRegex(ValueError,'NOTE_TOO_LARGE'):a.remember('a'*1201)
        for _ in range(2):
            engine.execute(self.work,'implementer','team',{'kind':'message','to':'reviewer','text':'b'*790},boxes,60,a)
        with self.assertRaisesRegex(ValueError,'INBOX_FULL'):
            engine.execute(self.work,'implementer','team',{'kind':'message','to':'reviewer','text':'b'*790},boxes,60,a)

    def test_large_action_is_auditable_by_digest_not_repeated_full_source(self):
        c=self.context();raw='new-source'*1000;c.append(raw,{'written_bytes':len(raw)})
        request,_,_=c.select([],self.billing())
        self.assertIn('full_action_sha256',canonical(request));self.assertNotIn(raw,canonical(request))

    def test_reviewer_cannot_edit_or_finish(self):
        for action in ({'kind':'write','path':'collective_lab/a.py','content':'bad'},{'kind':'finish'}):
            with self.assertRaises(ValueError):engine.execute(self.work,'reviewer','team',action,{},60,self.context())

    def test_receipts_caps_and_unknown_charges_still_fail_closed(self):
        self.wallet.begin('a');q={'prompt':100,'output':100,'tokens':200,'dollars':'.01'}
        self.wallet.reserve('a',q)
        with self.assertRaisesRegex(ValueError,'CAMPAIGN_UNRESOLVED'):self.wallet.begin('b')
        r={'id':'one','prompt':10,'output':10,'tokens':20,'cost':'.001'}
        self.wallet.settle('a',r);self.wallet.begin('b');self.wallet.reserve('b',q)
        with self.assertRaisesRegex(ValueError,'RECEIPT_IDENTITY'):self.wallet.settle('b',r)
        self.assertIsNotNone(self.wallet.pending)

    def test_source_and_submission_interfaces_unchanged(self):
        self.assertEqual(legacy.LIMITS['dollars'],'0.30');self.assertEqual(legacy.LIMITS['tokens'],60000)
        self.assertEqual(provider.MAX_OUTPUT,4096)
        with self.assertRaises(ValueError):provider.action({'choices':[{'finish_reason':'length'}]})
        request=provider.payload([{'role':'user','content':'sample'}])
        self.assertFalse(request['provider']['allow_fallbacks'])

if __name__=='__main__':unittest.main(verbosity=2)
