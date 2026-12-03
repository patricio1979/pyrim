
"""Regression tests for PyRIM MusicXML helper functions."""

import unittest
import xml.etree.ElementTree as ET

from pyrim.core.musicxml import (
    build_measure_patterns,
    get_tempo_dict,
    get_sound_tempo,
)


class TestMusicXMLHelpers(unittest.TestCase):
    """Verify helper behavior before MusicXML module migration."""

    def test_accent_persistence(self):
        """Carry accent patterns forward until a new indication."""
        accents = [
            (3, [1, 0, 0]),
            (1, [1, 0]),
        ]

        result = build_measure_patterns(accents, 5)

        self.assertEqual(
            result,
            [
                [],
                [1, 0],
                [1, 0],
                [1, 0, 0],
                [1, 0, 0],
            ],
        )

    def test_no_accents(self):
        """Return empty patterns when no accents are declared."""
        self.assertEqual(
            build_measure_patterns([], 3),
            [[], [], []],
        )

    def test_tempo_dictionary(self):
        """Normalize tempo terms while retaining their values."""
        items = [
            "Allegro", 120,
            "ANDANTE", 76,
            "Largo", 50,
        ]

        self.assertEqual(
            get_tempo_dict(items),
            {
                "allegro": 120,
                "andante": 76,
                "largo": 50,
            },
        )

    def test_sound_tempo(self):
        """Return the last valid sound tempo."""
        measure = ET.fromstring("""
            <measure>
                <sound tempo="80"/>
                <direction>
                    <sound tempo="120"/>
                </direction>
                <sound tempo="invalid"/>
                <sound tempo="-30"/>
            </measure>
        """)

        self.assertEqual(
            get_sound_tempo(measure),
            120.0,
        )

    def test_invalid_sound_tempos(self):
        """Ignore invalid, non-finite, and non-positive tempos."""
        measure = ET.fromstring("""
            <measure>
                <sound tempo="0"/>
                <sound tempo="nan"/>
                <sound tempo="inf"/>
                <sound tempo="-10"/>
            </measure>
        """)

        self.assertIsNone(get_sound_tempo(measure))

    def test_missing_sound_tempo(self):
        """Return None when the measure has no tempo indication."""
        measure = ET.fromstring("<measure/>")

        self.assertIsNone(get_sound_tempo(measure))


if __name__ == "__main__":
    unittest.main()
