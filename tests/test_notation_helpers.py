
"""Regression tests for PyRIM notation helper functions."""

import unittest

from pyrim.core.notation import (
    group_by_third_then_first,
    word_in_rules,
)


class TestNotationHelpers(unittest.TestCase):
    """Verify notation helpers before module migration."""

    def test_grouping_by_third_field(self):
        """Group first-field values by sorted third-field keys."""
        data = [
            ["note3", "unused", 2],
            ["note1", "unused", 0],
            ["note2", "unused", 2],
            ["note4", "unused", 1],
        ]

        self.assertEqual(
            group_by_third_then_first(data),
            [
                ["note1"],
                ["note4"],
                ["note3", "note2"],
            ],
        )

    def test_empty_grouping(self):
        """Return an empty list when no records are provided."""
        self.assertEqual(
            group_by_third_then_first([]),
            [],
        )

    def test_complete_word_matching(self):
        """Recognize complete words in notation rules."""
        self.assertIsNotNone(
            word_in_rules("piano", "forte piano mezzo")
        )

    def test_partial_word_rejected(self):
        """Reject terms occurring only inside longer words."""
        self.assertIsNone(
            word_in_rules("forte", "fortissimo")
        )

    def test_regex_characters_escaped(self):
        """Treat special regex characters as literal text."""
        self.assertIsNotNone(
            word_in_rules("p.f", "p.f")
        )


if __name__ == "__main__":
    unittest.main()
