"""Behaviour tests for the CSV parser.

Run with ``python -m unittest discover -s tests`` from the repository root, or
through ``scripts/check.sh``.

``scripts/check.sh`` otherwise never touches ``parse.py``, so a parser that
stopped recognising a file format, dropped a column or returned concentrations
in the wrong unit would leave every check green while
``python -m breakthrough_fit.main`` was broken for every user.

These assert the parser's contract rather than exact row counts. Despiking is
a tunable, so pinning ``n`` here would turn a deliberate threshold change into
a CI failure. A format letter, a column set, a time axis that runs forwards
and a concentration in ppm are not tunables.

The format A and B fixtures are synthetic placeholder runs. They are used here
only because they are the committed examples of those two formats; nothing in
this file treats any of them as measured results.
"""
import os
import sys
import unittest

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLVER = os.path.join(REPO, "src", "solver")
sys.path.insert(0, SOLVER)

from breakthrough_fit.parse import DataParser  # noqa: E402

# One committed file per format the parser claims to auto-detect.
FIXTURES = {
    "A": os.path.join("data", "May-20-2026Run2conc5_flow0.1.csv"),
    "B": os.path.join("data", "100ml_2g.csv"),
    "C": os.path.join("data", "new runs", "run 3.csv"),
    "D": os.path.join("data", "newest runs", "2026-07-03-conc5-flow0.10.csv"),
}


class TestParserContract(unittest.TestCase):
    """Every documented format parses into a usable run."""

    @classmethod
    def setUpClass(cls):
        cls.runs = {}
        cls.failures = {}
        for fmt, rel in FIXTURES.items():
            path = os.path.join(SOLVER, rel)
            if not os.path.exists(path):
                raise unittest.SkipTest(f"missing fixture {rel}")
            try:
                cls.runs[fmt] = DataParser().parse(path)
            except Exception as exc:  # reported by test_every_fixture_parses
                cls.failures[fmt] = f"{rel}: {type(exc).__name__}: {exc}"

    def test_every_fixture_parses(self):
        self.assertEqual(
            self.failures, {},
            "DataParser.parse raised on a committed file. Either auto_detect no "
            "longer recognises that format or the format's parser is broken.")

    def test_each_format_is_detected(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                self.assertEqual(run.fmt, fmt)

    def test_columns_the_fitter_reads_are_present(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                for col in ("t", "C_C0", "C0_ppm"):
                    self.assertIn(col, run.df.columns)

    def test_runs_are_not_empty(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                self.assertGreater(len(run.df), 10)

    def test_time_runs_forwards(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                t = run.df["t"].to_numpy(dtype=float)
                self.assertTrue(np.all(np.isfinite(t)))
                self.assertTrue(np.all(np.diff(t) >= 0.0))

    def test_inlet_concentration_is_in_ppm(self):
        # A stray factor of 1000 either way leaves this band. The committed
        # runs are 5, 10 and 15 % CO2, so hundreds of thousands of ppm at most.
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                self.assertTrue(np.isfinite(run.c0_ppm))
                self.assertGreater(run.c0_ppm, 1e3)
                self.assertLess(run.c0_ppm, 1e6)

    def test_normalised_concentration_stays_near_zero_to_one(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                y = run.df["C_C0"].to_numpy(dtype=float)
                y = y[np.isfinite(y)]
                self.assertGreater(y.size, 0)
                self.assertGreaterEqual(y.min(), -0.1)
                self.assertLessEqual(y.max(), 1.5)

    def test_run_id_and_filename_are_set(self):
        for fmt, run in self.runs.items():
            with self.subTest(fmt=fmt):
                self.assertTrue(run.run_id)
                self.assertTrue(run.filename)


if __name__ == "__main__":
    unittest.main()
