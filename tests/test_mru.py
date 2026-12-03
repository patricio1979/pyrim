
"""Regression tests for PyRIM's main MRU calculation."""

import unittest
import xml.etree.ElementTree as ET

from pyrim.core.mru import mru

class TestMRU(unittest.TestCase):
    """Verify the existing MRU calculation contract."""

    def setUp(self):
        """Prepare a minimal score with one 4/4 measure."""
        self.part = ET.fromstring("""
            <part id="P1">
                <measure number="1">
                    <attributes>
                        <time>
                            <beats>4</beats>
                            <beat-type>4</beat-type>
                        </time>
                    </attributes>
                </measure>
            </part>
        """)

        self.durations = [1.0]

        self.metro_list = [
            [0, [0.25, 60.0]]
        ]

        self.rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.25, 0],
                    ["3", 0.25, 0],
                    ["4", 0.25, 0],
                ]
            ]
        ]

        self.accents = [[]]

    def test_measure_level_duration_and_contract(self):
        """Preserve MRU output structure and temporal values."""
        result = mru(
            self.durations,
            self.part,
            self.metro_list,
            2,
            self.rhythm,
            self.accents,
        )

        # The main MRU function returns six elements.
        self.assertEqual(len(result), 6)

        total_duration = result[0]
        mru_count = result[1]
        average_duration = result[2]
        time_signatures = result[3]
        assigned_rhythm = result[4]
        accent_patterns = result[5]

        # Four quarter notes at 60 BPM last four seconds.
        self.assertAlmostEqual(total_duration, 4000.0)

        # Measure-level tactus produces one MRU.
        self.assertEqual(mru_count, 1)
        self.assertAlmostEqual(average_duration, 4000.0)

        # Preserve the MusicXML time signature.
        self.assertEqual(time_signatures, [[4, 4]])

        # All events belong to the same MRU container.
        self.assertEqual(
            [event[3] for event in assigned_rhythm[0][0]],
            [0, 0, 0, 0],
        )

        # The default accent pattern for 4/4 is 2 + 2.
        self.assertEqual(accent_patterns, [[0.5, 0.5]])

        # Verify that the metronome record was extended in place.
        self.assertEqual(
            self.metro_list[0][2],
            [0.25, 1000.0],
        )


    def test_pulse_level_duration_and_count(self):
        """Preserve MRU counts and durations at pulse-level tactus."""
        result = mru(
            self.durations,
            self.part,
            self.metro_list,
            0,
            self.rhythm,
            self.accents,
        )

        total_duration = result[0]
        mru_count = result[1]
        average_duration = result[2]
        time_signatures = result[3]
        assigned_rhythm = result[4]

        # Four quarter notes at 60 BPM last four seconds.
        self.assertAlmostEqual(total_duration, 4000.0)

        # Pulse-level tactus produces four MRU containers.
        self.assertEqual(mru_count, 4)
        self.assertAlmostEqual(average_duration, 1000.0)

        # Preserve the active 4/4 time signature.
        self.assertEqual(time_signatures, [[4, 4]])

        # Each quarter note begins in a different MRU.
        self.assertEqual(
            [event[3] for event in assigned_rhythm[0][0]],
            [0, 1, 2, 3],
        )


    def test_accent_level_duration_and_count(self):
        """Preserve MRU counts and durations at accent-level tactus."""
        result = mru(
            self.durations,
            self.part,
            self.metro_list,
            1,
            self.rhythm,
            self.accents,
        )

        total_duration = result[0]
        mru_count = result[1]
        average_duration = result[2]
        time_signatures = result[3]
        assigned_rhythm = result[4]
        accent_patterns = result[5]

        # Four quarter notes at 60 BPM last four seconds.
        self.assertAlmostEqual(total_duration, 4000.0)

        # The 4/4 accent pattern contains two MRU containers.
        self.assertEqual(mru_count, 2)
        self.assertAlmostEqual(average_duration, 2000.0)

        # Preserve the active time signature and accent pattern.
        self.assertEqual(time_signatures, [[4, 4]])
        self.assertEqual(accent_patterns, [[0.5, 0.5]])

        # Two consecutive quarter notes share each accent container.
        self.assertEqual(
            [event[3] for event in assigned_rhythm[0][0]],
            [0, 0, 1, 1],
        )


    def test_additive_time_signature(self):
        """Preserve additive time signatures and accent groupings."""
        # Replace the conventional 4/4 signature with 3+2+2/8.
        time_element = self.part.find("measure/attributes/time")
        time_element.find("beats").text = "3+2+2"
        time_element.find("beat-type").text = "8"

        # Seven eighth notes occupy 7/8 of a whole note.
        durations = [0.875]

        # Use a compatible metronome indication.
        metro_list = [[0, [0.25, 60.0]]]

        # Provide seven eighth-note events.
        rhythm = [
            [
                [
                    [str(i + 1), 0.125, 0]
                    for i in range(7)
                ]
            ]
        ]

        accents = [[]]

        result = mru(
            durations,
            self.part,
            metro_list,
            1,
            rhythm,
            accents,
        )

        # The additive numerator is stored as its total.
        self.assertEqual(result[3], [[7, 8]])

        # Preserve the three additive accent groups.
        self.assertEqual(
            result[5],
            [[0.375, 0.25, 0.25]],
        )

        # Three accent groups produce three MRU containers.
        self.assertEqual(result[1], 3)

        # Each group contains 3, 2, and 2 eighth notes.
        self.assertEqual(
            [event[3] for event in result[4][0][0]],
            [0, 0, 0, 1, 1, 2, 2],
        )

        # At quarter = 60, seven eighth notes last 3500 ms.
        self.assertAlmostEqual(result[0], 3500.0)
        self.assertAlmostEqual(result[2], 3500.0 / 3)


    def test_missing_initial_time_signature(self):
        """Reject scores without an initial time signature."""
        # Remove the time signature from the first measure.
        attributes = self.part.find("measure/attributes")
        time_element = attributes.find("time")
        attributes.remove(time_element)

        # Preserve the original input structures.
        original_rhythm = [
            event.copy()
            for event in self.rhythm[0][0]
        ]

        original_metro = [
            [item[0], item[1].copy()]
            for item in self.metro_list
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Time signature missing before measure 1"
        ):
            mru(
                self.durations,
                self.part,
                self.metro_list,
                2,
                self.rhythm,
                self.accents,
            )

        # The exception occurs before MRU assignment and
        # metronome conversion.
        self.assertEqual(
            self.rhythm[0][0],
            original_rhythm,
        )

        self.assertEqual(
            self.metro_list,
            original_metro,
        )


if __name__ == "__main__":
    unittest.main()
