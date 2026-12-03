
"""Regression tests for the PyRIM graphical interface."""

import unittest

import tkinter as tk

from tkinter import ttk
from pathlib import Path
from unittest.mock import Mock, patch

from pyrim.gui import interface

from pyrim.gui.interface import (
    FONT_FAMILY,
    PALETTE,
    TRANSLATIONS,
    DEFAULT_PAGE_WIDTH_MM,
    DEFAULT_PAGE_HEIGHT_MM,
    DEFAULT_STAFF_HEIGHT_MM,
    DEFAULT_RASTERIZATION_DPI,
    SUPPORTED_RASTERIZATION_DPI,
    STANDARD_PAGE_SIZES,
    calculate_engraving_dimensions,
)

from pyrim.io import pixel_parsing as pp


class TestGUIInterface(unittest.TestCase):
    """Preserve GUI configuration during module migration."""

    def test_translations_and_visual_defaults(self):
        """Validate languages, translation keys, and visual constants."""
        self.assertEqual(set(TRANSLATIONS), {"en", "es"})

        english = TRANSLATIONS["en"]
        spanish = TRANSLATIONS["es"]

        # Both languages must expose exactly the same translation keys.
        self.assertEqual(set(english), set(spanish))

        # Preserve essential configuration labels.
        self.assertEqual(
            english["difficulty_label"],
            "Maximum Difficulty Levels",
        )
        self.assertEqual(
            spanish["difficulty_label"],
            "Nivel máximo de dificultad",
        )

        self.assertEqual(
            english["bpm_label"],
            "Default Tempo (1/4, BPM)",
        )
        self.assertEqual(
            spanish["bpm_label"],
            "Tempo por defecto (BPM, 1/4)",
        )

        # Preserve the three tactus descriptions per language.
        self.assertEqual(len(english["tactus_names"]), 3)
        self.assertEqual(len(spanish["tactus_names"]), 3)

        # Preserve the existing visual configuration.
        self.assertEqual(PALETTE["background"], "#FFFFFF")
        self.assertEqual(PALETTE["card"], "#EAF1F8")
        self.assertEqual(PALETTE["generate_active"], "#165B3A")
        self.assertEqual(PALETTE["disabled"], "#C8CED7")
        self.assertEqual(FONT_FAMILY, "Arial")

    def test_logo_path_resolution(self):
        """Locate the logo in development and PyInstaller environments."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from pyrim.gui.interface import _logo_path

        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)

            # Simulate the package resources during development.
            resource_dir = base / "src" / "pyrim" / "resources"
            development_logo = resource_dir / "images" / "pyRIM_logo.png"

            development_logo.parent.mkdir(parents=True)
            development_logo.touch()

            with patch(
                "pyrim.resources.paths.__file__",
                str(resource_dir / "paths.py"),
            ):
                self.assertEqual(
                    _logo_path(),
                    str(development_logo.resolve()),
                )

            # Simulate the package resources in a PyInstaller bundle.
            bundled_dir = base / "bundle"
            bundled_resources = bundled_dir / "pyrim" / "resources"
            bundled_logo = bundled_resources / "images" / "pyRIM_logo.png"

            bundled_logo.parent.mkdir(parents=True)
            bundled_logo.touch()

            with (
                patch(
                    "sys._MEIPASS",
                    str(bundled_dir),
                    create=True,
                ),
                patch(
                    "pyrim.resources.paths.__file__",
                    str(bundled_resources / "paths.py"),
                ),
            ):
                self.assertEqual(
                    _logo_path(),
                    str(bundled_logo.resolve()),
                )

            # Return None when the logo does not exist.
            development_logo.unlink()

            with patch(
                "pyrim.resources.paths.__file__",
                str(resource_dir / "paths.py"),
            ):
                self.assertIsNone(_logo_path())


class TestGUIEngravingConfiguration(unittest.TestCase):
    """Verify graphical engraving configuration and localization."""

    def test_engraving_translation_keys(self):
        """Provide all engraving labels in both supported languages."""

        required_keys = {
            "section_engraving",
            "page_layout",
            "original_page_size",
            "standard_page_size",
            "page_size",
            "fallback_page_size",
            "page_width",
            "page_height",
            "staff_height",
            "rasterization_dpi",
            "page_size_names",
            "invalid_engraving",
        }

        for language in ("en", "es"):

            with self.subTest(language=language):

                strings = TRANSLATIONS[language]

                self.assertTrue(
                    required_keys.issubset(strings)
                )

                for key in required_keys - {"page_size_names"}:

                    self.assertIsInstance(
                        strings[key],
                        str
                    )

                    self.assertTrue(
                        strings[key].strip()
                    )

    def test_engraving_section_labels(self):
        """Preserve the approved bilingual engraving labels."""

        references = {
            "section_engraving": (
                "Engraving Parameters",
                "Parámetros de grabado musical",
            ),
            "page_layout": (
                "Page layout",
                "Configuración de página",
            ),
            "page_size": (
                "Page size",
                "Tamaño de página",
            ),
            "fallback_page_size": (
                "Fallback page size",
                "Tamaño de página por defecto",
            ),
            "staff_height": (
                "Staff height (mm)",
                "Altura del pentagrama (mm)",
            ),
            "rasterization_dpi": (
                "Rasterization DPI",
                "Resolución de rasterización (DPI)",
            ),
        }

        for key, (english, spanish) in references.items():

            with self.subTest(key=key):

                self.assertEqual(
                    TRANSLATIONS["en"][key],
                    english
                )

                self.assertEqual(
                    TRANSLATIONS["es"][key],
                    spanish
                )

    def test_page_format_translation_keys(self):
        """Keep page format identifiers independent of language."""

        expected_keys = (
            *STANDARD_PAGE_SIZES.keys(),
            "custom"
        )

        for language in ("en", "es"):

            with self.subTest(language=language):

                names = TRANSLATIONS[language][
                    "page_size_names"
                ]

                self.assertEqual(
                    tuple(names.keys()),
                    expected_keys
                )

                self.assertEqual(
                    len(set(names.values())),
                    len(expected_keys)
                )

    def test_localized_page_format_names(self):
        """Translate page format names without changing identifiers."""

        english = TRANSLATIONS["en"]["page_size_names"]

        spanish = TRANSLATIONS["es"]["page_size_names"]

        self.assertEqual(
            english["custom"],
            "Custom"
        )

        self.assertEqual(
            spanish["custom"],
            "Personalizado"
        )

        self.assertEqual(
            english["music"],
            "Music"
        )

        self.assertEqual(
            spanish["music"],
            "Música"
        )


        references = {
            "letter": ("US Letter", "Carta US"),
            "legal": ("US Legal", "Oficio US"),
            "a4": ("A4", "A4"),
            "a3": ("A3", "A3"),
        }

        for key, (english_name, spanish_name) in references.items():

            with self.subTest(page_size=key):

                self.assertEqual(
                    english[key],
                    english_name
                )

                self.assertEqual(
                    spanish[key],
                    spanish_name
                )


    def test_default_engraving_configuration(self):
        """Preserve the default physical engraving configuration."""

        self.assertEqual(
            DEFAULT_PAGE_WIDTH_MM,
            215.9
        )

        self.assertEqual(
            DEFAULT_PAGE_HEIGHT_MM,
            279.4
        )

        self.assertEqual(
            DEFAULT_STAFF_HEIGHT_MM,
            7.0
        )

        self.assertEqual(
            DEFAULT_RASTERIZATION_DPI,
            150
        )

        self.assertEqual(
            STANDARD_PAGE_SIZES["letter"],
            (
                DEFAULT_PAGE_WIDTH_MM,
                DEFAULT_PAGE_HEIGHT_MM
            )
        )

    def test_shared_engraving_configuration(self):
        """Use the same configuration as the Ink Amount engine."""

        self.assertEqual(
            DEFAULT_PAGE_WIDTH_MM,
            pp.DEFAULT_PAGE_WIDTH_MM
        )

        self.assertEqual(
            DEFAULT_PAGE_HEIGHT_MM,
            pp.DEFAULT_PAGE_HEIGHT_MM
        )

        self.assertEqual(
            DEFAULT_STAFF_HEIGHT_MM,
            pp.DEFAULT_STAFF_HEIGHT_MM
        )

        self.assertEqual(
            DEFAULT_RASTERIZATION_DPI,
            pp.DEFAULT_RASTERIZATION_DPI
        )

        self.assertIs(
            STANDARD_PAGE_SIZES,
            pp.STANDARD_PAGE_SIZES
        )

        self.assertIs(
            SUPPORTED_RASTERIZATION_DPI,
            pp.SUPPORTED_RASTERIZATION_DPI
        )

        self.assertIs(
            calculate_engraving_dimensions,
            pp.calculate_engraving_dimensions
        )

    def test_supported_rasterization_resolutions(self):
        """Expose the supported rasterization resolutions."""

        self.assertEqual(
            SUPPORTED_RASTERIZATION_DPI,
            (100, 150, 200, 300)
        )

        self.assertIn(
            DEFAULT_RASTERIZATION_DPI,
            SUPPORTED_RASTERIZATION_DPI
        )

    def test_standard_page_formats_are_valid(self):
        """Validate all page formats at every supported resolution."""

        for name, (width, height) in STANDARD_PAGE_SIZES.items():

            for dpi in SUPPORTED_RASTERIZATION_DPI:

                with self.subTest(page_size=name, dpi=dpi):

                    dimensions = calculate_engraving_dimensions(
                        width,
                        height,
                        DEFAULT_STAFF_HEIGHT_MM,
                        dpi
                    )

                    self.assertEqual(
                        len(dimensions),
                        4
                    )

                    self.assertTrue(
                        all(value > 0 for value in dimensions)
                    )

    def test_default_engraving_dimensions(self):
        """Verify the physical dimensions of the default configuration."""

        dimensions = calculate_engraving_dimensions(
            DEFAULT_PAGE_WIDTH_MM,
            DEFAULT_PAGE_HEIGHT_MM,
            DEFAULT_STAFF_HEIGHT_MM,
            DEFAULT_RASTERIZATION_DPI
        )

        self.assertEqual(
            dimensions,
            (2221, 2874, 1275, 1650)
        )


class TestGUIReturnContract(unittest.TestCase):
    """Verify real GUI behavior and returned configuration values."""

    @classmethod
    def setUpClass(cls):
        """Check whether a graphical Tk environment is available."""

        try:

            root = tk.Tk()
            root.withdraw()
            root.destroy()

        except tk.TclError as error:

            raise unittest.SkipTest(
                f"Graphical Tk environment unavailable: {error}"
            )

        cls.corpus_dir = (
            Path(__file__).resolve().parent / "musicXML"
        )

        if not cls.corpus_dir.is_dir():

            raise FileNotFoundError(cls.corpus_dir)

    @staticmethod
    def find_widgets(parent, widget_type):
        """Find all descendant widgets of the requested type."""

        widgets = []

        for child in parent.winfo_children():

            if isinstance(child, widget_type):

                widgets.append(child)

            widgets.extend(
                TestGUIReturnContract.find_widgets(
                    child,
                    widget_type
                )
            )

        return widgets

    def find_button(self, root, text):
        """Find a standard Tkinter button by its visible label."""

        matches = [
            widget
            for widget in self.find_widgets(root, tk.Button)
            if widget.cget("text") == text
        ]

        self.assertEqual(
            len(matches),
            1,
            f"Expected one button with text: {text}"
        )

        return matches[0]

    def find_page_size_combo(self, root):
        """Find the page format selector."""

        matches = [
            widget
            for widget in self.find_widgets(root, ttk.Combobox)
            if len(widget.cget("values")) == 6
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def find_dpi_combo(self, root):
        """Find the rasterization resolution selector."""

        matches = [
            widget
            for widget in self.find_widgets(root, ttk.Combobox)
            if tuple(map(str, widget.cget("values")))
            == ("100", "150", "200", "300")
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def find_engraving_entries(self, root):
        """Locate physical dimension entries by their variables."""

        entries = [
            widget
            for widget in self.find_widgets(root, ttk.Entry)
            if not isinstance(widget, ttk.Combobox)
            and widget.cget("textvariable")
        ]

        self.assertEqual(len(entries), 3)

        return entries

    def select_corpus(self, root):
        """Select the permanent MusicXML corpus."""

        self.find_button(
            root,
            TRANSLATIONS["en"]["load_folder"]
        ).invoke()

    def generate_index(self, root):
        """Activate the custom Generate Index action."""

        actions = self.find_widgets(
            root,
            interface.FixedColorAction
        )

        self.assertEqual(len(actions), 1)

        action = actions[0]

        self.assertTrue(action._enabled)

        action._command()


    def find_page_layout_radio(self, root, value):
        """Find a page layout radio button by its internal value."""

        matches = [
            widget
            for widget in self.find_widgets(root, tk.Radiobutton)
            if str(widget.cget("value")) == value
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def run_gui(self, interaction):
        """Run an automated interaction with the real GUI."""

        original_tk = interface.tk.Tk

        interaction_errors = []

        roots = []

        def create_root(*args, **kwargs):

            root = original_tk(*args, **kwargs)

            roots.append(root)

            def execute_interaction():

                try:

                    interaction(root)

                except Exception as error:

                    interaction_errors.append(error)

                    root.destroy()

            # Execute after the complete interface has been built.

            root.after(100, execute_interaction)

            # Prevent a failed interaction from blocking the test suite.

            def timeout():

                interaction_errors.append(
                    TimeoutError("GUI interaction timed out")
                )

                root.destroy()

            root.after(5000, timeout)

            return root

        with (
            patch.object(
                interface.tk,
                "Tk",
                side_effect=create_root
            ),
            patch.object(
                interface.filedialog,
                "askdirectory",
                return_value=str(self.corpus_dir)
            ),
            patch.object(
                interface.messagebox,
                "showinfo"
            ),
            patch.object(
                interface.messagebox,
                "showerror"
            ) as mock_error
        ):

            result = interface.gui()

        if interaction_errors:

            raise interaction_errors[0]

        self.assertEqual(len(roots), 1)

        return result, mock_error

    def test_default_gui_return_contract(self):
        """Return thirteen correctly typed configuration values."""

        def interaction(root):

            self.select_corpus(root)

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertIsNotNone(result)

        self.assertEqual(len(result), 13)

        expected_types = (
            str, str, str, str, str,
            bool, bool, int,
            bool, float, float, float, int
        )

        self.assertEqual(
            tuple(type(value) for value in result),
            expected_types
        )

        self.assertEqual(
            result[8:],
            (False, 215.9, 279.4, 7.0, 150)
        )

        self.assertEqual(
            result[1],
            str(self.corpus_dir)
        )

        mock_error.assert_not_called()

    def test_standard_page_format_selection(self):
        """Update and return standardized physical dimensions."""

        def interaction(root):

            self.select_corpus(root)

            combo = self.find_page_size_combo(root)

            keys = (*STANDARD_PAGE_SIZES, "custom")

            combo.current(keys.index("a4"))

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(
            result[8:],
            (False, 210.0, 297.0, 7.0, 150)
        )

        mock_error.assert_not_called()

    def test_custom_engraving_configuration(self):
        """Return user-defined physical engraving parameters."""

        def interaction(root):

            self.select_corpus(root)

            combo = self.find_page_size_combo(root)

            combo.current(5)

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            width, height, staff = (
                self.find_engraving_entries(root)
            )

            self.assertEqual(
                str(width.cget("state")),
                "normal"
            )

            self.assertEqual(
                str(height.cget("state")),
                "normal"
            )

            for entry, value in [
                (width, "250.0"),
                (height, "320.0"),
                (staff, "8.5"),
            ]:

                entry.delete(0, tk.END)

                entry.insert(0, value)

            dpi_combo = self.find_dpi_combo(root)

            dpi_combo.set("200")

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(
            result[8:],
            (False, 250.0, 320.0, 8.5, 200)
        )

        mock_error.assert_not_called()

    def test_gui_cancellation(self):
        """Return None when the user exits the interface."""

        def interaction(root):

            self.find_button(
                root,
                TRANSLATIONS["en"]["exit"]
            ).invoke()

        result, mock_error = self.run_gui(interaction)

        self.assertIsNone(result)

        mock_error.assert_not_called()


    def test_language_change_preserves_engraving(self):
        """Preserve custom engraving settings when changing language."""

        def interaction(root):

            self.select_corpus(root)

            combo = self.find_page_size_combo(root)

            combo.current(5)

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            width, height, staff = (
                self.find_engraving_entries(root)
            )

            for entry, value in [
                (width, "250.0"),
                (height, "320.0"),
                (staff, "8.5"),
            ]:

                entry.delete(0, tk.END)
                entry.insert(0, value)

            self.find_dpi_combo(root).set("200")

            # Change the interface language to Spanish.

            self.find_button(root, "🇪🇸").invoke()

            root.update()

            self.assertEqual(
                combo.get(),
                TRANSLATIONS["es"]["page_size_names"]["custom"]
            )

            self.assertEqual(width.get(), "250.0")
            self.assertEqual(height.get(), "320.0")
            self.assertEqual(staff.get(), "8.5")

            self.assertEqual(
                self.find_dpi_combo(root).get(),
                "200"
            )

            self.assertEqual(
                str(width.cget("state")),
                "normal"
            )

            self.assertEqual(
                str(height.cget("state")),
                "normal"
            )

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(result[0], "es")

        self.assertEqual(
            result[8:],
            (False, 250.0, 320.0, 8.5, 200)
        )

        mock_error.assert_not_called()

    def test_original_page_size_with_fallback(self):
        """Return original MusicXML mode with configured fallback."""

        def interaction(root):

            self.select_corpus(root)

            original_radio = self.find_page_layout_radio(
                root,
                "original"
            )

            original_radio.invoke()

            combo = self.find_page_size_combo(root)

            keys = (*STANDARD_PAGE_SIZES, "custom")

            combo.current(keys.index("a4"))

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            labels = [
                widget.cget("text")
                for widget in self.find_widgets(root, tk.Label)
            ]

            self.assertIn(
                TRANSLATIONS["en"]["fallback_page_size"],
                labels
            )

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(
            result[8:],
            (True, 210.0, 297.0, 7.0, 150)
        )

        mock_error.assert_not_called()

    def test_standard_format_disables_custom_dimensions(self):
        """Restore predefined dimensions after leaving custom mode."""

        def interaction(root):

            self.select_corpus(root)

            combo = self.find_page_size_combo(root)

            combo.current(5)

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            width, height, staff = (
                self.find_engraving_entries(root)
            )

            width.delete(0, tk.END)
            width.insert(0, "250.0")

            height.delete(0, tk.END)
            height.insert(0, "320.0")

            keys = (*STANDARD_PAGE_SIZES, "custom")

            combo.current(keys.index("letter"))

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            self.assertEqual(width.get(), "215.9")
            self.assertEqual(height.get(), "279.4")

            self.assertEqual(
                str(width.cget("state")),
                "disabled"
            )

            self.assertEqual(
                str(height.cget("state")),
                "disabled"
            )

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(
            result[8:],
            (False, 215.9, 279.4, 7.0, 150)
        )

        mock_error.assert_not_called()

    def test_invalid_staff_height(self):
        """Reject invalid staff heights without closing the GUI."""

        def interaction(root):

            self.select_corpus(root)

            width, height, staff = (
                self.find_engraving_entries(root)
            )

            for invalid_value in ["0", "", ".", "300"]:

                staff.delete(0, tk.END)

                if invalid_value:

                    staff.insert(0, invalid_value)

                self.generate_index(root)

                # Invalid parameters must leave the window open.

                self.assertTrue(root.winfo_exists())

            # Restore a valid configuration.

            staff.delete(0, tk.END)
            staff.insert(0, "7.0")

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        self.assertEqual(
            mock_error.call_count,
            4
        )

        self.assertEqual(
            result[8:],
            (False, 215.9, 279.4, 7.0, 150)
        )

        for error_call in mock_error.call_args_list:

            self.assertEqual(
                error_call.args[:2],
                (
                    TRANSLATIONS["en"]["section_engraving"],
                    TRANSLATIONS["en"]["invalid_engraving"]
                )
            )

    def test_excessive_rasterization_dimensions(self):
        """Reject configurations exceeding the rasterization limit."""

        def interaction(root):

            self.select_corpus(root)

            combo = self.find_page_size_combo(root)

            combo.current(5)

            combo.event_generate("<<ComboboxSelected>>")

            root.update()

            width, height, staff = (
                self.find_engraving_entries(root)
            )

            width.delete(0, tk.END)
            width.insert(0, "500")

            height.delete(0, tk.END)
            height.insert(0, "500")

            dpi_combo = self.find_dpi_combo(root)

            dpi_combo.set("300")

            self.generate_index(root)

            self.assertTrue(root.winfo_exists())

            # Reduce DPI to obtain a valid configuration.

            dpi_combo.set("150")

            self.generate_index(root)

        result, mock_error = self.run_gui(interaction)

        mock_error.assert_called_once()

        self.assertEqual(
            result[8:],
            (False, 500.0, 500.0, 7.0, 150)
        )



class TestNoResultsDialog(unittest.TestCase):

    """Verify the bilingual confirmation dialog for unsuccessful analyses."""

    def simulate_dialog(self, total_files, language="en"):

        with (
            patch.object(interface.tk, "Tk") as mock_tk,
            patch.object(interface.tk, "Frame"),
            patch.object(interface.tk, "Label") as mock_label,
            patch.object(interface, "FixedColorAction") as mock_button,
            patch.object(interface, "_logo_path", return_value=None),
        ):

            dialog = mock_tk.return_value

            dialog.winfo_screenwidth.return_value = 1920
            dialog.winfo_screenheight.return_value = 1080
            dialog.winfo_reqwidth.return_value = 480
            dialog.winfo_reqheight.return_value = 400

            interface.show_no_results(
                total_files,
                language
            )

            labels = [
                call.kwargs["text"]
                for call in mock_label.call_args_list
                if "text" in call.kwargs
            ]

            return dialog, labels, mock_button

    def test_no_results_translation_coverage(self):
        """Verify that both languages provide every required translation."""

        required_keys = {
            "no_results_title",
            "no_results_body",
            "empty_corpus_body",
            "processed_files",
            "failed_files",
            "total_files",
            "no_report",
            "confirm",
        }

        for language in ("en", "es"):

            with self.subTest(language=language):

                strings = interface.TRANSLATIONS[language]

                self.assertTrue(
                    required_keys.issubset(strings)
                )

                for key in required_keys:

                    self.assertIsInstance(
                        strings[key],
                        str
                    )

                    self.assertTrue(
                        strings[key].strip()
                    )

    def test_no_results_invalid_total(self):
        """Reject invalid file counts before creating a graphical window."""

        invalid_values = (
            -1,
            -100,
            1.5,
            3.0,
            "3",
            None,
            True,
            False,
            [],
        )

        with patch.object(interface.tk, "Tk") as mock_tk:

            for value in invalid_values:

                with self.subTest(value=value):

                    with self.assertRaises(ValueError):

                        interface.show_no_results(value)

            mock_tk.assert_not_called()

    def test_no_results_failed_corpus_en(self):
        """Verify English labels and counters for a fully failed corpus."""

        dialog, labels, mock_button = self.simulate_dialog(
            total_files=3,
            language="en"
        )

        self.assertEqual(
            labels,
            [
                "No results",
                "No scores were successfully processed.",
                "Files processed",
                "0",
                "Files not processed",
                "3",
                "Total files",
                "3",
                "No assessment report was generated.",
            ]
        )

        dialog.title.assert_called_once_with(
            "No results"
        )

        self.assertEqual(
            mock_button.call_args.kwargs["text"],
            "OK"
        )

    def test_no_results_failed_corpus_es(self):
        """Verify Spanish labels and counters for a fully failed corpus."""

        dialog, labels, mock_button = self.simulate_dialog(
            total_files=3,
            language="es"
        )

        self.assertEqual(
            labels,
            [
                "Sin resultados",
                "No se pudo procesar ninguna partitura.",
                "Archivos procesados",
                "0",
                "Archivos no procesados",
                "3",
                "Total de archivos",
                "3",
                "No se generó ningún informe de evaluación.",
            ]
        )

        dialog.title.assert_called_once_with(
            "Sin resultados"
        )

        self.assertEqual(
            mock_button.call_args.kwargs["text"],
            "Aceptar"
        )

    def test_no_results_empty_corpus_en(self):
        """Display the English empty-corpus message and zero counters."""

        _, labels, _ = self.simulate_dialog(
            total_files=0,
            language="en"
        )

        self.assertIn(
            "No compatible MusicXML files were found.",
            labels
        )

        self.assertNotIn(
            "No scores were successfully processed.",
            labels
        )

        self.assertEqual(
            labels.count("0"),
            3
        )

    def test_no_results_empty_corpus_es(self):
        """Display the Spanish empty-corpus message and zero counters."""

        _, labels, _ = self.simulate_dialog(
            total_files=0,
            language="es"
        )

        self.assertIn(
            "No se encontraron archivos MusicXML compatibles.",
            labels
        )

        self.assertNotIn(
            "No se pudo procesar ninguna partitura.",
            labels
        )

        self.assertEqual(
            labels.count("0"),
            3
        )

    def test_no_results_language_fallback(self):
        """Use English when an unsupported language is supplied."""

        _, english_labels, _ = self.simulate_dialog(
            total_files=3,
            language="en"
        )

        dialog, fallback_labels, mock_button = self.simulate_dialog(
            total_files=3,
            language="unsupported"
        )

        self.assertEqual(
            fallback_labels,
            english_labels
        )

        dialog.title.assert_called_once_with(
            "No results"
        )

        self.assertEqual(
            mock_button.call_args.kwargs["text"],
            "OK"
        )

    def test_no_results_confirmation(self):
        """Require explicit confirmation through the button or Enter."""

        dialog, _, mock_button = self.simulate_dialog(
            total_files=3
        )

        button_command = (
            mock_button.call_args.kwargs["command"]
        )

        self.assertEqual(
            button_command,
            dialog.quit
        )

        self.assertTrue(
            mock_button.call_args.kwargs["enabled"]
        )

        # Closing the window through the window manager
        # must not terminate the confirmation dialog.

        dialog.protocol.assert_called_once()

        protocol, close_callback = (
            dialog.protocol.call_args.args
        )

        self.assertEqual(
            protocol,
            "WM_DELETE_WINDOW"
        )

        dialog.quit.assert_not_called()

        close_callback()

        dialog.quit.assert_not_called()

        # Explicit confirmation through the button.

        button_command()

        dialog.quit.assert_called_once()

        dialog.quit.reset_mock()

        # Explicit confirmation through the Enter key.

        dialog.bind.assert_called_once()

        event, keyboard_callback = (
            dialog.bind.call_args.args
        )

        self.assertEqual(event, "<Return>")

        keyboard_callback(None)

        dialog.quit.assert_called_once()

        # The dialog must not schedule automatic closure.

        dialog.after.assert_not_called()

    def test_no_results_cleanup(self):
        """Destroy the window after the graphical event loop returns."""

        dialog, _, _ = self.simulate_dialog(
            total_files=3
        )

        dialog.mainloop.assert_called_once()

        dialog.destroy.assert_called_once()

        lifecycle = [
            call[0]
            for call in dialog.method_calls
        ]

        self.assertLess(
            lifecycle.index("mainloop"),
            lifecycle.index("destroy")
        )

    def test_no_results_exception_cleanup(self):
        """Destroy the window even when graphical initialization fails."""

        original_error = RuntimeError(
            "Dialog initialization failed"
        )

        dialog = Mock()

        dialog.title.side_effect = original_error

        with patch.object(
            interface.tk,
            "Tk",
            return_value=dialog
        ):

            with self.assertRaises(RuntimeError) as context:

                interface.show_no_results(
                    total_files=3
                )

        self.assertIs(
            context.exception,
            original_error
        )

        dialog.mainloop.assert_not_called()

        dialog.destroy.assert_called_once()




if __name__ == "__main__":
    unittest.main()
