import json
import unittest
from collections import Counter
from collective_lab import distributed_pilot_contract_v1 as c
from collective_lab.distributed_information_v1 import packet, worlds

class DistributedContractTests(unittest.TestCase):
    def test_allocation_balances_cell_and_arm_position(self):
        rows=c.allocation()
        self.assertEqual(len(rows),9)
        self.assertEqual(len({(r['family'],r['size']) for r in rows}),9)
        for family in c.RULES:
            rs=[r for r in rows if r['family']==family]
            for position in range(3): self.assertEqual(set(r['arm_order'][position] for r in rs),{'S1','S3','D3'})

    def test_specialist_and_integrator_boundaries(self):
        l={'offset':1}; r={'raw_reading':2}
        left=c.messages('calibration',3,'left',l,r)
        self.assertEqual(json.loads(left[1]['content'])['record'],l)
        self.assertNotIn('raw_packets',json.loads(left[1]['content']))
        prior={'left':{'record':{'offset':0},'reason':'altered'},'right':{'record_unavailable':True}}
        integrated=c.messages('calibration',3,'D3',l,r,prior)
        body=json.loads(integrated[1]['content'])
        self.assertEqual(body['transmitted_records'],prior)
        self.assertNotIn('raw_packets',body)
        for stage in ('S1','S30','S31','S32'):
            prior={'S30':{'answer_unavailable':True},'S31':{'probabilities':[1,0,0],'reason':''}}
            self.assertEqual(json.loads(c.messages('calibration',3,stage,l,r,prior)[1]['content'])['raw_packets'],{'left':l,'right':r})

    def test_valid_but_altered_record_is_not_repaired(self):
        value={'record':{'offset':2},'reason':''}
        self.assertEqual(c.validate_record(json.dumps(value),'calibration',3,'left'),value)

    def test_malformed_record_rejected(self):
        for value in ({'record':{'offset':True},'reason':''},{'record':{'offset':3},'reason':''},{'record':{},'reason':''},{'record':{'offset':1,'extra':0},'reason':''}):
            with self.assertRaises(ValueError): c.validate_record(json.dumps(value),'calibration',3,'left')
        with self.assertRaises(ValueError): c.validate_record('{"record":{"first_stage_map":[0,0,2]},"reason":""}','routing',3,'left')
        with self.assertRaises(ValueError): c.validate_record('{"record":{"offset":0,"offset":1},"reason":""}','calibration',3,'left')

    def test_probability_failures_and_roundoff(self):
        for probabilities in ([True,0,0],[10**400,0,0],[float('nan'),0,0],[float('inf'),0,0],[.5,.5,.5],[-.1,.1,1],[1,0]):
            with self.assertRaises(ValueError): c.validate_answer(json.dumps({'probabilities':probabilities,'reason':''}),3)
        value=c.validate_answer('{"probabilities":[0.3333333,0.3333333,0.3333333],"reason":""}',3)
        self.assertAlmostEqual(sum(value['probabilities']),1)
        self.assertAlmostEqual(c.brier(value,1),2/3)
        self.assertEqual(c.brier({'probabilities':[1,0,0]},0),0)
        self.assertEqual(c.brier({'probabilities':[1,0,0]},1),2)

    def test_all_legal_local_packets_fit_contract(self):
        for family in c.RULES:
            for size in (3,4,5):
                seen=set()
                for _,l,r in worlds(family,size):
                    for side,values in (('left',l),('right',r)):
                        key=(side,values)
                        if key in seen: continue
                        seen.add(key)
                        record=packet(family,size,side,values)
                        value={'record':record,'reason':''}
                        self.assertEqual(c.validate_record(json.dumps(value),family,size,side),value)

if __name__=='__main__': unittest.main()
