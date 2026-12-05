
"""Regression tests for PyRIM regression-tree modeling."""

import unittest

import numpy as np

from pyrim.analysis.regression_tree import build_regression_tree

class TestRegressionTree(unittest.TestCase):
    """Verify the existing difficulty regression implementation."""

    def setUp(self):
        """Create six synthetic scores with ten result fields."""
        self.results = [
            ["A.xml", 10, 20, 0, 2, 3, "A", 6, -2.0, 1],
            ["B.xml", 12, 25, 1, 3, 4, "B", 5, -1.0, 1],
            ["C.xml", 15, 30, 2, 4, 5, "C", 4, -0.5, 2],
            ["D.xml", 20, 35, 3, 6, 7, "D", 3, 0.5, 2],
            ["E.xml", 25, 45, 4, 8, 9, "E", 2, 1.0, 3],
            ["F.xml", 30, 50, 5, 9, 11, "F", 1, 2.0, 3],
        ]

    def test_output_structure(self):
        """Return the fitted model, predictors, and pruning alpha."""
        report = build_regression_tree(self.results)

        self.assertEqual(
            set(report),
            {"tree", "features", "cp_alpha"}
        )

        self.assertEqual(len(report["features"]), 5)
        self.assertGreaterEqual(report["cp_alpha"], 0.0)
        self.assertEqual(report["tree"].n_features_in_, 5)

    def test_mapped_difficulty_target(self):
        """Fit the model to the user-mapped difficulty column."""
        data = [
            ["A.xml", 10, 20, 0, 2, 3, "A", 3, -1, 2],
            ["B.xml", 15, 25, 1, 3, 4, "B", 2, 0, 2],
            ["C.xml", 20, 30, 2, 4, 5, "C", 1, 1, 2],
        ]

        report = build_regression_tree(data)

        X = np.array(
            [row[1:6] for row in data],
            dtype=float
        )

        predictions = report["tree"].predict(X)

        np.testing.assert_allclose(
            predictions,
            [2.0, 2.0, 2.0]
        )

    def test_reproducibility(self):
        """Produce identical predictions with the same random state."""
        first = build_regression_tree(self.results)
        second = build_regression_tree(self.results)

        X = np.array(
            [row[1:6] for row in self.results],
            dtype=float
        )

        np.testing.assert_allclose(
            first["tree"].predict(X),
            second["tree"].predict(X)
        )

        self.assertEqual(
            first["cp_alpha"],
            second["cp_alpha"]
        )

    def test_invalid_input(self):
        """Reject empty, incomplete, and insufficient corpora."""
        with self.assertRaises(ValueError):
            build_regression_tree([])

        with self.assertRaises(ValueError):
            build_regression_tree([["A.xml", 10]])

        with self.assertRaises(ValueError):
            build_regression_tree(self.results[:2])

    def test_non_finite_predictor(self):
        """Reject invalid numerical values."""
        data = [row.copy() for row in self.results]
        data[0][1] = float("nan")

        with self.assertRaises(ValueError):
            build_regression_tree(data)


    def test_minimum_leaves(self):
        """Preserve the requested minimum number of leaves."""
        report = build_regression_tree(
            self.results,
            min_leaves=3
        )

        self.assertGreaterEqual(
            report["tree"].get_n_leaves(),
            3
        )

    def test_unattainable_minimum_leaves(self):
        """Preserve the maximum feasible number of leaves."""
        report = build_regression_tree(
            self.results,
            min_leaves=10
        )

        self.assertEqual(
            report["tree"].get_n_leaves(),
            3
        )

    def test_minimum_leaves_constant_target(self):
        """Preserve a single leaf when all targets are identical."""
        data = [row.copy() for row in self.results]

        for row in data:
            row[9] = 2

        report = build_regression_tree(
            data,
            min_leaves=3
        )

        self.assertEqual(
            report["tree"].get_n_leaves(),
            1
        )

if __name__ == "__main__":
    unittest.main()
