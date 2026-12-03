
"""Regression tests for MusicXML extraction, engraving and Ink Amount."""

import math
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO, StringIO
from pathlib import Path
from threading import current_thread, main_thread
from unittest.mock import patch, call

from PIL import Image

from pyrim.io import pixel_parsing as pp


# --- Permanent MusicXML test fixtures ---

MUSICXML_TEST_DIR = (
    Path(__file__).resolve().parent / "musicXML"
)

SIMPLE_SCORE = "01_simple_letter.musicxml"
RHYTHM_SCORE = "02_rhythm_a4.musicxml"
CHROMATIC_SCORE = "03_chromatic_music.musicxml"
TWO_STAVES_SCORE = "04_piano_two_staves.musicxml"
MULTIPLE_PARTS_SCORE = "05_multiple_parts.musicxml"
LANDSCAPE_SCORE = "06_landscape.musicxml"
MISSING_PAGE_SIZE_SCORE = "07_missing_page_size.musicxml"
CUSTOM_PAGE_SCORE = "08_compound_custom.musicxml"
LONG_SCORE = "09_long_score.musicxml"


# --- Shared test helpers ---

def make_png(pixels):
    """Create a controlled RGB PNG image entirely in memory."""

    with Image.new("RGB", (len(pixels), 1)) as image:

        image.putdata(pixels)

        with BytesIO() as buffer:

            image.save(buffer, format="PNG")

            return buffer.getvalue()


def measure_ink(
    score=SIMPLE_SCORE,
    mru_count=1,
    part_name="Piano",
    **parameters
):
    """Measure Ink Amount using a permanent MusicXML fixture."""

    return pp.parse_pixels(
        score=score,
        mru_count=mru_count,
        direc=str(MUSICXML_TEST_DIR),
        part_name=part_name,
        **parameters
    )


def configure_mock_toolkit(
    mock_toolkit,
    page_count=1,
    svg=None,
    load_success=True
):
    """Configure a simulated Verovio toolkit for isolated tests."""

    toolkit = mock_toolkit.return_value

    toolkit.setResourcePath.return_value = True

    toolkit.loadData.return_value = load_success

    toolkit.getPageCount.return_value = page_count

    if svg is None:

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'viewBox="0 0 100 100"/>'
        )

    toolkit.renderToSVG.return_value = svg

    return toolkit


class TestMusicXMLExtraction(unittest.TestCase):

    """Verify instrumental part extraction from MusicXML and MXL."""

    def test_extract_selected_instrument(self):
        """Preserve only the requested instrumental part."""

        score_path = (
            MUSICXML_TEST_DIR / MULTIPLE_PARTS_SCORE
        )

        original_root = ET.parse(
            score_path
        ).getroot()

        for instrument, expected_id in [
            ("Violin", "P1"),
            ("Piano", "P2"),
        ]:

            with self.subTest(instrument=instrument):

                extracted = pp.extract_part_xml(
                    str(score_path),
                    instrument
                )

                root = ET.fromstring(extracted)

                parts = root.findall("{*}part")

                score_parts = root.findall(
                    "{*}part-list/{*}score-part"
                )

                self.assertEqual(len(parts), 1)
                self.assertEqual(len(score_parts), 1)

                self.assertEqual(
                    parts[0].get("id"),
                    expected_id
                )

                self.assertEqual(
                    score_parts[0].get("id"),
                    expected_id
                )

                self.assertEqual(
                    score_parts[0].findtext("{*}part-name"),
                    instrument
                )

                # Preserve score-level engraving metadata.

                self.assertEqual(
                    ET.tostring(root.find("{*}defaults")),
                    ET.tostring(
                        original_root.find("{*}defaults")
                    )
                )

                # Preserve the musical content of the selected part.

                original_part = next(
                    part
                    for part in original_root.findall("{*}part")
                    if part.get("id") == expected_id
                )

                self.assertEqual(
                    ET.tostring(parts[0]),
                    ET.tostring(original_part)
                )

    def test_extract_part_from_mxl(self):
        """Extract a selected part from a compressed MusicXML file."""

        source = (
            MUSICXML_TEST_DIR / MULTIPLE_PARTS_SCORE
        )

        container_xml = """
            <container
                xmlns="urn:oasis:names:tc:opendocument:xmlns:container"
                version="1.0">
                <rootfiles>
                    <rootfile
                        full-path="scores/main.musicxml"
                        media-type="application/vnd.recordare.musicxml+xml"/>
                </rootfiles>
            </container>
        """

        # Compress an existing fixture instead of generating
        # a new MusicXML score.

        with tempfile.TemporaryDirectory() as temp_dir:

            mxl_path = Path(temp_dir) / "test.mxl"

            with zipfile.ZipFile(
                mxl_path,
                "w",
                compression=zipfile.ZIP_DEFLATED
            ) as archive:

                archive.writestr(
                    "META-INF/container.xml",
                    container_xml
                )

                archive.write(
                    source,
                    "scores/main.musicxml"
                )

            extracted = pp.extract_part_xml(
                str(mxl_path),
                "Piano"
            )

        expected = pp.extract_part_xml(
            str(source),
            "Piano"
        )

        self.assertEqual(
            extracted,
            expected
        )

        root = ET.fromstring(extracted)

        parts = root.findall("{*}part")

        self.assertEqual(len(parts), 1)

        self.assertEqual(
            parts[0].get("id"),
            "P2"
        )

    def test_extract_part_by_id(self):
        """Select an instrumental part using its MusicXML ID."""

        score_path = (
            MUSICXML_TEST_DIR / MULTIPLE_PARTS_SCORE
        )

        for part_id, instrument in [
            ("P1", "Violin"),
            ("P2", "Piano"),
        ]:

            with self.subTest(part_id=part_id):

                extracted = pp.extract_part_xml(
                    str(score_path),
                    part_id
                )

                expected = pp.extract_part_xml(
                    str(score_path),
                    instrument
                )

                self.assertEqual(
                    extracted,
                    expected
                )

                root = ET.fromstring(extracted)

                parts = root.findall("{*}part")

                self.assertEqual(len(parts), 1)

                self.assertEqual(
                    parts[0].get("id"),
                    part_id
                )

    def test_missing_instrument_fallback(self):
        """Select the first part when an instrument is unavailable."""

        score_path = (
            MUSICXML_TEST_DIR / MULTIPLE_PARTS_SCORE
        )

        output = StringIO()

        with redirect_stdout(output):

            extracted = pp.extract_part_xml(
                str(score_path),
                "Flute"
            )

        expected = pp.extract_part_xml(
            str(score_path),
            "Violin"
        )

        self.assertEqual(
            extracted,
            expected
        )

        root = ET.fromstring(extracted)

        parts = root.findall("{*}part")

        self.assertEqual(len(parts), 1)

        self.assertEqual(
            parts[0].get("id"),
            "P1"
        )

        warning = output.getvalue()

        self.assertIn(
            'Part "Flute" was not found',
            warning
        )

        self.assertIn(
            "Falling back to the first part",
            warning
        )


class TestMusicXMLPageSize(unittest.TestCase):
    """Verify physical page size extraction from MusicXML."""

    def test_original_musicxml_page_sizes(self):
        """Recover physical dimensions from permanent fixtures."""

        references = {
            SIMPLE_SCORE: (215.9, 279.4),
            RHYTHM_SCORE: (210.0, 297.0),
            CHROMATIC_SCORE: (230.0, 305.0),
            TWO_STAVES_SCORE: (215.9, 279.4),
            MULTIPLE_PARTS_SCORE: (210.0, 297.0),
            LANDSCAPE_SCORE: (297.0, 210.0),
            CUSTOM_PAGE_SCORE: (250.0, 320.0),
            LONG_SCORE: (215.9, 279.4),
        }

        for score, expected in references.items():

            with self.subTest(score=score):

                score_path = MUSICXML_TEST_DIR / score

                part_name = (
                    "Violin"
                    if score == MULTIPLE_PARTS_SCORE
                    else "Piano"
                )

                xml_str = pp.extract_part_xml(
                    str(score_path),
                    part_name
                )

                dimensions = (
                    pp.extract_musicxml_page_size(
                        xml_str
                    )
                )

                self.assertIsNotNone(dimensions)

                width, height = dimensions

                expected_width, expected_height = expected

                self.assertAlmostEqual(
                    width,
                    expected_width,
                    delta=0.1
                )

                self.assertAlmostEqual(
                    height,
                    expected_height,
                    delta=0.1
                )

    def test_missing_original_page_size(self):
        """Return None when physical page dimensions are absent."""

        xml_str = pp.extract_part_xml(
            str(
                MUSICXML_TEST_DIR / MISSING_PAGE_SIZE_SCORE
            ),
            "Piano"
        )

        self.assertIsNone(
            pp.extract_musicxml_page_size(xml_str)
        )

    def test_page_size_preserved_after_part_extraction(self):
        """Preserve global page dimensions for all instruments."""

        score_path = (
            MUSICXML_TEST_DIR / MULTIPLE_PARTS_SCORE
        )

        original_xml = score_path.read_text(
            encoding="utf-8"
        )

        original_dimensions = (
            pp.extract_musicxml_page_size(
                original_xml
            )
        )

        self.assertIsNotNone(original_dimensions)

        for part_name in [
            "Violin",
            "Piano",
            "P1",
            "P2"
        ]:

            with self.subTest(part_name=part_name):

                extracted_xml = pp.extract_part_xml(
                    str(score_path),
                    part_name
                )

                extracted_dimensions = (
                    pp.extract_musicxml_page_size(
                        extracted_xml
                    )
                )

                self.assertEqual(
                    extracted_dimensions,
                    original_dimensions
                )

    def test_musicxml_scaling_conversion(self):
        """Convert MusicXML tenths into physical millimeters."""

        xml_str = pp.extract_part_xml(
            str(MUSICXML_TEST_DIR / SIMPLE_SCORE),
            "Piano"
        )

        root = ET.fromstring(xml_str)

        defaults = root.find("{*}defaults")

        scaling = defaults.find("{*}scaling")

        page_layout = defaults.find("{*}page-layout")

        # Establish a controlled scaling relationship:
        # 40 tenths correspond to 8 millimeters.

        scaling.find("{*}millimeters").text = "8"
        scaling.find("{*}tenths").text = "40"

        page_layout.find("{*}page-width").text = "1000"
        page_layout.find("{*}page-height").text = "1500"

        modified_xml = ET.tostring(
            root,
            encoding="unicode"
        )

        dimensions = pp.extract_musicxml_page_size(
            modified_xml
        )

        self.assertEqual(
            dimensions,
            (200.0, 300.0)
        )

    def test_missing_page_size_metadata(self):
        """Reject incomplete physical page size metadata."""

        original_xml = pp.extract_part_xml(
            str(MUSICXML_TEST_DIR / SIMPLE_SCORE),
            "Piano"
        )

        missing_elements = [
            ("", "defaults"),
            ("defaults", "scaling"),
            ("defaults", "page-layout"),
            ("defaults/scaling", "millimeters"),
            ("defaults/scaling", "tenths"),
            ("defaults/page-layout", "page-width"),
            ("defaults/page-layout", "page-height"),
        ]

        for parent_path, element_name in missing_elements:

            with self.subTest(
                missing_element=element_name
            ):

                root = ET.fromstring(original_xml)

                parent = root

                if parent_path:

                    for name in parent_path.split("/"):

                        parent = parent.find(
                            f"{{*}}{name}"
                        )

                element = parent.find(
                    f"{{*}}{element_name}"
                )

                self.assertIsNotNone(element)

                parent.remove(element)

                modified_xml = ET.tostring(
                    root,
                    encoding="unicode"
                )

                self.assertIsNone(
                    pp.extract_musicxml_page_size(
                        modified_xml
                    )
                )

    def test_invalid_page_size_metadata(self):
        """Reject invalid numerical MusicXML page metadata."""

        original_xml = pp.extract_part_xml(
            str(MUSICXML_TEST_DIR / SIMPLE_SCORE),
            "Piano"
        )

        metadata_paths = [
            ("defaults", "scaling", "millimeters"),
            ("defaults", "scaling", "tenths"),
            ("defaults", "page-layout", "page-width"),
            ("defaults", "page-layout", "page-height"),
        ]

        invalid_values = [
            "0",
            "-1",
            "nan",
            "inf",
            "-inf",
            "invalid",
            "",
        ]

        for path in metadata_paths:

            for value in invalid_values:

                with self.subTest(
                    field=path[-1],
                    value=value
                ):

                    root = ET.fromstring(original_xml)

                    element = root

                    for name in path:

                        element = element.find(
                            f"{{*}}{name}"
                        )

                    self.assertIsNotNone(element)

                    element.text = value

                    modified_xml = ET.tostring(
                        root,
                        encoding="unicode"
                    )

                    self.assertIsNone(
                        pp.extract_musicxml_page_size(
                            modified_xml
                        )
                    )

    def test_namespaced_musicxml_page_size(self):
        """Support page size metadata in namespaced MusicXML."""

        xml_str = pp.extract_part_xml(
            str(MUSICXML_TEST_DIR / SIMPLE_SCORE),
            "Piano"
        )

        expected_dimensions = (
            pp.extract_musicxml_page_size(xml_str)
        )

        self.assertIsNotNone(expected_dimensions)

        root = ET.fromstring(xml_str)

        namespace = "urn:test:musicxml"

        for element in root.iter():

            local_name = element.tag.split("}")[-1]

            element.tag = (
                f"{{{namespace}}}{local_name}"
            )

        namespaced_xml = ET.tostring(
            root,
            encoding="unicode"
        )

        self.assertEqual(
            pp.extract_musicxml_page_size(
                namespaced_xml
            ),
            expected_dimensions
        )

    def test_malformed_musicxml_page_size(self):
        """Reject malformed MusicXML documents."""

        with self.assertRaises(ET.ParseError):

            pp.extract_musicxml_page_size(
                "<score-partwise>"
            )


class TestEngravingParameters(unittest.TestCase):
    """Verify physical engraving parameters and dimensions."""

    def test_default_engraving_parameters(self):
        """Verify the default physical engraving configuration."""

        self.assertEqual(
            pp.DEFAULT_PAGE_WIDTH_MM,
            215.9
        )

        self.assertEqual(
            pp.DEFAULT_PAGE_HEIGHT_MM,
            279.4
        )

        self.assertEqual(
            pp.DEFAULT_STAFF_HEIGHT_MM,
            7.0
        )

        self.assertEqual(
            pp.DEFAULT_RASTERIZATION_DPI,
            150
        )

        self.assertEqual(
            pp.SUPPORTED_RASTERIZATION_DPI,
            (100, 150, 200, 300)
        )

    def test_valid_engraving_parameters(self):
        """Accept valid physical engraving configurations."""

        configurations = [
            (215.9, 279.4, 7.0, 150),
            (210.0, 297.0, 5.0, 100),
            (230.0, 305.0, 6.0, 200),
            (215.9, 355.6, 8.0, 300),
            (297.0, 420.0, 9.0, 150),
            (297.0, 210.0, 7.0, 150),
            (250.0, 320.0, 7.0, 150),
            (215.9, 279.4, 1.8288, 150),
        ]

        for parameters in configurations:

            with self.subTest(parameters=parameters):

                pp.validate_engraving_parameters(
                    *parameters
                )

    def test_invalid_physical_dimensions(self):
        """Reject invalid physical dimensions and staff heights."""

        invalid_values = [
            0,
            -1,
            float("inf"),
            float("-inf"),
            float("nan"),
            None,
            "7",
            True,
            False,
        ]

        defaults = [
            215.9,
            279.4,
            7.0,
            150
        ]

        # Test each physical parameter independently.

        for index in range(3):

            for value in invalid_values:

                with self.subTest(
                    parameter=index,
                    value=value
                ):

                    parameters = defaults.copy()

                    parameters[index] = value

                    with self.assertRaises(ValueError):

                        pp.validate_engraving_parameters(
                            *parameters
                        )

    def test_invalid_rasterization_dpi(self):
        """Reject unsupported or invalid rasterization resolutions."""

        invalid_dpi = [
            0,
            -150,
            72,
            96,
            125,
            600,
            150.5,
            150.0,
            float("inf"),
            float("nan"),
            "150",
            None,
            True,
            False,
        ]

        for dpi in invalid_dpi:

            with self.subTest(dpi=dpi):

                with self.assertRaises(ValueError):

                    pp.validate_engraving_parameters(
                        215.9,
                        279.4,
                        7.0,
                        dpi
                    )

    def test_staff_height_exceeds_page_dimensions(self):
        """Reject staff heights incompatible with the physical page."""

        configurations = [
            (215.9, 279.4, 215.9, 150),
            (215.9, 279.4, 216.0, 150),
            (297.0, 210.0, 210.0, 150),
            (297.0, 210.0, 211.0, 150),
        ]

        for parameters in configurations:

            with self.subTest(parameters=parameters):

                with self.assertRaises(ValueError):

                    pp.validate_engraving_parameters(
                        *parameters
                    )

    def test_standard_page_dimensions(self):
        """Verify physical dimensions for all standard page sizes."""

        references = {
            "letter": (
                215.9, 279.4,
                2221, 2874,
                1275, 1650
            ),
            "a4": (
                210.0, 297.0,
                2160, 3055,
                1240, 1754
            ),
            "music": (
                230.0, 305.0,
                2366, 3137,
                1358, 1801
            ),
            "legal": (
                215.9, 355.6,
                2221, 3658,
                1275, 2100
            ),
            "a3": (
                297.0, 420.0,
                3055, 4320,
                1754, 2480
            ),
        }

        for name, reference in references.items():

            with self.subTest(page_size=name):

                width, height, vw, vh, pw, ph = reference

                self.assertEqual(
                    pp.STANDARD_PAGE_SIZES[name],
                    (width, height)
                )

                dimensions = (
                    pp.calculate_engraving_dimensions(
                        width,
                        height,
                        7.0,
                        150
                    )
                )

                self.assertEqual(
                    dimensions,
                    (vw, vh, pw, ph)
                )

    def test_custom_page_dimensions(self):
        """Verify engraving dimensions for a custom physical page."""

        dimensions = pp.calculate_engraving_dimensions(
            250.0,
            320.0,
            7.0,
            150
        )

        self.assertEqual(
            dimensions,
            (2571, 3291, 1476, 1890)
        )

    def test_landscape_page_dimensions(self):
        """Verify engraving dimensions for landscape orientation."""

        portrait = pp.calculate_engraving_dimensions(
            210.0,
            297.0,
            7.0,
            150
        )

        landscape = pp.calculate_engraving_dimensions(
            297.0,
            210.0,
            7.0,
            150
        )

        vw, vh, pw, ph = portrait

        self.assertEqual(
            landscape,
            (vh, vw, ph, pw)
        )

    def test_staff_height_independence_from_rasterization(self):
        """Keep raster dimensions independent of staff height."""

        previous_width = float("inf")
        previous_height = float("inf")

        for staff_height in [
            5.0,
            6.0,
            7.0,
            8.0,
            9.0,
            10.0,
            12.0
        ]:

            with self.subTest(staff_height=staff_height):

                vw, vh, pw, ph = (
                    pp.calculate_engraving_dimensions(
                        215.9,
                        279.4,
                        staff_height,
                        150
                    )
                )

                self.assertEqual(
                    (pw, ph),
                    (1275, 1650)
                )

                self.assertLess(
                    vw,
                    previous_width
                )

                self.assertLess(
                    vh,
                    previous_height
                )

                previous_width = vw
                previous_height = vh

    def test_dpi_independence_from_engraving(self):
        """Keep Verovio dimensions independent of rasterization DPI."""

        references = {
            100: (850, 1100),
            150: (1275, 1650),
            200: (1700, 2200),
            300: (2550, 3300),
        }

        for dpi, expected_pixels in references.items():

            with self.subTest(dpi=dpi):

                vw, vh, pw, ph = (
                    pp.calculate_engraving_dimensions(
                        215.9,
                        279.4,
                        7.0,
                        dpi
                    )
                )

                self.assertEqual(
                    (vw, vh),
                    (2221, 2874)
                )

                self.assertEqual(
                    (pw, ph),
                    expected_pixels
                )

    def test_historical_engraving_dimensions(self):
        """Recover historical Verovio and rasterization dimensions."""

        dimensions = pp.calculate_engraving_dimensions(
            215.9,
            279.4,
            1.8288,
            150
        )

        self.assertEqual(
            dimensions,
            (8500, 11000, 1275, 1650)
        )

    def test_engraving_operational_limits(self):
        """Reject dimensions outside supported operational limits."""

        invalid_configurations = [
            # Excessive Verovio width.
            (10000.0, 279.4, 7.0, 150),

            # Excessive Verovio height.
            (215.9, 10000.0, 7.0, 150),

            # Insufficient Verovio width.
            (5.0, 297.0, 4.0, 150),

            # Insufficient Verovio height.
            (210.0, 5.0, 4.0, 150),

            # Excessive rasterization pixel count.
            (500.0, 500.0, 7.0, 300),

            # Rasterization width rounded to zero.
            (0.05, 0.10, 0.01, 100),
        ]

        for parameters in invalid_configurations:

            with self.subTest(parameters=parameters):

                with self.assertRaises(ValueError):

                    pp.calculate_engraving_dimensions(
                        *parameters
                    )


class TestSVGRendering(unittest.TestCase):

    """Verify SVG normalization and PNG rasterization."""

    def test_render_svg_uses_white_background(self):
        """Verify SVG normalization and opaque white background."""

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'width="200" height="100"></svg>'
        )

        # Create valid PNG bytes for dimension verification.

        with Image.new("RGB", (100, 50), "white") as image:

            with BytesIO() as buffer:

                image.save(buffer, format="PNG")

                expected_png = buffer.getvalue()

        with patch.object(
            pp.resvg_py,
            "svg_to_bytes",
            return_value=expected_png
        ) as mock_render:

            result = pp.render_svg_to_png(
                svginput=svg,
                width=100,
                height=50
            )

        mock_render.assert_called_once()

        arguments = mock_render.call_args.kwargs

        self.assertEqual(
            arguments["background"],
            "white"
        )

        # Dimensions are now defined by the SVG canvas,
        # not by external rasterizer arguments.

        self.assertNotIn("width", arguments)
        self.assertNotIn("height", arguments)

        root = ET.fromstring(
            arguments["svg_string"]
        )

        self.assertEqual(root.get("width"), "100")
        self.assertEqual(root.get("height"), "50")

        # Preserve the original SVG coordinate system.

        viewbox = [
            float(value)
            for value in root.get("viewBox").split()
        ]

        self.assertEqual(
            viewbox,
            [0.0, 0.0, 200.0, 100.0]
        )

        self.assertEqual(
            root.get("preserveAspectRatio"),
            "xMidYMid meet"
        )

        # Preserve the original PNG bytes.

        self.assertIsInstance(result, bytes)
        self.assertEqual(result, expected_png)

    def test_render_svg_real_rasterization(self):
        """Verify real rasterization and opaque pixel values."""

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'viewBox="0 0 100 100">'
            '<rect x="0" y="0" width="50" height="100" '
            'fill="black"/>'
            '</svg>'
        )

        png_bytes = pp.render_svg_to_png(
            svginput=svg,
            width=100,
            height=100
        )

        self.assertIsInstance(png_bytes, bytes)

        self.assertTrue(
            png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        )

        with Image.open(BytesIO(png_bytes)) as image:

            self.assertEqual(image.format, "PNG")
            self.assertEqual(image.size, (100, 100))

            rgba = image.convert("RGBA")

            pixels = list(rgba.getdata())

            # Half the image must be black.

            self.assertEqual(
                pixels.count((0, 0, 0, 255)),
                5000
            )

            # The remaining half must be opaque white.

            self.assertEqual(
                pixels.count((255, 255, 255, 255)),
                5000
            )

            self.assertTrue(
                all(pixel[3] == 255 for pixel in pixels)
            )

    def test_render_svg_exact_canvas_dimensions(self):
        """Guarantee exact PNG dimensions across engraving scales."""

        for staff_height in [
            7.0,
            8.0,
            9.0,
            10.0,
            12.0
        ]:

            with self.subTest(staff_height=staff_height):

                vw, vh, pw, ph = (
                    pp.calculate_engraving_dimensions(
                        215.9,
                        279.4,
                        staff_height,
                        150
                    )
                )

                svg = (
                    '<svg xmlns="http://www.w3.org/2000/svg" '
                    f'viewBox="0 0 {vw} {vh}">'
                    f'<rect width="{vw}" height="{vh}" '
                    'fill="black"/>'
                    '</svg>'
                )

                png_bytes = pp.render_svg_to_png(
                    svg,
                    pw,
                    ph
                )

                with Image.open(BytesIO(png_bytes)) as image:

                    self.assertEqual(
                        image.size,
                        (1275, 1650)
                    )

    def test_render_svg_preserves_proportions(self):
        """Preserve graphical proportions in a different canvas."""

        # A square SVG rendered on a rectangular canvas
        # must remain square and centered.

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'viewBox="0 0 100 100">'
            '<rect width="100" height="100" fill="black"/>'
            '</svg>'
        )

        png_bytes = pp.render_svg_to_png(
            svg,
            200,
            100
        )

        with Image.open(BytesIO(png_bytes)) as image:

            rgb = image.convert("RGB")

            self.assertEqual(
                rgb.size,
                (200, 100)
            )

            # The central square must remain black.

            self.assertEqual(
                rgb.getpixel((100, 50)),
                (0, 0, 0)
            )

            # Both lateral margins must remain white.

            self.assertEqual(
                rgb.getpixel((25, 50)),
                (255, 255, 255)
            )

            self.assertEqual(
                rgb.getpixel((175, 50)),
                (255, 255, 255)
            )

            pixels = list(rgb.getdata())

            self.assertEqual(
                pixels.count((0, 0, 0)),
                10000
            )

            self.assertEqual(
                pixels.count((255, 255, 255)),
                10000
            )

    def test_render_svg_rejects_incorrect_png_dimensions(self):
        """Reject rasterized images with unexpected dimensions."""

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'viewBox="0 0 100 100"/>'
        )

        # Simulate a rasterizer returning an incorrect height.

        with Image.new("RGB", (100, 101), "white") as image:

            with BytesIO() as buffer:

                image.save(buffer, format="PNG")

                invalid_png = buffer.getvalue()

        with patch.object(
            pp.resvg_py,
            "svg_to_bytes",
            return_value=invalid_png
        ):

            with self.assertRaisesRegex(
                RuntimeError,
                "Unexpected PNG dimensions"
            ):

                pp.render_svg_to_png(
                    svg,
                    100,
                    100
                )

    def test_render_svg_rejects_malformed_xml(self):
        """Reject malformed SVG before rasterization."""

        with patch.object(
            pp.resvg_py,
            "svg_to_bytes"
        ) as mock_render:

            with self.assertRaisesRegex(
                RuntimeError,
                "SVG rasterization failed"
            ):

                pp.render_svg_to_png(
                    "<svg",
                    100,
                    100
                )

            mock_render.assert_not_called()


class TestInkAmount(unittest.TestCase):

    """Verify weighted ink coverage and physical normalization."""

    def test_ink_amount_weighted_coverage(self):
        """Verify continuous ink coverage and MRU normalization."""

        pixels = [
            (0, 0, 0),
            (64, 64, 64),
            (128, 128, 128),
            (192, 192, 192),
            (255, 255, 255),
        ]

        png_bytes = make_png(pixels)

        with (
            patch.object(pp.verovio, "toolkit") as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=png_bytes
            ),
            patch.object(pp.time, "sleep") as mock_sleep
        ):

            toolkit = mock_toolkit.return_value

            toolkit.loadData.return_value = True
            toolkit.getPageCount.return_value = 1

            toolkit.renderToSVG.return_value = (
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'viewBox="0 0 5 1"/>'
            )

            result = measure_ink(
                mru_count=2,
                rasterization_dpi=150
            )

        # Expected fractional ink coverage.

        expected_coverage = (
            1.0
            + 191 / 255
            + 127 / 255
            + 63 / 255
        )

        # Convert pixel coverage to square millimeters.

        expected_area = (
            expected_coverage
            * (25.4 / 150) ** 2
        )

        expected_ink = expected_area / 2

        self.assertAlmostEqual(
            result,
            expected_ink,
            places=12
        )

        mock_sleep.assert_called_once_with(
            pp.PAGE_PROCESSING_DELAY
        )

    def test_ink_amount_multiple_pages(self):
        """Accumulate weighted ink area across all rendered pages."""

        page_one = make_png([
            (0, 0, 0),
            (0, 0, 0),
            (128, 128, 128),
            (255, 255, 255),
        ])

        page_two = make_png([
            (0, 0, 0),
            (0, 0, 0),
            (0, 0, 0),
            (192, 192, 192),
        ])

        with (
            patch.object(pp.verovio, "toolkit") as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                side_effect=[page_one, page_two]
            ) as mock_render,
            patch.object(pp.time, "sleep") as mock_sleep
        ):

            toolkit = mock_toolkit.return_value

            toolkit.loadData.return_value = True
            toolkit.getPageCount.return_value = 2

            toolkit.renderToSVG.return_value = (
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'viewBox="0 0 4 1"/>'
            )

            result = measure_ink(
                mru_count=5,
                rasterization_dpi=150
            )

        # Equivalent ink coverage across both pages.

        expected_coverage = (
            2.0 + 127 / 255
            + 3.0 + 63 / 255
        )

        expected_ink = (
            expected_coverage
            * (25.4 / 150) ** 2
            / 5
        )

        self.assertAlmostEqual(
            result,
            expected_ink,
            places=12
        )

        self.assertEqual(
            toolkit.renderToSVG.call_args_list,
            [call(1), call(2)]
        )

        self.assertEqual(mock_render.call_count, 2)

        self.assertEqual(
            mock_sleep.call_args_list,
            [
                call(pp.PAGE_PROCESSING_DELAY),
                call(pp.PAGE_PROCESSING_DELAY)
            ]
        )

    def test_ink_amount_white_background(self):
        """Verify that white pixels contribute no ink area."""

        png_bytes = make_png([
            (255, 255, 255),
            (255, 255, 255),
            (255, 255, 255),
            (255, 255, 255),
        ])

        with (
            patch.object(pp.verovio, "toolkit") as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=png_bytes
            ),
            patch.object(pp.time, "sleep")
        ):

            toolkit = mock_toolkit.return_value

            toolkit.loadData.return_value = True
            toolkit.getPageCount.return_value = 1

            toolkit.renderToSVG.return_value = (
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'viewBox="0 0 4 1"/>'
            )

            result = measure_ink(mru_count=1)

        self.assertAlmostEqual(
            result,
            0.0,
            places=12
        )

    def test_ink_amount_physical_dpi_normalization(self):
        """Verify physical area equivalence across rasterization DPI."""

        results = {}

        for dpi in [100, 150, 200, 300]:

            with self.subTest(dpi=dpi):

                # The number of black pixels increases
                # quadratically with rasterization resolution.

                pixel_count = (dpi // 50) ** 2

                png_bytes = make_png(
                    [(0, 0, 0)] * pixel_count
                )

                with (
                    patch.object(
                        pp.verovio,
                        "toolkit"
                    ) as mock_toolkit,
                    patch.object(
                        pp,
                        "render_svg_to_png",
                        return_value=png_bytes
                    ),
                    patch.object(pp.time, "sleep")
                ):

                    toolkit = mock_toolkit.return_value

                    toolkit.loadData.return_value = True
                    toolkit.getPageCount.return_value = 1

                    toolkit.renderToSVG.return_value = (
                        '<svg xmlns="http://www.w3.org/2000/svg" '
                        'viewBox="0 0 100 100"/>'
                    )

                    result = measure_ink(
                        mru_count=1,
                        rasterization_dpi=dpi
                    )

                results[dpi] = result

                # The physical area must remain constant.

                expected_area = (25.4 / 50) ** 2

                self.assertAlmostEqual(
                    result,
                    expected_area,
                    places=12
                )

        for dpi in [150, 200, 300]:

            self.assertAlmostEqual(
                results[dpi],
                results[100],
                places=12
            )

    def test_ink_amount_zero_mru(self):
        """Return zero Ink Amount for non-positive MRU counts."""

        png_bytes = make_png([
            (0, 0, 0),
            (0, 0, 0),
        ])

        for mru_count in [0, -1]:

            with self.subTest(mru_count=mru_count):

                with (
                    patch.object(
                        pp.verovio,
                        "toolkit"
                    ) as mock_toolkit,
                    patch.object(
                        pp,
                        "render_svg_to_png",
                        return_value=png_bytes
                    ),
                    patch.object(
                        pp.time,
                        "sleep"
                    ) as mock_sleep
                ):

                    configure_mock_toolkit(mock_toolkit)

                    result = measure_ink(
                        mru_count=mru_count
                    )

                self.assertEqual(result, 0.0)

                mock_sleep.assert_called_once_with(
                    pp.PAGE_PROCESSING_DELAY
                )


class TestInkAmountExport(unittest.TestCase):

    """Verify PNG export and in-memory score processing."""

    def test_ink_amount_single_page_export(self):
        """Verify direct export of a real rasterized score."""

        rendered_pngs = []

        original_render = pp.render_svg_to_png

        def capture_render(svg, width, height):
            """Capture the original rasterized PNG bytes."""

            png = original_render(svg, width, height)

            rendered_pngs.append(png)

            return png

        with tempfile.TemporaryDirectory() as temp_dir:

            output_path = (
                Path(temp_dir) / "rendered" / "score.png"
            )

            self.assertFalse(output_path.parent.exists())

            with (
                patch.object(
                    pp,
                    "render_svg_to_png",
                    side_effect=capture_render
                ) as mock_render,
                patch.object(
                    pp.time,
                    "sleep"
                ) as mock_sleep
            ):

                result = measure_ink(
                    score=SIMPLE_SCORE,
                    mru_count=2,
                    output_image_path=str(output_path)
                )

            # Verify the scientific result.

            self.assertTrue(math.isfinite(result))
            self.assertGreater(result, 0.0)

            # Verify rasterization and processing delay.

            mock_render.assert_called_once()

            mock_sleep.assert_called_once_with(
                pp.PAGE_PROCESSING_DELAY
            )

            self.assertEqual(len(rendered_pngs), 1)

            # Verify destination directory creation.

            self.assertTrue(output_path.parent.is_dir())
            self.assertTrue(output_path.is_file())

            # Verify exact preservation of the rasterized PNG.

            self.assertEqual(
                output_path.read_bytes(),
                rendered_pngs[0]
            )

            with Image.open(output_path) as image:

                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (1275, 1650))

                self.assertEqual(
                    image.convert("RGBA")
                    .getchannel("A")
                    .getextrema(),
                    (255, 255)
                )

            # Only the requested PNG must be created.

            self.assertEqual(
                list(Path(temp_dir).rglob("*.png")),
                [output_path]
            )

    def test_ink_amount_without_disk_writes(self):
        """Process a real multipage score entirely in memory."""

        initial_files = set(
            MUSICXML_TEST_DIR.rglob("*")
        )

        with (
            patch.object(
                pp,
                "render_svg_to_png",
                wraps=pp.render_svg_to_png
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep,
            patch.object(
                pp,
                "open",
                create=True,
                side_effect=AssertionError(
                    "Unexpected direct file operation"
                )
            ) as mock_open,
            patch(
                "tempfile.NamedTemporaryFile",
                side_effect=AssertionError(
                    "Unexpected temporary file creation"
                )
            ) as mock_tempfile
        ):

            result = measure_ink(
                score=LONG_SCORE,
                mru_count=4,
                staff_height_mm=10.0,
                output_image_path=None
            )

        self.assertTrue(math.isfinite(result))
        self.assertGreater(result, 0.0)

        # The fixture must produce two rendered pages.

        self.assertEqual(mock_render.call_count, 2)

        # No direct output or temporary PNG files are allowed.

        mock_open.assert_not_called()
        mock_tempfile.assert_not_called()

        # One delay must occur after each processed page.

        self.assertEqual(
            mock_sleep.call_args_list,
            [
                call(pp.PAGE_PROCESSING_DELAY),
                call(pp.PAGE_PROCESSING_DELAY)
            ]
        )

        # The permanent fixture directory must remain unchanged.

        self.assertEqual(
            set(MUSICXML_TEST_DIR.rglob("*")),
            initial_files
        )

    def test_ink_amount_multiple_pages_export(self):
        """Verify direct PNG export of a real multipage score."""

        rendered_pngs = []

        original_render = pp.render_svg_to_png

        def capture_render(svg, width, height):
            """Capture each rasterized page in memory."""

            png = original_render(svg, width, height)

            rendered_pngs.append(png)

            return png

        with tempfile.TemporaryDirectory() as temp_dir:

            output_path = (
                Path(temp_dir) / "rendered" / "score.png"
            )

            with (
                patch.object(
                    pp,
                    "render_svg_to_png",
                    side_effect=capture_render
                ) as mock_render,
                patch.object(
                    pp.time,
                    "sleep"
                ) as mock_sleep
            ):

                result = measure_ink(
                    score=LONG_SCORE,
                    mru_count=5,
                    staff_height_mm=10.0,
                    output_image_path=str(output_path)
                )

            # Verify the scientific result.

            self.assertTrue(math.isfinite(result))
            self.assertGreater(result, 0.0)

            # Verify that both pages were rasterized.

            self.assertEqual(mock_render.call_count, 2)
            self.assertEqual(len(rendered_pngs), 2)

            # Each processed page must trigger one delay.

            self.assertEqual(
                mock_sleep.call_args_list,
                [
                    call(pp.PAGE_PROCESSING_DELAY),
                    call(pp.PAGE_PROCESSING_DELAY)
                ]
            )

            expected_paths = []

            for page_number, expected_png in enumerate(
                rendered_pngs,
                start=1
            ):

                page_path = (
                    output_path.parent
                    / f"score_page{page_number}.png"
                )

                expected_paths.append(page_path)

                # Verify file creation and byte preservation.

                self.assertTrue(page_path.is_file())

                self.assertEqual(
                    page_path.read_bytes(),
                    expected_png
                )

                # Verify physical rasterization dimensions.

                with Image.open(page_path) as image:

                    self.assertEqual(image.format, "PNG")

                    self.assertEqual(
                        image.size,
                        (1275, 1650)
                    )

            # The rendered pages must contain different content.

            self.assertNotEqual(
                rendered_pngs[0],
                rendered_pngs[1]
            )

            # Multipage export must not create an unnumbered PNG.

            self.assertFalse(output_path.exists())

            # Verify that only the expected files were created.

            self.assertEqual(
                sorted(Path(temp_dir).rglob("*.png")),
                sorted(expected_paths)
            )


class TestInkAmountErrors(unittest.TestCase):

    """Verify error handling during score rasterization."""

    def test_ink_amount_invalid_svg_dimensions(self):
        """Reject non-positive and non-finite SVG dimensions."""

        invalid_dimensions = [
            ("0", "100"),
            ("100", "0"),
            ("-100", "100"),
            ("100", "-100"),
            ("inf", "100"),
            ("100", "inf"),
            ("-inf", "100"),
            ("100", "-inf"),
            ("nan", "100"),
            ("100", "nan"),
        ]

        for width, height in invalid_dimensions:

            with self.subTest(width=width, height=height):

                svg = (
                    '<svg xmlns="http://www.w3.org/2000/svg" '
                    f'width="{width}" height="{height}"/>'
                )

                with (
                    patch.object(
                        pp.verovio,
                        "toolkit"
                    ) as mock_toolkit,
                    patch.object(
                        pp,
                        "render_svg_to_png"
                    ) as mock_render,
                    patch.object(
                        pp.time,
                        "sleep"
                    ) as mock_sleep
                ):

                    configure_mock_toolkit(
                        mock_toolkit,
                        svg=svg
                    )

                    with self.assertRaisesRegex(
                        ValueError,
                        "Invalid SVG dimensions for page 1"
                    ):

                        measure_ink(mru_count=2)

                    mock_render.assert_not_called()
                    mock_sleep.assert_not_called()

    def test_ink_amount_missing_svg_dimensions(self):
        """Reject SVG pages without identifiable dimensions."""

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg"/>'
        )

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png"
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            configure_mock_toolkit(
                mock_toolkit,
                svg=svg
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "Could not determine SVG dimensions for page 1"
            ):

                measure_ink(mru_count=2)

            mock_render.assert_not_called()
            mock_sleep.assert_not_called()

    def test_ink_amount_intermediate_page_failure(self):
        """Reject incomplete multipage ink measurements."""

        valid_png = make_png([
            (0, 0, 0),
            (0, 0, 0),
            (255, 255, 255),
            (255, 255, 255),
        ])

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                side_effect=[
                    valid_png,
                    b"Invalid PNG content",
                    valid_png
                ]
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit,
                page_count=3
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "Failed to analyze ink for page 2"
            ):

                measure_ink(mru_count=2)

            # Processing must stop at the failed page.

            self.assertEqual(
                toolkit.renderToSVG.call_args_list,
                [call(1), call(2)]
            )

            self.assertEqual(
                mock_render.call_count,
                2
            )

            # Only the successfully processed first page
            # must trigger the processing delay.

            mock_sleep.assert_called_once_with(
                pp.PAGE_PROCESSING_DELAY
            )

    def test_ink_amount_invalid_png(self):
        """Reject invalid PNG content during ink analysis."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=b"Invalid PNG content"
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            configure_mock_toolkit(mock_toolkit)

            with self.assertRaisesRegex(
                RuntimeError,
                "Failed to analyze ink for page 1"
            ):

                measure_ink(mru_count=2)

            mock_render.assert_called_once()
            mock_sleep.assert_not_called()

    def test_ink_amount_render_failure(self):
        """Reject failed SVG-to-PNG rasterization."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                side_effect=RuntimeError(
                    "Simulated rasterization failure"
                )
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            configure_mock_toolkit(mock_toolkit)

            with self.assertRaisesRegex(
                RuntimeError,
                "Failed to render page 1 to PNG"
            ):

                measure_ink(mru_count=2)

            mock_render.assert_called_once()
            mock_sleep.assert_not_called()

    def test_ink_amount_no_renderable_pages(self):
        """Reject scores without renderable pages."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png"
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit,
                page_count=0
            )

            with self.assertRaisesRegex(
                RuntimeError,
                "Verovio did not generate any renderable pages"
            ):

                measure_ink(mru_count=2)

            toolkit.renderToSVG.assert_not_called()
            mock_render.assert_not_called()
            mock_sleep.assert_not_called()


class TestInkAmountIntegration(unittest.TestCase):
    """Verify complete Ink Amount processing with real scores."""

    def measure_with_dimensions(self, **parameters):
        """Measure ink and capture actual rasterized page dimensions."""

        dimensions = []

        original_render = pp.render_svg_to_png

        def capture_render(svg, width, height):

            png = original_render(svg, width, height)

            with Image.open(BytesIO(png)) as image:

                dimensions.append(image.size)

            return png

        with (
            patch.object(
                pp,
                "render_svg_to_png",
                side_effect=capture_render
            ),
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            result = measure_ink(**parameters)

        self.assertTrue(math.isfinite(result))
        self.assertGreater(result, 0.0)

        self.assertGreater(len(dimensions), 0)

        self.assertEqual(
            mock_sleep.call_args_list,
            [call(pp.PAGE_PROCESSING_DELAY)]
            * len(dimensions)
        )

        return result, dimensions

    def test_complete_musicxml_corpus(self):
        """Process every permanent MusicXML fixture."""

        scores = [
            SIMPLE_SCORE,
            RHYTHM_SCORE,
            CHROMATIC_SCORE,
            TWO_STAVES_SCORE,
            MULTIPLE_PARTS_SCORE,
            LANDSCAPE_SCORE,
            MISSING_PAGE_SIZE_SCORE,
            CUSTOM_PAGE_SCORE,
            LONG_SCORE,
        ]

        for score in scores:

            with self.subTest(score=score):

                part_name = (
                    "Violin"
                    if score == MULTIPLE_PARTS_SCORE
                    else "Piano"
                )

                result, dimensions = (
                    self.measure_with_dimensions(
                        score=score,
                        part_name=part_name
                    )
                )

                self.assertEqual(
                    dimensions,
                    [(1275, 1650)]
                )

    def test_standardized_page_size_equivalence(self):
        """Ignore original page metadata in standardized mode."""

        results = []

        for score in [
            SIMPLE_SCORE,
            LANDSCAPE_SCORE,
            MISSING_PAGE_SIZE_SCORE,
        ]:

            with self.subTest(score=score):

                result, dimensions = (
                    self.measure_with_dimensions(
                        score=score,
                        use_original_page_size=False
                    )
                )

                self.assertEqual(
                    dimensions,
                    [(1275, 1650)]
                )

                results.append(result)

        # These fixtures contain equivalent musical content
        # but different original page metadata.

        for result in results[1:]:

            self.assertAlmostEqual(
                result,
                results[0],
                places=9
            )

    def test_original_musicxml_page_dimensions(self):
        """Render scores using their original physical page size."""

        references = {
            SIMPLE_SCORE: (1275, 1650),
            RHYTHM_SCORE: (1240, 1754),
            CHROMATIC_SCORE: (1358, 1801),
            TWO_STAVES_SCORE: (1275, 1650),
            MULTIPLE_PARTS_SCORE: (1240, 1754),
            LANDSCAPE_SCORE: (1754, 1240),
            CUSTOM_PAGE_SCORE: (1476, 1890),
            LONG_SCORE: (1275, 1650),
        }

        for score, expected in references.items():

            with self.subTest(score=score):

                part_name = (
                    "Violin"
                    if score == MULTIPLE_PARTS_SCORE
                    else "Piano"
                )

                result, dimensions = (
                    self.measure_with_dimensions(
                        score=score,
                        part_name=part_name,
                        use_original_page_size=True
                    )
                )

                for size in dimensions:

                    self.assertEqual(
                        size,
                        expected
                    )

    def test_standard_page_formats(self):
        """Render a real score using all standard page formats."""

        references = {
            "letter": (1275, 1650),
            "a4": (1240, 1754),
            "music": (1358, 1801),
            "legal": (1275, 2100),
            "a3": (1754, 2480),
        }

        for name, expected in references.items():

            with self.subTest(page_size=name):

                width, height = pp.STANDARD_PAGE_SIZES[name]

                result, dimensions = (
                    self.measure_with_dimensions(
                        page_width_mm=width,
                        page_height_mm=height,
                        use_original_page_size=False
                    )
                )

                self.assertEqual(
                    dimensions,
                    [expected]
                )

    def test_custom_page_format(self):
        """Render a real score using custom physical dimensions."""

        result, dimensions = (
            self.measure_with_dimensions(
                page_width_mm=250.0,
                page_height_mm=320.0,
                use_original_page_size=False
            )
        )

        self.assertEqual(
            dimensions,
            [(1476, 1890)]
        )

    def test_original_page_size_fallback(self):
        """Use the configured fallback when page metadata is absent."""

        output = StringIO()

        with redirect_stdout(output):

            fallback_result, fallback_dimensions = (
                self.measure_with_dimensions(
                    score=MISSING_PAGE_SIZE_SCORE,
                    use_original_page_size=True,
                    page_width_mm=210.0,
                    page_height_mm=297.0
                )
            )

        standard_result, standard_dimensions = (
            self.measure_with_dimensions(
                score=MISSING_PAGE_SIZE_SCORE,
                use_original_page_size=False,
                page_width_mm=210.0,
                page_height_mm=297.0
            )
        )

        self.assertEqual(
            fallback_dimensions,
            [(1240, 1754)]
        )

        self.assertEqual(
            fallback_dimensions,
            standard_dimensions
        )

        self.assertAlmostEqual(
            fallback_result,
            standard_result,
            places=9
        )

        self.assertIn(
            "fallback",
            output.getvalue().lower()
        )

    def test_unsupported_original_page_size_fallback(self):
        """Use fallback dimensions for unsupported original sizes."""

        output = StringIO()

        # Simulate original dimensions exceeding operational limits.

        with (
            patch.object(
                pp,
                "extract_musicxml_page_size",
                return_value=(10000.0, 10000.0)
            ),
            redirect_stdout(output)
        ):

            fallback_result, fallback_dimensions = (
                self.measure_with_dimensions(
                    use_original_page_size=True,
                    page_width_mm=210.0,
                    page_height_mm=297.0
                )
            )

        standard_result, standard_dimensions = (
            self.measure_with_dimensions(
                use_original_page_size=False,
                page_width_mm=210.0,
                page_height_mm=297.0
            )
        )

        self.assertEqual(
            fallback_dimensions,
            [(1240, 1754)]
        )

        self.assertEqual(
            fallback_dimensions,
            standard_dimensions
        )

        self.assertAlmostEqual(
            fallback_result,
            standard_result,
            places=9
        )

        self.assertIn(
            "fallback",
            output.getvalue().lower()
        )

    def test_real_rasterization_dpi_stability(self):
        """Verify approximate ink area stability across supported DPI."""

        results = []

        references = {
            100: (850, 1100),
            150: (1275, 1650),
            200: (1700, 2200),
            300: (2550, 3300),
        }

        for dpi, expected in references.items():

            with self.subTest(dpi=dpi):

                result, dimensions = (
                    self.measure_with_dimensions(
                        rasterization_dpi=dpi
                    )
                )

                self.assertEqual(
                    dimensions,
                    [expected]
                )

                results.append(result)

        mean = sum(results) / len(results)

        variance = (
            sum(
                (value - mean) ** 2
                for value in results
            )
            / len(results)
        )

        coefficient_of_variation = (
            math.sqrt(variance)
            / mean
        )

        # Allow up to 1% variation across supported resolutions.

        self.assertLess(
            coefficient_of_variation,
            0.01
        )

    def test_real_staff_height_variation(self):
        """Change engraving scale without changing PNG dimensions."""

        results = []

        for staff_height in [5.0, 7.0, 9.0]:

            with self.subTest(staff_height=staff_height):

                result, dimensions = (
                    self.measure_with_dimensions(
                        staff_height_mm=staff_height
                    )
                )

                self.assertEqual(
                    dimensions,
                    [(1275, 1650)]
                )

                results.append(result)

        # Larger staff heights should increase ink area
        # for this controlled musical fixture.

        self.assertLess(results[0], results[1])
        self.assertLess(results[1], results[2])

    def test_real_multipage_engraving(self):
        """Verify pagination changes without changing page dimensions."""

        result_small, dimensions_small = (
            self.measure_with_dimensions(
                score=LONG_SCORE,
                staff_height_mm=7.0
            )
        )

        result_large, dimensions_large = (
            self.measure_with_dimensions(
                score=LONG_SCORE,
                staff_height_mm=10.0
            )
        )

        self.assertEqual(
            dimensions_small,
            [(1275, 1650)]
        )

        self.assertEqual(
            dimensions_large,
            [(1275, 1650), (1275, 1650)]
        )

    def test_real_mru_normalization(self):
        """Verify MRU normalization using real musical notation."""

        results = []

        for mru_count in [1, 2, 4, 8]:

            with self.subTest(mru_count=mru_count):

                result, dimensions = (
                    self.measure_with_dimensions(
                        mru_count=mru_count
                    )
                )

                results.append(
                    result * mru_count
                )

        # Recover the same total ink area independently
        # of the MRU denominator.

        for result in results[1:]:

            self.assertAlmostEqual(
                result,
                results[0],
                places=9
            )

    def test_verovio_initialization_order(self):
        """Configure Verovio before loading the MusicXML document."""

        png_bytes = make_png([
            (0, 0, 0),
            (255, 255, 255),
        ])

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=png_bytes
            ),
            patch.object(pp.time, "sleep")
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit
            )

            result = measure_ink()

        method_names = [
            entry[0]
            for entry in toolkit.method_calls
        ]

        self.assertLess(
            method_names.index("setOptions"),
            method_names.index("loadData")
        )

        self.assertLess(
            method_names.index("loadData"),
            method_names.index("getPageCount")
        )

        toolkit.setOptions.assert_called_once()
        toolkit.loadData.assert_called_once()

        options = toolkit.setOptions.call_args.args[0]

        self.assertEqual(options["pageWidth"], 2221)
        self.assertEqual(options["pageHeight"], 2874)
        self.assertEqual(options["unit"], pp.VEROVIO_UNIT)

        self.assertFalse(options["adjustPageWidth"])
        self.assertFalse(options["adjustPageHeight"])

        self.assertTrue(options["svgViewBox"])


class TestVerovioInitialization(unittest.TestCase):

    """Verify explicit Verovio initialization and font resources."""

    def setUp(self):

        self.png_bytes = make_png([
            (0, 0, 0),
            (255, 255, 255),
        ])

    def test_toolkit_explicit_initialization(self):
        """Disable automatic font initialization."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=self.png_bytes
            ),
            patch.object(pp.time, "sleep")
        ):

            configure_mock_toolkit(mock_toolkit)

            result = measure_ink()

        mock_toolkit.assert_called_once_with(False)

        self.assertGreater(result, 0.0)

    def test_resource_directory_resolution(self):
        """Resolve font resources relative to the Verovio package."""

        expected_resource_dir = (
            Path(pp.verovio.__file__).resolve().parent
            / "data"
        )

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=self.png_bytes
            ),
            patch.object(pp.time, "sleep")
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit
            )

            measure_ink()

        toolkit.setResourcePath.assert_called_once_with(
            str(expected_resource_dir)
        )

    def test_resources_loaded_before_musicxml(self):
        """Initialize font resources before engraving and loading."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png",
                return_value=self.png_bytes
            ),
            patch.object(pp.time, "sleep")
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit
            )

            measure_ink()

        method_names = [
            entry[0]
            for entry in toolkit.method_calls
        ]

        expected_sequence = [
            "setResourcePath",
            "setOptions",
            "loadData",
            "getPageCount",
            "renderToSVG",
        ]

        positions = [
            method_names.index(name)
            for name in expected_sequence
        ]

        self.assertEqual(
            positions,
            sorted(positions)
        )

        toolkit.setResourcePath.assert_called_once()

    def test_resource_initialization_failure(self):
        """Stop processing when font resources cannot be loaded."""

        with (
            patch.object(
                pp.verovio,
                "toolkit"
            ) as mock_toolkit,
            patch.object(
                pp,
                "render_svg_to_png"
            ) as mock_render,
            patch.object(
                pp.time,
                "sleep"
            ) as mock_sleep
        ):

            toolkit = configure_mock_toolkit(
                mock_toolkit
            )

            toolkit.setResourcePath.return_value = False

            with self.assertRaisesRegex(
                RuntimeError,
                "Verovio failed to initialize font resources"
            ):

                measure_ink()

        toolkit.setResourcePath.assert_called_once()

        toolkit.setOptions.assert_not_called()

        toolkit.loadData.assert_not_called()

        toolkit.getPageCount.assert_not_called()

        toolkit.renderToSVG.assert_not_called()

        mock_render.assert_not_called()

        mock_sleep.assert_not_called()


class TestVerovioThreading(unittest.TestCase):

    """Verify real Verovio rendering from secondary threads."""

    def test_ink_amount_from_worker_thread(self):
        """Calculate Ink Amount outside the main thread."""

        def worker():

            self.assertIsNot(
                current_thread(),
                main_thread()
            )

            return measure_ink(
                score=SIMPLE_SCORE,
                mru_count=1
            )

        with ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="PyRIM-Test"
        ) as executor:

            future = executor.submit(worker)

            result = future.result()

        self.assertTrue(
            math.isfinite(result)
        )

        self.assertGreater(
            result,
            0.0
        )

    def test_ink_amount_thread_equivalence(self):
        """Preserve Ink Amount independently of the execution thread."""

        scores = [
            SIMPLE_SCORE,
            RHYTHM_SCORE,
            TWO_STAVES_SCORE,
            LONG_SCORE,
        ]

        parameters = {
            "mru_count": 10,
            "use_original_page_size": False,
            "page_width_mm": 215.9,
            "page_height_mm": 279.4,
            "staff_height_mm": 7.0,
            "rasterization_dpi": 150,
        }

        with ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="PyRIM-Test"
        ) as executor:

            for score in scores:

                with self.subTest(score=score):

                    # Calculate Ink Amount in the main thread.

                    main_result = measure_ink(
                        score=score,
                        **parameters
                    )

                    # Calculate Ink Amount in a secondary thread.

                    future = executor.submit(
                        measure_ink,
                        score=score,
                        **parameters
                    )

                    worker_result = future.result()

                    # Verify that both measurements are valid.

                    self.assertTrue(
                        math.isfinite(main_result)
                    )

                    self.assertTrue(
                        math.isfinite(worker_result)
                    )

                    self.assertGreater(
                        main_result,
                        0.0
                    )

                    self.assertGreater(
                        worker_result,
                        0.0
                    )

                    # Verify numerical equivalence.

                    self.assertAlmostEqual(
                        main_result,
                        worker_result,
                        places=9
                    )

if __name__ == "__main__":
    unittest.main()
