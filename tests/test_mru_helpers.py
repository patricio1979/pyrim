
"""Regression tests for PyRIM MRU helper functions."""

import unittest

from pyrim.core.mru import (
    round_up,
    assign_accent,
    count_mru_containers,
)


class TestMRUHelpers(unittest.TestCase):
    """Verify MRU helpers before module migration."""

    def test_round_up(self):
        """Preserve rounding to the nearest multiple."""
        self.assertEqual(round_up(2.4, 1), 2)
        self.assertEqual(round_up(2.5, 1), 3)
        self.assertEqual(round_up(2.6, 1), 3)

    def test_round_up_fractional_multiple(self):
        """Preserve rounding with fractional multiples."""
        self.assertAlmostEqual(round_up(0.26, 0.25), 0.25)
        self.assertAlmostEqual(round_up(0.38, 0.25), 0.5)

    def test_simple_accent_patterns(self):
        """Preserve predefined accent patterns."""
        self.assertEqual(assign_accent(3), [3])
        self.assertEqual(assign_accent(4), [2, 2])
        self.assertEqual(assign_accent(6), [3, 3])

    def test_irregular_accent_patterns(self):
        """Preserve irregular metric groupings."""
        self.assertEqual(assign_accent(5), [3, 2])
        self.assertEqual(assign_accent(7), [3, 2, 2])
        self.assertEqual(assign_accent(10), [3, 2, 2, 3])

    def test_count_accent_containers(self):
        """Count containers across measures."""
        durations = [1.0, 0.75]
        patterns = [
            [0.5, 0.5],
            [0.375, 0.375],
        ]

        self.assertEqual(
            count_mru_containers(durations, patterns),
            4,
        )

    def test_count_without_accent_patterns(self):
        """Use one container for measures lacking accent patterns."""
        durations = [1.0, 0.5, 0.0]
        patterns = [[], [], []]

        self.assertEqual(
            count_mru_containers(durations, patterns),
            2,
        )


if __name__ == "__main__":
    unittest.main()
