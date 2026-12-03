
"""Regression tests for PyRIM's Fifths indicator."""

import unittest
import xml.etree.ElementTree as ET

from pyrim.indicators.fifths import histoFifths

class TestFifths(unittest.TestCase):
    """Verify the existing key-signature indicator."""

    @staticmethod
    def make_key(fifths, measure_index):
        """Create a MusicXML attributes element with a key signature."""
        xml = ET.fromstring(
            f"<attributes><key><fifths>{fifths}</fifths></key></attributes>"
        )
        return [xml, measure_index]

    def test_empty_score(self):
        """Return zero when the score contains no measures."""
        self.assertEqual(histoFifths([], []), [0.0])

    def test_default_key(self):
        """Use zero accidentals when no key is declared."""
        self.assertEqual(histoFifths([], [0, 1, 2]), [0.0])

    def test_constant_key(self):
        """Preserve an unchanged key signature across measures."""
        attributes = [self.make_key(3, 0)]

        self.assertEqual(
            histoFifths(attributes, [0, 1, 2, 3]),
            [3.0]
        )

    def test_key_change(self):
        """Calculate the mean after a key-signature change."""
        attributes = [
            self.make_key(2, 0),
            self.make_key(-4, 2),
        ]

        self.assertEqual(
            histoFifths(attributes, [0, 1, 2, 3]),
            [3.0]
        )

    def test_delayed_key(self):
        """Use the default key until the first declaration."""
        attributes = [self.make_key(-3, 1)]

        self.assertEqual(
            histoFifths(attributes, [0, 1, 2]),
            [2.0]
        )


if __name__ == "__main__":
    unittest.main()
