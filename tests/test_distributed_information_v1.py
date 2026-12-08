import unittest
from collective_lab.distributed_information_v1 import worlds, solve, census, packet

class DistributedInformationTests(unittest.TestCase):
    def test_calibration_requires_both_packets(self):
        for size in (3,4,5):
            cell=census('calibration',size)
            for side in ('left','right'):
                self.assertAlmostEqual(cell['information'][side]['expected_brier_loss'],1-1/size)
            self.assertEqual(cell['information']['pooled']['expected_brier_loss'],0)

    def test_provenance_preserves_agreement_cases(self):
        for size in (3,4,5):
            cell=census('provenance',size)
            self.assertAlmostEqual(cell['information']['right']['ambiguous_probability'],1-1/size)
            self.assertAlmostEqual(cell['information']['right']['expected_brier_loss'],.5*(1-1/size))
            rows=worlds('provenance',size)
            self.assertEqual(sum(left_right[1][0]==left_right[1][1] for _,*left_right in rows),2*size)

    def test_routing_uses_ordered_composition(self):
        self.assertEqual(solve('routing',3,(1,0,2),(0,0,2,1)),2)
        cell=census('routing',3)
        self.assertEqual(cell['worlds'],108)
        self.assertAlmostEqual(cell['information']['left']['expected_brier_loss'],2/3)
        self.assertAlmostEqual(cell['information']['right']['expected_brier_loss'],2/3)
        self.assertEqual(cell['information']['pooled']['expected_brier_loss'],0)

    def test_targets_are_uniform_and_recoverable(self):
        from collections import Counter
        for family in ('calibration','provenance','routing'):
            rows=worlds(family,3)
            self.assertEqual(len(set(Counter(t for t,_,_ in rows).values())),1)
            for target,left,right in rows:
                self.assertEqual(solve(family,3,left,right),target)
                self.assertNotIn('target',packet(family,3,'left',left))
                self.assertNotIn('target',packet(family,3,'right',right))

    def test_invalid_family_or_size_rejected(self):
        for family,size in (('unknown',3),('routing',2),('routing',True),('routing',6)):
            with self.assertRaises(ValueError): worlds(family,size)

if __name__=='__main__': unittest.main()
