import itertools
import math
import unittest

import numpy as np

from collective_lab.betting_precision_v16 import FRACTIONS, fixed_sample_interval, log_evalue
from collective_lab.precision_v16 import CELLS
from collective_lab.precision_review_v16 import allocation


class BettingPrecisionTests(unittest.TestCase):
    def test_direct_product_matches_log_mixture(self):
        values = np.array([[.4, -.8, .1, 1.2], [2., -2., .5, -.5]])
        for m in (-1., 0., .05, 1.):
            expected = [math.log(sum(math.prod(1+q*(y-m)/(2+m) for y in row) for q in FRACTIONS)/len(FRACTIONS)) for row in values]
            np.testing.assert_allclose(log_evalue(values, m, 2), expected, atol=1e-12)

    def test_exact_nonidentical_null_expectation_at_most_one(self):
        # Independent two-point distributions with unequal means, including
        # cases where some individual means exceed the null aggregate mean.
        for probabilities in ((.1, .3, .7, .9), (.1, .2, .3, .4)):
            outcomes = np.array(list(itertools.product((-2., 2.), repeat=4)))
            weights = np.array([math.prod(p if y == 2 else 1-p for p, y in zip(probabilities, row)) for row in outcomes])
            actual_mean = sum(4*p-2 for p in probabilities)/4
            for null_mean in (actual_mean, actual_mean+.2):
                evalues = np.exp(log_evalue(outcomes, null_mean, 2))
                self.assertLessEqual(float(weights @ evalues), 1+1e-12)

    def test_monotonicity_boundary_and_sign_symmetry(self):
        values = np.array([[.1, .3, -.1, 1.], [0., .5, -.5, 1.]])
        logs = np.array([log_evalue(values, m, 2) for m in np.linspace(-1.9, 1.9, 31)])
        self.assertTrue(np.all(np.diff(logs, axis=0) <= 0))
        self.assertEqual(log_evalue(np.array([[-2., -2.]]), -2, 2)[0], 0)
        self.assertTrue(math.isinf(log_evalue(np.array([[-2., 0.]]), -2, 2)[0]))
        cells = {c: [.1, .3, -.1, 1.] for c in CELLS}
        counts = dict.fromkeys(CELLS, 4)
        positive = fixed_sample_interval(cells, planned_counts=counts)
        negative = fixed_sample_interval({c: [-x for x in xs] for c, xs in cells.items()}, planned_counts=counts)
        np.testing.assert_allclose(positive["interval"], [-negative["interval"][1], -negative["interval"][0]])

    def test_inversion_and_precision_certificate_agree(self):
        rng = np.random.default_rng(42)
        for n in (30, 288, 504):
            counts = allocation(n)
            for _ in range(3):
                samples = [rng.uniform(-.25, .35, k) for k in counts]
                cells = dict(zip(CELLS, [s.tolist() for s in samples]))
                got = fixed_sample_interval(cells, planned_counts=dict(zip(CELLS, counts)))
                values = np.array([[x*n/(9*k) for s, k in zip(samples, counts) for x in s]])
                mean = got["estimate"]
                m = got["support_radius"]
                certificate = bool(log_evalue(values, mean-.05, m)[0] > math.log(40) and log_evalue(-values, -mean-.05, m)[0] > math.log(40))
                self.assertEqual(got["precision_target_met"], certificate)
                self.assertLessEqual(got["interval"][0], mean)
                self.assertGreaterEqual(got["interval"][1], mean)
                self.assertEqual(got["positive_effect_supported"], got["interval"][0] > 0)

    def test_quiet_small_sample_does_not_claim_benefit(self):
        got = fixed_sample_interval({c: [.018]*4 for c in CELLS}, planned_counts=dict.fromkeys(CELLS, 4))
        self.assertLess(got["interval"][0], 0)
        self.assertFalse(got["positive_effect_supported"])
        self.assertFalse(got["anytime_valid"])

    def test_incomplete_or_out_of_range_sample_rejected(self):
        cells = {c: [0.]*4 for c in CELLS}
        for bad in ([0.]*3, [0., 0., 0., 2.1], [0., 0., 0., float('nan')]):
            with self.assertRaises(ValueError):
                fixed_sample_interval({**cells, CELLS[0]: bad}, planned_counts=dict.fromkeys(CELLS, 4))


if __name__ == "__main__":
    unittest.main()
