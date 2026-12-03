
"""Regression tests for PyRIM MRU assignment."""

import unittest

from pyrim.core.mru import assign_mru

class TestMRUAssignment(unittest.TestCase):
    """Verify MRU assignment before module migration."""

    def test_measure_level_tactus(self):
        """Assign one MRU container per measure."""
        rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.75, 0],
                    ["3", 1.0, 1],
                ]
            ]
        ]

        time_signatures = [
            [4, 4],
            [4, 4],
        ]

        durations = [1.0, 1.0]

        accent_patterns = [
            [0.5, 0.5],
            [0.5, 0.5],
        ]

        result = assign_mru(
            rhythm,
            time_signatures,
            durations,
            2,
            accent_patterns,
        )

        expected = [
            [
                [
                    ["1", 0.25, 0, 0],
                    ["2", 0.75, 0, 0],
                    ["3", 1.0, 1, 1],
                ]
            ]
        ]

        # Verify the assigned global MRU indices.
        self.assertEqual(result, expected)

        # Verify that the original data was modified in place.
        self.assertIs(result, rhythm)
        self.assertEqual(rhythm, expected)


    def test_pulse_level_tactus(self):
        """Assign global MRU indices at the pulse level."""
        rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.25, 0],
                    ["3", 0.5, 0],
                    ["4", 0.25, 1],
                    ["5", 0.75, 1],
                ]
            ]
        ]

        time_signatures = [
            [4, 4],
            [4, 4],
        ]

        durations = [1.0, 1.0]

        accent_patterns = [
            [0.5, 0.5],
            [0.5, 0.5],
        ]

        result = assign_mru(
            rhythm,
            time_signatures,
            durations,
            0,
            accent_patterns,
        )

        expected = [
            [
                [
                    ["1", 0.25, 0, 0],
                    ["2", 0.25, 0, 1],
                    ["3", 0.5, 0, 2],
                    ["4", 0.25, 1, 4],
                    ["5", 0.75, 1, 5],
                ]
            ]
        ]

        self.assertEqual(result, expected)
        self.assertIs(result, rhythm)


    def test_accent_level_tactus(self):
        """Assign global MRU indices using accent patterns."""
        rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.25, 0],
                    ["3", 0.25, 0],
                    ["4", 0.25, 0],
                    ["5", 0.5, 1],
                    ["6", 0.5, 1],
                ]
            ]
        ]

        time_signatures = [
            [4, 4],
            [4, 4],
        ]

        durations = [1.0, 1.0]

        accent_patterns = [
            [0.5, 0.5],
            [0.5, 0.5],
        ]

        result = assign_mru(
            rhythm,
            time_signatures,
            durations,
            1,
            accent_patterns,
        )

        expected = [
            [
                [
                    ["1", 0.25, 0, 0],
                    ["2", 0.25, 0, 0],
                    ["3", 0.25, 0, 1],
                    ["4", 0.25, 0, 1],
                    ["5", 0.5, 1, 2],
                    ["6", 0.5, 1, 3],
                ]
            ]
        ]

        self.assertEqual(result, expected)
        self.assertIs(result, rhythm)


    def test_grace_note_inherits_next_mru(self):
        """Assign a grace note to the next sounding note's MRU."""
        rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.25, 0],
                    ["3", 0.0, 0],
                    ["4", 0.5, 0],
                ]
            ]
        ]

        time_signatures = [[4, 4]]
        durations = [1.0]
        accent_patterns = [[0.5, 0.5]]

        result = assign_mru(
            rhythm,
            time_signatures,
            durations,
            0,
            accent_patterns,
        )

        expected = [
            [
                [
                    ["1", 0.25, 0, 0],
                    ["2", 0.25, 0, 1],
                    ["3", 0.0, 0, 2],
                    ["4", 0.5, 0, 2],
                ]
            ]
        ]

        self.assertEqual(result, expected)

        # The grace note inherits the following note's MRU.
        grace_note = result[0][0][2]
        following_note = result[0][0][3]

        self.assertEqual(
            grace_note[3],
            following_note[3],
        )

        # The original rhythmic data is modified in place.
        self.assertIs(result, rhythm)


    def test_grace_note_inherits_previous_mru(self):
        """Assign a final grace note to the preceding sounding note's MRU."""
        rhythm = [
            [
                [
                    ["1", 0.25, 0],
                    ["2", 0.25, 0],
                    ["3", 0.5, 0],
                    ["4", 0.0, 0],
                ]
            ]
        ]

        time_signatures = [[4, 4]]
        durations = [1.0]
        accent_patterns = [[0.5, 0.5]]

        result = assign_mru(
            rhythm,
            time_signatures,
            durations,
            0,
            accent_patterns,
        )

        expected = [
            [
                [
                    ["1", 0.25, 0, 0],
                    ["2", 0.25, 0, 1],
                    ["3", 0.5, 0, 2],
                    ["4", 0.0, 0, 2],
                ]
            ]
        ]

        self.assertEqual(result, expected)

        # The final grace note inherits the previous note's MRU.
        preceding_note = result[0][0][2]
        grace_note = result[0][0][3]

        self.assertEqual(
            grace_note[3],
            preceding_note[3],
        )

        # Confirm that the original structure was modified in place.
        self.assertIs(result, rhythm)


if __name__ == "__main__":
    unittest.main()
