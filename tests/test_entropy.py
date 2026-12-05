
"""Regression tests for PyRIM entropy calculations."""

import unittest

from pyrim.indicators.entropy import entropies_normalized

class TestEntropy(unittest.TestCase):
    """Verify progressive information, entropy and KL divergence."""

    def test_empty_input(self):
        """Return four zeros when no MRUs are available."""
        data = ([], [], [])

        result = entropies_normalized(data)

        self.assertEqual(result, (0.0, 0.0, 0.0, 0.0))

    def test_single_certain_event(self):
        """Return zero information and entropy for certainty."""
        data = (
            [{"A": 1.0}],
            [{"A": 1}],
            [{"A": 1}],
        )

        result = entropies_normalized(data)

        self.assertEqual(result, (0.0, 0.0, 0.0, 0.0))

    def test_two_mrus(self):
        """Verify accumulated information, entropy and KL divergence."""
        data = (
            [{"A": 1.0}, {"A": 0.5, "B": 0.5}],
            [{"A": 1}, {"A": 1, "B": 1}],
            [{"A": 1}, {"B": 1}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[0], 1.0)
        self.assertAlmostEqual(result[1], 1.0)
        self.assertAlmostEqual(result[2], 1.0)
        self.assertAlmostEqual(result[3], 3.0)


    def test_kl_identical_distributions(self):
        """Return zero KL when the cumulative distribution is unchanged."""
        data = (
            [{"A": 1.0}, {"A": 1.0}],
            [{"A": 1}, {"A": 2}],
            [{"A": 1}, {"A": 1}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[2], 0.0)
        self.assertAlmostEqual(result[3], 0.0)

    def test_kl_new_notation_value(self):
        """Calculate finite KL when a new notation value appears."""
        data = (
            [{"A": 1.0}, {"A": 0.8, "B": 0.2}],
            [{"A": 4}, {"A": 4, "B": 1}],
            [{"A": 4}, {"B": 1}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[2], 0.3219280948873623)

        self.assertAlmostEqual(
            result[3],
            result[0] + result[1] + result[2]
        )

    def test_kl_greater_than_one(self):
        """Verify that progressive KL can exceed one bit."""
        data = (
            [{"A": 1.0}, {"A": 0.125, "B": 0.875}],
            [{"A": 1}, {"A": 1, "B": 7}],
            [{"A": 1}, {"B": 7}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[2], 3.0)

        self.assertAlmostEqual(
            result[3],
            result[0] + result[1] + result[2]
        )

    def test_kl_empty_mrus(self):
        """Handle empty initial and intermediate MRUs without smoothing."""
        data = (
            [{}, {"A": 1.0}, {"A": 1.0},
             {"A": 0.5, "B": 0.5}],
            [{}, {"A": 1}, {"A": 1},
             {"A": 1, "B": 1}],
            [{}, {"A": 1}, {}, {"B": 1}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[2], 1.0)
        self.assertAlmostEqual(result[3], 3.0)

if __name__ == "__main__":
    unittest.main()
