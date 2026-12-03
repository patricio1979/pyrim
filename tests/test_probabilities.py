
"""Regression tests for PyRIM empirical probability calculations."""

import unittest

from pyrim.indicators.probabilities import (
    empirical_probabilities,
    frequency_count,
    his_to_prob,
)


class TestProbabilities(unittest.TestCase):
    """Verify probability calculations before module migration."""

    def test_frequency_count(self):
        """Count repeated observations."""
        result = frequency_count(["A", "A", "B"])

        self.assertEqual(result, {"A": 2, "B": 1})

    def test_empirical_probabilities(self):
        """Calculate empirical probabilities."""
        result = empirical_probabilities(["A", "A", "B"])

        self.assertAlmostEqual(result["A"], 2 / 3)
        self.assertAlmostEqual(result["B"], 1 / 3)

    def test_empty_probabilities(self):
        """Return an empty distribution for empty input."""
        self.assertEqual(empirical_probabilities([]), {})

    def test_progressive_mru_probabilities(self):
        """Verify cumulative probabilities across two MRUs."""
        histo = [
            [
                [
                    ("a", "A"),
                    ("b", "A"),
                    ("c", "B"),
                ]
            ]
        ]

        rhythm_meas = [
            [
                [
                    ("a", 0, 0, 0),
                    ("b", 0, 0, 1),
                    ("c", 0, 0, 1),
                ]
            ]
        ]

        probabilities, counts, mru_counts = his_to_prob(
            2, histo, rhythm_meas
        )

        self.assertEqual(mru_counts, [
            {"A": 1},
            {"A": 1, "B": 1},
        ])

        self.assertEqual(counts, [
            {"A": 1},
            {"A": 2, "B": 1},
        ])

        self.assertEqual(probabilities[0], {"A": 1.0})
        self.assertAlmostEqual(probabilities[1]["A"], 2 / 3)
        self.assertAlmostEqual(probabilities[1]["B"], 1 / 3)


if __name__ == "__main__":
    unittest.main()
