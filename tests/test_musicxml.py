
"""Regression tests for PyRIM MusicXML extraction."""

import unittest
import xml.etree.ElementTree as ET

from pyrim.core.musicxml import gatherElts

class TestMusicXML(unittest.TestCase):
    """Verify the existing MusicXML extraction contract."""

    def setUp(self):
        """Prepare notation and tempo definitions."""
        self.rhythm = {
            "whole": 1.0,
            "half": 0.5,
            "quarter": 0.25,
            "eighth": 0.125,
        }

        self.characters = {}

        self.tempo = {
            "agogic": [],
            "modifiers": [],
            "tempo1": [],
            "tempo2": [],
            "tempo3": [],
        }

    def make_score(self):
        """Create a minimal two-measure MusicXML score."""
        return ET.fromstring("""
            <score-partwise version="4.0">
                <work>
                    <work-title>Test Work</work-title>
                </work>

                <part-list>
                    <score-part id="P1">
                        <part-name>Piano</part-name>
                        <score-instrument id="I1">
                            <instrument-name>Piano</instrument-name>
                        </score-instrument>
                    </score-part>
                </part-list>

                <part id="P1">
                    <measure number="1">
                        <attributes>
                            <divisions>4</divisions>
                            <staves>1</staves>
                        </attributes>

                        <direction>
                            <direction-type>
                                <metronome>
                                    <beat-unit>quarter</beat-unit>
                                    <per-minute>100</per-minute>
                                </metronome>
                            </direction-type>
                            <sound tempo="80"/>
                        </direction>
                    </measure>

                    <measure number="2">
                        <sound tempo="90"/>
                    </measure>
                </part>
            </score-partwise>
        """)

    def extract(self, score, instrument="Piano"):
        """Run the original extraction function."""
        return gatherElts(
            score,
            "test.xml",
            instrument,
            self.rhythm,
            60,
            self.characters,
            self.tempo,
        )

    def test_output_structure(self):
        """Return the nine expected data elements."""
        result = self.extract(self.make_score())

        self.assertEqual(len(result), 9)
        self.assertEqual(result[0], "TestWork")
        self.assertEqual(result[1], 1)
        self.assertEqual(result[6], [0, 1])
        self.assertEqual(result[7], "Piano")

    def test_divisions_and_attributes(self):
        """Preserve division conversion and measure indices."""
        result = self.extract(self.make_score())

        self.assertAlmostEqual(result[4], 0.0625)
        self.assertEqual(len(result[2]), 1)
        self.assertEqual(result[2][0][1], 0)

    def test_tempo_precedence(self):
        """Prefer metronome marks over sound tempo."""
        result = self.extract(self.make_score())

        metro_list = result[3]

        self.assertEqual(len(metro_list), 2)
        self.assertEqual(metro_list[0], [0, [0.25, 100.0]])
        self.assertEqual(metro_list[1], [1, [0.25, 90.0]])

    def test_missing_score_parts(self):
        """Reject a score without part definitions."""
        score = ET.fromstring(
            "<score-partwise><part-list/></score-partwise>"
        )

        with self.assertRaises(ValueError):
            self.extract(score)


    def test_default_tempo_persistence(self):
        """Preserve the default tempo when no tempo marks exist."""
        score = self.make_score()

        # Remove the metronome and sound indications.
        for measure in score.findall("part/measure"):
            for direction in measure.findall("direction"):
                measure.remove(direction)

            for sound in measure.findall("sound"):
                measure.remove(sound)

        result = self.extract(score)
        metro_list = result[3]

        self.assertEqual(
            metro_list,
            [
                [0, [0.25, 60]],
                [1, [0.25, 60]],
            ],
        )


    def test_metric_equivalence(self):
        """Preserve the current metric-equivalence calculation."""
        score = self.make_score()

        # Retrieve the second measure.
        second_measure = score.findall("part/measure")[1]

        # Add a metric equivalence: quarter note = eighth note.
        direction = ET.SubElement(second_measure, "direction")
        direction_type = ET.SubElement(
            direction, "direction-type"
        )
        metronome = ET.SubElement(
            direction_type, "metronome"
        )

        ET.SubElement(
            metronome, "beat-unit"
        ).text = "quarter"

        ET.SubElement(
            metronome, "beat-unit"
        ).text = "eighth"

        result = self.extract(score)
        metro_list = result[3]

        # The first measure establishes quarter = 100 BPM.
        self.assertEqual(
            metro_list[0],
            [0, [0.25, 100.0]]
        )

        # The equivalence changes the metronomic unit.
        self.assertEqual(
            metro_list[1],
            [1, [0.125, 100.0]]
        )


    def test_rubato_tempo_variation(self):
        """Verify rubato with a controlled random variation."""
        from unittest.mock import patch

        score = self.make_score()

        # Define a rubato variation range of 10%.
        self.tempo["agogic"] = ["rubato", 0.1]

        # Retrieve the second measure.
        second_measure = score.findall("part/measure")[1]

        # Add the rubato indication.
        direction = ET.SubElement(
            second_measure, "direction"
        )
        direction_type = ET.SubElement(
            direction, "direction-type"
        )
        ET.SubElement(
            direction_type, "words"
        ).text = "rubato"

        # Force a reproducible positive variation of 10%.
        with patch(
            "pyrim.core.musicxml.random.uniform",
            return_value=0.1
        ) as mocked_random:
            result = self.extract(score)

        metro_list = result[3]

        # The first measure establishes quarter = 100 BPM.
        self.assertEqual(
            metro_list[0],
            [0, [0.25, 100.0]]
        )

        # Rubato increases the current tempo by 10%.
        self.assertEqual(metro_list[1][0], 1)
        self.assertEqual(metro_list[1][1][0], 0.25)
        self.assertAlmostEqual(
            metro_list[1][1][1],
            110.0
        )

        # Confirm that the random generator was called once.
        mocked_random.assert_called_once_with(-0.1, 0.1)


    def test_restore_first_tempo(self):
        """Restore the first stored tempo after a tempo change."""
        score = self.make_score()

        # Recognize "tempo primo" as a reference to the first tempo.
        self.tempo["tempo1"] = ["tempo primo"]

        # Add a third measure with a tempo restoration indication.
        part = score.find("part")
        third_measure = ET.SubElement(
            part, "measure", number="3"
        )

        direction = ET.SubElement(third_measure, "direction")
        direction_type = ET.SubElement(
            direction, "direction-type"
        )
        ET.SubElement(
            direction_type, "words"
        ).text = "Tempo primo"

        result = self.extract(score)
        metro_list = result[3]

        # First measure: explicit metronome mark.
        self.assertEqual(
            metro_list[0],
            [0, [0.25, 100.0]]
        )

        # Second measure: sound tempo changes to 90 BPM.
        self.assertEqual(
            metro_list[1],
            [1, [0.25, 90.0]]
        )

        # Third measure: restore the first stored tempo.
        self.assertEqual(
            metro_list[2],
            [2, [0.25, 100.0]]
        )


if __name__ == "__main__":
    unittest.main()
