
"""Regression tests for PyRIM entropy calculations."""

import unittest

from pyrim.indicators.entropy import entropies_normalized

class TestEntropy(unittest.TestCase):
    """Verify entropy calculations before module migration."""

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
        """Verify progressive information and entropy averages."""
        data = (
            [{"A": 1.0}, {"A": 0.5, "B": 0.5}],
            [{"A": 1}, {"A": 1, "B": 1}],
            [{"A": 1}, {"B": 1}],
        )

        result = entropies_normalized(data)

        self.assertAlmostEqual(result[0], 1.0)
        self.assertAlmostEqual(result[1], 1.0)
        self.assertEqual(result[2], 0.0)
        self.assertAlmostEqual(result[3], 2.0)


if __name__ == "__main__":
    unittest.main()
