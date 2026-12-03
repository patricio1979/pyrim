
"""Regression tests for PyRIM notation extraction."""

import io
import unittest
import xml.etree.ElementTree as ET

from pyrim.core.notation import organize

class TestNotation(unittest.TestCase):
    """Verify the existing notation extraction contract."""

    def setUp(self):
        """Prepare a minimal MusicXML score."""
        self.part = ET.fromstring("""
            <part id="P1">
                <measure number="1">
                    <attributes>
                        <divisions>1</divisions>
                        <clef>
                            <sign>G</sign>
                            <line>2</line>
                        </clef>
                    </attributes>
                    <note>
                        <pitch>
                            <step>C</step>
                            <octave>4</octave>
                        </pitch>
                        <duration>1</duration>
                        <voice>1</voice>
                        <type>quarter</type>
                    </note>
                </measure>
            </part>
        """)

        self.rhythm = {
            "whole": 1.0,
            "half": 0.5,
            "quarter": 0.25,
            "eighth": 0.125,
        }

    def extract(self):
        """Run the original notation extraction function."""
        return organize(
            self.part,
            1,
            io.StringIO(""),
            io.StringIO(""),
            io.StringIO(""),
            io.StringIO(""),
            "mf",
            0.25,
            [0],
            0.25,
            self.rhythm,
        )

    def test_output_contract(self):
        """Preserve all 21 output elements and their labels."""
        result = self.extract()

        self.assertEqual(len(result), 21)

        expected_labels = [
            "rhythmPond",
            "pitchPond",
            "rhythmIntPond",
            "pitchIntPond",
            "accidentalPond",
            "dynamicPond",
            "clefPond",
            "restPond",
            "dotPond",
            "tiePond",
            "slurPond",
            "wedgePond",
            "agogExpressPond",
            "articPond",
            "ornamentPond",
            "barlinePond",
            "repetitionPond",
            "octavePond",
            "fermataPond",
        ]

        self.assertEqual(
            [item[0] for item in result[:19]],
            expected_labels,
        )

        # The final two elements are not labeled classes.
        self.assertIsInstance(result[19], list)
        self.assertIsInstance(result[20], list)

    def test_basic_rhythm_and_pitch(self):
        """Preserve the duration and pitch of a quarter-note C4."""
        result = self.extract()

        rhythm_events = result[0][1][0][0]
        pitch_events = result[1][1][0][0]

        self.assertEqual(
            rhythm_events,
            [["1", 0.25, 0]],
        )

        # PyRIM uses 12 * octave + pitch class.
        self.assertEqual(
            pitch_events,
            [["1", 48, 0]],
        )

        self.assertEqual(result[20], [0.25])


    def test_dotted_note(self):
        """Preserve rhythmic duration and dot notation."""
        note = self.part.find("measure/note")

        # Change the quarter note into a dotted eighth note.
        note.find("type").text = "eighth"
        ET.SubElement(note, "dot")

        result = self.extract()

        rhythm_events = result[0][1][0][0]
        dot_events = result[8][1][0][0]

        # A dotted eighth note has duration 1/8 * 1.5.
        self.assertEqual(
            rhythm_events,
            [["1", 0.1875, 0]],
        )

        # Record the presence of the augmentation dot.
        self.assertEqual(
            dot_events,
            [["1", 1, 0]],
        )

        # The measure duration must reflect the dotted note.
        self.assertEqual(
            result[20],
            [0.1875],
        )


    def test_triplet_duration(self):
        """Preserve the rhythmic duration of an eighth-note triplet."""
        note = self.part.find("measure/note")

        # Change the quarter note into an eighth note.
        note.find("type").text = "eighth"

        # Three eighth notes occupy the duration of two.
        time_modification = ET.SubElement(
            note, "time-modification"
        )

        ET.SubElement(
            time_modification, "actual-notes"
        ).text = "3"

        ET.SubElement(
            time_modification, "normal-notes"
        ).text = "2"

        result = self.extract()

        rhythm_events = result[0][1][0][0]
        measure_durations = result[20]

        # Expected duration: (1/8) * (2/3) = 1/12.
        expected_duration = 1 / 12

        self.assertEqual(len(rhythm_events), 1)
        self.assertEqual(rhythm_events[0][0], "1")
        self.assertAlmostEqual(
            rhythm_events[0][1],
            expected_duration,
        )
        self.assertEqual(rhythm_events[0][2], 0)

        self.assertEqual(len(measure_durations), 1)
        self.assertAlmostEqual(
            measure_durations[0],
            expected_duration,
        )


    def test_quarter_rest(self):
        """Preserve the rhythmic duration and rest indication."""
        note = self.part.find("measure/note")

        # Replace the pitched note with a quarter rest.
        pitch = note.find("pitch")
        note.remove(pitch)
        ET.SubElement(note, "rest")

        result = self.extract()

        rhythm_events = result[0][1][0][0]
        rest_events = result[7][1][0][0]
        pitch_events = result[1][1][0][0]

        # The rest retains its quarter-note duration.
        self.assertEqual(
            rhythm_events,
            [["1", 0.25, 0]],
        )

        # The rest is marked explicitly.
        self.assertEqual(
            rest_events,
            [["1", 1, 0]],
        )

        # A rest does not generate a pitched event.
        self.assertEqual(pitch_events, [])

        # Its duration contributes to the measure total.
        self.assertEqual(result[20], [0.25])


    def test_missing_voice_measure_records(self):
        """Insert measure-duration records for voices without events."""
        result = self.extract()

        rhythm_data = result[0][1]

        # One staff containing four voices.
        self.assertEqual(len(rhythm_data), 1)
        self.assertEqual(len(rhythm_data[0]), 4)

        # Voice 1 contains the original quarter note.
        self.assertEqual(
            rhythm_data[0][0],
            [["1", 0.25, 0]],
        )

        # Voices 2, 3, and 4 contain no original events.
        # PyRIM inserts one complementary record per missing measure.
        for voice_idx in range(1, 4):
            self.assertEqual(
                rhythm_data[0][voice_idx],
                [["add", 0.25, 0]],
            )


    def test_rhythmic_intervals(self):
        """Preserve signed differences between consecutive note durations."""
        measure = self.part.find("measure")

        # Add a second note: an eighth-note D4.
        second_note = ET.SubElement(measure, "note")

        pitch = ET.SubElement(second_note, "pitch")
        ET.SubElement(pitch, "step").text = "D"
        ET.SubElement(pitch, "octave").text = "4"

        ET.SubElement(second_note, "duration").text = "0.5"
        ET.SubElement(second_note, "voice").text = "1"
        ET.SubElement(second_note, "type").text = "eighth"

        result = self.extract()

        rhythm_events = result[0][1][0][0]
        rhythmic_intervals = result[2][1][0][0]

        # Both notes must retain their rhythmic durations.
        self.assertEqual(
            rhythm_events,
            [
                ["1", 0.25, 0],
                ["2", 0.125, 0],
            ],
        )

        # The difference is previous duration minus current duration.
        self.assertEqual(
            rhythmic_intervals,
            [["2", 0.125, 0]],
        )

        # Both durations contribute to the measure total.
        self.assertEqual(
            result[20],
            [0.375],
        )


    def test_melodic_intervals(self):
        """Preserve melodic intervals between consecutive pitches."""
        measure = self.part.find("measure")

        # Add a second note: E4.
        second_note = ET.SubElement(measure, "note")

        pitch = ET.SubElement(second_note, "pitch")
        ET.SubElement(pitch, "step").text = "E"
        ET.SubElement(pitch, "octave").text = "4"

        ET.SubElement(second_note, "duration").text = "1"
        ET.SubElement(second_note, "voice").text = "1"
        ET.SubElement(second_note, "type").text = "quarter"

        result = self.extract()

        pitch_events = result[1][1][0][0]
        melodic_intervals = result[3][1][0][0]

        # PyRIM represents C4 as 48 and E4 as 52.
        self.assertEqual(
            pitch_events,
            [
                ["1", 48, 0],
                ["2", 52, 0],
            ],
        )

        # The first note has no previous pitch.
        # The second note is four semitones above the first.
        self.assertEqual(
            melodic_intervals,
            [
                ["1", "none", 0],
                ["2", 4, 0],
            ],
        )


if __name__ == "__main__":
    unittest.main()
