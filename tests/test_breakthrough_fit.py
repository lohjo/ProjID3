"""Behaviour tests for the breakthrough fitter's pure maths.

Run with ``python -m unittest discover -s tests`` from the repository root, or
through ``scripts/check.sh``. Only the deterministic layers are covered: the
statistics, the unit conversions, the performance metrics and the model
registry contract. The curve_fit optimiser itself is not pinned here, because
its last digits move with the installed SciPy and a tolerance loose enough to
survive that would not catch anything.
"""

import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src", "solver"))

from breakthrough_fit import isotherm, models, performance, stats  # noqa: E402


class TestStats(unittest.TestCase):
    """compute_stats against hand arithmetic on a four-point residual."""

    def setUp(self):
        # resid = [0, 0, 0, -1] -> rss 1.0; ybar 1.5 -> tss 5.0
        self.obs = np.array([0.0, 1.0, 2.0, 3.0])
        self.pred = np.array([0.0, 1.0, 2.0, 4.0])
        self.s = stats.compute_stats(self.obs, self.pred, n_params=2)

    def test_sums_of_squares(self):
        self.assertAlmostEqual(self.s.rss, 1.0, places=12)
        self.assertAlmostEqual(self.s.tss, 5.0, places=12)

    def test_r2_and_adjusted_r2(self):
        self.assertAlmostEqual(self.s.r2, 0.8, places=12)
        # 1 - (1 - 0.8) * (n - 1) / (n - p) = 1 - 0.2 * 3 / 2
        self.assertAlmostEqual(self.s.adj_r2, 0.7, places=12)

    def test_rmse_uses_n_minus_two(self):
        self.assertAlmostEqual(self.s.rmse, math.sqrt(0.5), places=12)

    def test_reduced_chi2_defaults_to_rss_over_dof(self):
        self.assertAlmostEqual(self.s.chi2_red, 0.5, places=12)

    def test_aic_and_small_sample_correction(self):
        expected_aic = 4.0 * math.log(0.25) + 4.0
        self.assertAlmostEqual(self.s.aic, expected_aic, places=12)
        # + 2p(p+1)/(n-p-1) = + 2*2*3/1
        self.assertAlmostEqual(self.s.aicc, expected_aic + 12.0, places=12)

    def test_aad_skips_near_zero_observations(self):
        # Only the last point contributes: |−1 / 3| / 4 points.
        self.assertAlmostEqual(self.s.aad, (1.0 / 3.0) / 4.0, places=12)

    def test_perfect_fit(self):
        s = stats.compute_stats(self.obs, self.obs, n_params=2)
        self.assertAlmostEqual(s.rss, 0.0, places=12)
        self.assertAlmostEqual(s.r2, 1.0, places=12)
        self.assertAlmostEqual(s.rmse, 0.0, places=12)

    def test_all_nan_input_does_not_raise(self):
        nans = np.array([np.nan, np.nan])
        s = stats.compute_stats(nans, nans, n_params=2)
        self.assertEqual(s.n, 0)
        self.assertEqual(s.rss, np.inf)

    def test_non_finite_pairs_are_dropped(self):
        obs = np.array([0.0, 1.0, 2.0, 3.0, np.nan])
        pred = np.array([0.0, 1.0, 2.0, 4.0, 9.0])
        s = stats.compute_stats(obs, pred, n_params=2)
        self.assertEqual(s.n, 4)
        self.assertAlmostEqual(s.rss, 1.0, places=12)


class TestFTest(unittest.TestCase):

    def test_no_extra_parameter_is_not_a_test(self):
        self.assertTrue(math.isnan(stats.f_test(2.0, 1.0, 100, 100)))

    def test_zero_residual_complex_model_is_not_a_test(self):
        self.assertTrue(math.isnan(stats.f_test(2.0, 0.0, 100, 99)))

    def test_no_improvement_is_not_a_test(self):
        self.assertTrue(math.isnan(stats.f_test(1.0, 1.0, 100, 99)))

    def test_bigger_improvement_gives_smaller_p(self):
        strong = stats.f_test(2.0, 1.0, 100, 99)
        weak = stats.f_test(2.0, 1.9, 100, 99)
        self.assertLess(strong, weak)
        for p in (strong, weak):
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)


class TestIsotherm(unittest.TestCase):

    def test_pure_co2_at_stp(self):
        # 1e6 ppm = pure gas: n/V = P / (R T).
        got = isotherm.ppm_to_mol_m3(1e6, T_K=298.0, P_Pa=101_325.0)
        self.assertAlmostEqual(got, 101_325.0 / (8.314 * 298.0), places=9)

    def test_conversion_is_linear_in_ppm(self):
        a = isotherm.ppm_to_mol_m3(50_000.0)
        b = isotherm.ppm_to_mol_m3(100_000.0)
        self.assertAlmostEqual(2.0 * a, b, places=12)

    def test_back_calculated_q0(self):
        # tau * flow * C0 / mass = 100 * 2 * 3 / 1.5
        got = isotherm.back_calculate_q0(100.0, 2.0, 3.0, 1.5)
        self.assertAlmostEqual(got, 400.0, places=12)

    def test_back_calculated_q0_rejects_bad_mass(self):
        self.assertTrue(math.isnan(isotherm.back_calculate_q0(100.0, 2.0, 3.0, 0.0)))

    def test_thomas_form(self):
        self.assertAlmostEqual(
            isotherm.back_calculate_q0_from_kT(4.0, 2.0, 0.5), 1.0, places=12)


class TestPerformance(unittest.TestCase):
    """A straight ramp 0 -> 1 over 20 s, where every metric is exact."""

    def setUp(self):
        self.t = np.array([0.0, 10.0, 20.0])
        self.y = np.array([0.0, 0.5, 1.0])

    def test_breakthrough_times(self):
        m = performance.metrics(self.t, self.y, 2.0, 3.0, 1.5, 0.38)
        self.assertAlmostEqual(m.t_b, 1.0, places=12)
        self.assertAlmostEqual(m.t50, 10.0, places=12)
        self.assertAlmostEqual(m.t_E, 19.0, places=12)

    def test_mass_transfer_zone_length(self):
        # [1 - (t_E - t_b) / (2 t_E)] * L = (1 - 18/38) * 0.38
        m = performance.metrics(self.t, self.y, 2.0, 3.0, 1.5, 0.38)
        self.assertAlmostEqual(m.L_MTZ_m, 0.2, places=12)

    def test_stoichiometric_time_and_efficiency(self):
        m = performance.metrics(self.t, self.y, 2.0, 3.0, 1.5, 0.38)
        self.assertAlmostEqual(m.t_star, 10.0, places=12)
        self.assertAlmostEqual(m.efficiency, 0.1, places=12)

    def test_dynamic_capacity_has_no_stray_factor_of_1000(self):
        # Truncated at t_E = 19 s the integrand is [1, 0.5] over [0, 10],
        # so the integral is 7.5 and q = 2 * 3 * 7.5 / 1.5 = 30 mol/kg.
        # An audit in 2026-05 removed a /1000 here that put q_dyn 1000x low.
        m = performance.metrics(self.t, self.y, 2.0, 3.0, 1.5, 0.38)
        self.assertAlmostEqual(m.q_dyn_mol_per_kg, 30.0, places=12)

    def test_curve_that_never_breaks_through(self):
        y = np.array([0.0, 0.01, 0.02])
        m = performance.metrics(self.t, y, 2.0, 3.0, 1.5, 0.38)
        self.assertTrue(math.isnan(m.t_b))
        self.assertTrue(math.isnan(m.L_MTZ_m))

    def test_capacity_rejects_bad_mass_and_flow(self):
        self.assertTrue(math.isnan(
            performance.q_dyn_trapz(self.t, self.y, 2.0, 3.0, 0.0)))
        self.assertTrue(math.isnan(
            performance.q_dyn_trapz(self.t, self.y, 0.0, 3.0, 1.5)))

    def test_level_reached_at_first_sample(self):
        y = np.array([0.5, 0.7, 1.0])
        self.assertAlmostEqual(
            performance.t_breakthrough(self.t, y, 0.05), 0.0, places=12)


class TestModelRegistry(unittest.TestCase):

    def test_twenty_four_models_with_unique_codes(self):
        codes = [m.code for m in models.REGISTRY]
        self.assertEqual(len(codes), 24)
        self.assertEqual(len(set(codes)), 24)
        self.assertEqual(codes[0], "M01")

    def test_bounds_match_parameter_names(self):
        for m in models.REGISTRY:
            with self.subTest(code=m.code):
                self.assertEqual(len(m.bounds), len(m.param_names))
                self.assertEqual(m.p, len(m.param_names))
                for lo, hi in m.bounds:
                    self.assertLess(lo, hi)

    def test_every_model_evaluates_in_bounds_without_raising(self):
        # The fitter calls func(t, *params) for in-bounds params on every
        # start. A raise kills the whole run, so this is the real contract;
        # a non-finite result is tolerated and handled downstream.
        t = np.linspace(1.0, 3600.0, 50)
        for m in models.REGISTRY:
            with self.subTest(code=m.code):
                mid = [0.5 * (lo + hi) for lo, hi in m.bounds]
                with np.errstate(all="ignore"):
                    out = np.asarray(m.func(t, *mid), dtype=float)
                self.assertEqual(out.shape, t.shape)

    def test_logistic_is_half_at_its_half_time(self):
        tau = 900.0
        got = models.model_M01(np.array([tau]), 0.01, tau)
        self.assertAlmostEqual(float(got[0]), 0.5, places=12)

    def test_logistic_is_monotone_and_bounded(self):
        t = np.linspace(0.0, 3600.0, 200)
        y = models.model_M01(t, 0.01, 900.0)
        self.assertTrue(np.all(np.diff(y) >= 0.0))
        self.assertTrue(np.all((y >= 0.0) & (y <= 1.0)))

    def test_logistic_does_not_overflow_on_extreme_rates(self):
        with np.errstate(all="raise"):
            y = models.model_M01(np.array([0.0, 1e6]), 1.0, 1e6)
        self.assertTrue(np.all(np.isfinite(y)))

    def test_unknown_code_is_rejected(self):
        with self.assertRaises(KeyError):
            models.get_model("M99")

    def test_lookup_returns_the_registered_model(self):
        self.assertEqual(models.get_model("M11").code, "M11")


if __name__ == "__main__":
    unittest.main()
