import math
import unittest

import numpy as np

from collective_lab.precision_review_v16 import allocation, cell_statistics, intervals, moments, scenarios, simulate
from collective_lab.precision_v16 import CELLS, stratified_interval


class PrecisionReviewTests(unittest.TestCase):
    def test_vectorized_matches_frozen_scalar_interval(self):
        rng = np.random.default_rng(903)
        for n in (30, 36, 63):
            counts = allocation(n)
            samples = [rng.uniform(-.7, .8, (12, size)) for size in counts]
            means, variances = cell_statistics(samples)
            got = intervals(means, variances, counts)
            for i in range(12):
                expected = stratified_interval({cell: values[i].tolist() for cell, values in zip(CELLS, samples)})
                self.assertAlmostEqual(got["estimate"][i], expected["estimate"])
                self.assertAlmostEqual(got["df"][i], expected["degrees_of_freedom"])
                np.testing.assert_allclose([got["lower"][i], got["upper"][i]], expected["approximate_interval"], rtol=1e-12)
                np.testing.assert_allclose([got["bounded_lower"][i], got["bounded_upper"][i]], expected["bounded_independent_task_interval"])

    def test_constant_cells_do_not_create_numerical_variance_or_claims(self):
        counts = allocation(63)
        values = [np.full((3, size), .1) for size in counts]
        got = intervals(*cell_statistics(values), counts)
        self.assertFalse(got["available"].any())
        self.assertTrue(np.isnan(got["lower"]).all())
        self.assertTrue((got["bounded_lower"] < 0).all())

    def test_equal_cell_weight_is_not_naive_task_weight(self):
        counts = allocation(30)
        means = np.array([[.36]+[0.0]*8])
        got = intervals(means, np.ones((1, 9))*.01, counts)
        self.assertAlmostEqual(got["estimate"][0], .04)
        self.assertNotAlmostEqual(got["estimate"][0], float(means[0] @ counts/30))

    def test_all_scenarios_have_known_mean_and_bounded_support(self):
        laws = scenarios(.1322314049586777)
        self.assertEqual(len(laws), 26)
        self.assertEqual(len({s["name"] for s in laws}), 26)
        for scenario in laws:
            stats = [moments(law) for law in scenario["cells"]]
            target = 0 if scenario["name"].endswith("null") else .05
            self.assertAlmostEqual(sum(s[0] for s in stats)/9, target)
            self.assertTrue(all(s[1] >= 0 and -2 <= s[2][0] <= s[2][1] <= 2 for s in stats))

    def test_missing_intervals_stay_in_power_denominator(self):
        scenario = {"name": "constant", "cells": [{"kind": "uniform", "mean": .05, "sd": 0} for _ in CELLS]}
        got = simulate(scenario, 30, 100, 1)
        self.assertEqual(got["interval_available"]["rate"], 0)
        self.assertIsNone(got["coverage_conditional_on_available"]["rate"])
        self.assertEqual(got["covered_and_available"]["rate"], 0)
        self.assertEqual(got["coverage_with_full_range_for_unavailable"]["rate"], 1)
        self.assertEqual(got["positive_claim"]["rate"], 0)
        self.assertEqual(got["positive_claim"]["denominator"], 100)

    def test_fixed_stream_reproducibility_and_allocation_validation(self):
        scenario = scenarios(.13)[0]
        self.assertEqual(simulate(scenario, 30, 100, 71), simulate(scenario, 30, 100, 71))
        self.assertEqual(allocation(30), [4, 3, 3, 3, 4, 3, 3, 3, 4])
        for n in (9, 31):
            with self.assertRaises(ValueError):
                allocation(n)


if __name__ == "__main__":
    unittest.main()
