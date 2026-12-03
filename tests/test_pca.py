
"""Regression tests for PyRIM principal component analysis."""

import copy
import unittest

from pyrim.analysis.pca import build_complexity_index


class TestPCA(unittest.TestCase):
    """Verify the existing RIM PCA implementation."""

    def setUp(self):
        """Create a corpus with five increasing indicator profiles."""
        self.results = [
            ["A.xml", 1, 10, 0, 2, 3, "Score A"],
            ["B.xml", 2, 20, 1, 4, 6, "Score B"],
            ["C.xml", 3, 30, 2, 6, 9, "Score C"],
            ["D.xml", 4, 40, 3, 8, 12, "Score D"],
            ["E.xml", 5, 50, 4, 10, 15, "Score E"],
        ]

    def test_output_structure(self):
        """Return five loadings, variance ratio, and ranked scores."""
        loadings, variance, ranking = build_complexity_index(
            self.results
        )

        self.assertEqual(len(loadings), 5)
        self.assertEqual(len(ranking), 5)

        self.assertGreaterEqual(variance, 0.0)
        self.assertLessEqual(variance, 1.0)

        for record in ranking:
            self.assertEqual(len(record), 4)

    def test_pc1_orientation_and_ranking(self):
        """Preserve PC1 orientation and descending ranking."""
        loadings, variance, ranking = build_complexity_index(
            self.results
        )

        self.assertGreaterEqual(sum(loadings), 0.0)

        self.assertEqual(
            [record[0] for record in ranking],
            [1, 2, 3, 4, 5]
        )

        self.assertEqual(
            [record[1] for record in ranking],
            ["E.xml", "D.xml", "C.xml", "B.xml", "A.xml"]
        )

        scores = [record[3] for record in ranking]

        self.assertTrue(
            all(
                scores[i] >= scores[i + 1]
                for i in range(len(scores) - 1)
            )
        )

        self.assertAlmostEqual(variance, 1.0)

    def test_input_unchanged(self):
        """Ensure PCA does not modify the original corpus records."""
        original = copy.deepcopy(self.results)

        build_complexity_index(self.results)

        self.assertEqual(self.results, original)


if __name__ == "__main__":
    unittest.main()
