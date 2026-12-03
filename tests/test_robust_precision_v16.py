import math
from statistics import mean, variance
import unittest

import numpy as np

from collective_lab.precision_v16 import CELLS
from collective_lab.precision_review_v16 import allocation, cell_statistics, moments
from collective_lab.robust_precision_v16 import fixed_sample_interval
from collective_lab.robust_precision_review_v16 import challenge_scenarios, intervals, simulate


class RobustPrecisionTests(unittest.TestCase):
    def test_formula_normalization_and_two_tail_allowance(self):
        cells = {cell: [-.1, 0, .2, .4] for cell in CELLS}
        result = fixed_sample_interval(cells, planned_counts=dict.fromkeys(CELLS, 4))
        values = sum(cells.values(), [])
        n, log_term = len(values), math.log(80)
        expected = math.sqrt(2*variance(values)*log_term/n)+28*log_term/(3*(n-1))
        self.assertAlmostEqual(result["estimate"], mean(values))
        self.assertAlmostEqual(result["unclipped_half_width"], expected)

    def test_unequal_cells_keep_estimand_and_expand_support(self):
        counts = allocation(30)
        cells = {cell: [.36 if i == 0 else 0]*counts[i] for i, cell in enumerate(CELLS)}
        result = fixed_sample_interval(cells, planned_counts=dict(zip(CELLS, counts)))
        self.assertAlmostEqual(result["estimate"], .04)
        self.assertAlmostEqual(result["transformed_support_width"], 40/9)
        self.assertGreater(result["transformed_pooled_variance"], 0)

    def test_constant_sample_retains_unseen_error_allowance(self):
        for n in (36, 126, 792):
            counts = allocation(n)
            result = fixed_sample_interval({c: [.018]*k for c, k in zip(CELLS, counts)}, planned_counts=dict(zip(CELLS, counts)))
            self.assertEqual(result["transformed_pooled_variance"], 0)
            self.assertGreater(result["unseen_error_allowance"], .05)
            self.assertLess(result["interval"][0], 0)
            self.assertFalse(result["positive_effect_supported"])

    def test_vectorized_matches_scalar_and_direct_transformed_variance(self):
        rng = np.random.default_rng(20261203)
        for n in (30, 36, 126):
            counts = allocation(n)
            samples = [rng.uniform(-2, 2, (10, k)) for k in counts]
            samples[0][0, :] = .1
            got = intervals(*cell_statistics(samples), counts)
            for i in range(10):
                scalar = fixed_sample_interval({c: x[i].tolist() for c, x in zip(CELLS, samples)}, planned_counts=dict(zip(CELLS, counts)))
                transformed = [v*n/(9*k) for x, k in zip(samples, counts) for v in x[i]]
                self.assertAlmostEqual(got["variance"][i], variance(transformed))
                self.assertAlmostEqual(got["radius"][i], scalar["unclipped_half_width"])
                np.testing.assert_allclose([got["lower"][i], got["upper"][i]], scalar["interval"], atol=1e-12)

    def test_missing_extra_and_invalid_observations_fail_closed(self):
        counts = dict.fromkeys(CELLS, 4)
        cells = {c: [0.]*4 for c in CELLS}
        for values in ([0.]*3, [0.]*5, [0., 0., 0., True], [0., 0., 0., float('nan')],
                       [0., 0., 0., float('inf')], [0., 0., 0., 2.01], [0., 0., 0., '0']):
            with self.assertRaises(ValueError):
                fixed_sample_interval({**cells, CELLS[0]: values}, planned_counts=counts)
        with self.assertRaises(ValueError):
            fixed_sample_interval({k: v for k, v in cells.items() if k != CELLS[0]}, planned_counts=counts)
        with self.assertRaises(ValueError):
            fixed_sample_interval(cells, planned_counts={**counts, CELLS[0]: True})
        for confidence in (True, .5, 1., float('nan')):
            with self.assertRaises(ValueError):
                fixed_sample_interval(cells, planned_counts=counts, confidence=confidence)

    def test_sign_reversal_and_support_clipping(self):
        cells = {c: [2.]*4 for c in CELLS}
        positive = fixed_sample_interval(cells, planned_counts=dict.fromkeys(CELLS, 4))
        negative = fixed_sample_interval({c: [-2.]*4 for c in CELLS}, planned_counts=dict.fromkeys(CELLS, 4))
        self.assertEqual(positive["interval"][1], 2)
        self.assertEqual(positive["interval"], [-negative["interval"][1], -negative["interval"][0]])

    def test_challenges_retain_known_mean_and_bounds(self):
        scenarios = challenge_scenarios()
        self.assertEqual(len(scenarios), 8)
        for scenario in scenarios:
            stats = [moments(law) for law in scenario["cells"]]
            self.assertAlmostEqual(sum(s[0] for s in stats)/9, 0 if scenario["name"].endswith("null") else .05)
            self.assertTrue(all(-2 <= s[2][0] <= s[2][1] <= 2 for s in stats))

    def test_seeded_simulation_reproducible(self):
        scenario = challenge_scenarios()[0]
        first = simulate(scenario, 30, 100, 123)
        self.assertEqual(first, simulate(scenario, 30, 100, 123))
        self.assertEqual(first["coverage"]["rate"], 1)
        self.assertEqual(first["positive_claim"]["rate"], 0)


if __name__ == "__main__":
    unittest.main()
