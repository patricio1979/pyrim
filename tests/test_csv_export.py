
"""Regression tests for PyRIM CSV export."""

import csv
import tempfile
import unittest
from pathlib import Path

from pyrim.io.csv_export import save_results_to_csv


class TestCSVExport(unittest.TestCase):
    """Verify the existing bilingual CSV export behavior."""

    def setUp(self):
        """Prepare a reproducible musical-score result."""
        self.results = [
            [
                "score.xml",
                12.12345,
                24.56789,
                2.34567,
                6.78912,
                3.45678,
                "Test Score",
                1,
                0.123456,
                2,
            ]
        ]

    def export_csv(self, language):
        """Export results to a temporary file and return CSV rows."""
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "test_results.csv"

            info = [
                language,
                "Piano",
                "/test/corpus",
                1,
                str(output_path),
                [0.123456, 0.234567, 0.345678, 0.456789, 0.567891],
                0.82234,
                "pyRIM v0.09 beta_open",
                1,
                2,
            ]

            save_results_to_csv(info, self.results)

            with output_path.open(
                "r", encoding="utf-8", newline=""
            ) as file:
                return list(csv.reader(file))

    def test_english_headers(self):
        """Verify the nine English result columns."""
        rows = self.export_csv("en")

        expected = [
            "File name",
            "Title",
            "MRU",
            "Ink Amount",
            "Fifths",
            "Bits per MRU",
            "Free Energy",
            "Difficulty Levels",
            "Z-Score",
        ]

        self.assertIn(expected, rows)

    def test_spanish_headers(self):
        """Verify the nine Spanish result columns."""
        rows = self.export_csv("es")

        expected = [
            "Nombre del archivo",
            "Título",
            "ULM",
            "Cantidad de Tinta",
            "Quintas",
            "Bits por ULM",
            "Energía Libre",
            "Niveles de dificultad",
            "Z-Score",
        ]

        self.assertIn(expected, rows)

    def test_metadata_and_precision(self):
        """Verify corpus metadata and numerical formatting."""
        rows = self.export_csv("en")

        self.assertIn(["RIM Metadata"], rows)
        self.assertIn(["PCA Metadata"], rows)
        self.assertIn(["Corpus folder", "/test/corpus"], rows)
        self.assertIn(["Instrument", "Piano"], rows)
        self.assertIn(["Tactus level", "2"], rows)

        self.assertIn(["Files processed", "1/3"], rows)
        self.assertFalse(
            any(row and row[0] == "Files not processed" for row in rows)
        )

        spanish_rows = self.export_csv("es")

        self.assertIn(["Archivos procesados", "1/3"], spanish_rows)
        self.assertFalse(
            any(row and row[0] == "Archivos no procesados"
                for row in spanish_rows)
        )

        self.assertIn(
            ["Variance explained by PC1", "82.2%"],
            rows,
        )

        self.assertIn(
            [
                "Loadings (MRU, Ink Amount, Fifths, Bits per MRU, Free Energy)",
                "[0.1235, 0.2346, 0.3457, 0.4568, 0.5679]",
            ],
            rows,
        )

        self.assertIn(
            [
                "score.xml",
                "Test Score",
                "12.123",
                "24.568",
                "2.346",
                "6.789",
                "3.457",
                "2",
                "0.123",
            ],
            rows,
        )


if __name__ == "__main__":
    unittest.main()
