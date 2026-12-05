
"""Calculate the Ink Amount indicator from rendered MusicXML notation.

This module extracts selected instrumental parts from MusicXML or MXL
scores, renders their notation using Verovio, and converts SVG pages
to PNG images in memory using the resvg_py library.

Ink Amount is calculated from the equivalent physical area of ink
in the rendered pages, divided by the number of Musical Reading
Units (MRUs).

Ink coverage is estimated continuously from pixel darkness,
accounting for partial pixel coverage introduced by antialiasing.
The accumulated coverage is converted to square millimeters
using the rasterization resolution.

The module also provides configurable physical engraving parameters,
original MusicXML page size extraction, and utilities for optional
storage of rendered score images.
"""


import os
import time
import xml.etree.ElementTree as ET
import zipfile

from io import BytesIO

import numpy as np
import verovio
import resvg_py
from PIL import Image

# --- Page processing configuration ---

# Allow a short pause after processing each rendered page.
PAGE_PROCESSING_DELAY = 0.001


# --- Engraving configuration ---

# Physical conversion constant.
MM_PER_INCH = 25.4

# Standard Verovio engraving unit.
VEROVIO_UNIT = 9.0

# Number of engraving units between the outer lines
# of a conventional five-line staff.
STAFF_HEIGHT_UNITS = 8

# Default physical page dimensions in millimeters.
DEFAULT_PAGE_WIDTH_MM = 215.9
DEFAULT_PAGE_HEIGHT_MM = 279.4

# Default physical staff height in millimeters.
DEFAULT_STAFF_HEIGHT_MM = 7.0

# Default rasterization resolution.
DEFAULT_RASTERIZATION_DPI = 150

# Supported rasterization resolutions.
SUPPORTED_RASTERIZATION_DPI = (100, 150, 200, 300)

# Standard physical page sizes in millimeters.
STANDARD_PAGE_SIZES = {
    "letter": (215.9, 279.4),
    "a4": (210.0, 297.0),
    "music": (230.0, 305.0),
    "legal": (215.9, 355.6),
    "a3": (297.0, 420.0),
}

# --- Operational engraving limits ---

VEROVIO_PAGE_WIDTH_MIN = 100
VEROVIO_PAGE_WIDTH_MAX = 100000

VEROVIO_PAGE_HEIGHT_MIN = 100
VEROVIO_PAGE_HEIGHT_MAX = 60000

# Maximum number of rasterized pixels per page.
MAX_RASTERIZATION_PIXELS = 20_000_000


# --- Validate physical engraving parameters ---

def validate_engraving_parameters(
    page_width_mm: float,
    page_height_mm: float,
    staff_height_mm: float,
    rasterization_dpi: int
) -> None:
    """Validate physical page dimensions and engraving parameters.

    Args:
        page_width_mm (float): Physical page width in millimeters.
        page_height_mm (float): Physical page height in millimeters.
        staff_height_mm (float): Physical height of a five-line staff.
        rasterization_dpi (int): Rasterization resolution.

    Raises:
        ValueError: If any engraving parameter is invalid.
    """

    # --- Validate physical dimensions ---

    dimensions = {
        "Page width": page_width_mm,
        "Page height": page_height_mm,
        "Staff height": staff_height_mm,
    }

    for name, value in dimensions.items():

        if (
            isinstance(value, (bool, np.bool_))
            or not isinstance(
                value,
                (int, float, np.integer, np.floating)
            )
            or not np.isfinite(value)
            or value <= 0
        ):

            raise ValueError(
                f"{name} must be a finite positive number."
            )

    # --- Validate staff height relative to page dimensions ---

    if staff_height_mm >= min(
        page_width_mm,
        page_height_mm
    ):

        raise ValueError(
            "Staff height must be smaller than "
            "both physical page dimensions."
        )

    # --- Validate rasterization resolution ---

    if (
        isinstance(rasterization_dpi, (bool, np.bool_))
        or not isinstance(
            rasterization_dpi,
            (int, np.integer)
        )
        or rasterization_dpi not in SUPPORTED_RASTERIZATION_DPI
    ):

        raise ValueError(
            "Unsupported rasterization DPI. "
            f"Supported values: {SUPPORTED_RASTERIZATION_DPI}."
        )


# --- Calculate engraving and rasterization dimensions ---

def calculate_engraving_dimensions(
    page_width_mm: float,
    page_height_mm: float,
    staff_height_mm: float,
    rasterization_dpi: int
) -> tuple[int, int, int, int]:
    """Calculate Verovio page dimensions and rasterization dimensions.

    Args:
        page_width_mm (float): Physical page width in millimeters.
        page_height_mm (float): Physical page height in millimeters.
        staff_height_mm (float): Physical height of a five-line staff.
        rasterization_dpi (int): Rasterization resolution.

    Returns:
        tuple[int, int, int, int]:
            Verovio page width,
            Verovio page height,
            rasterized image width,
            rasterized image height.

    Raises:
        ValueError: If the physical parameters or calculated
            dimensions exceed supported operational limits.
    """

    # --- Validate physical engraving parameters ---

    validate_engraving_parameters(
        page_width_mm,
        page_height_mm,
        staff_height_mm,
        rasterization_dpi
    )

    # --- Calculate the engraving scale ---

    staff_units = (
        STAFF_HEIGHT_UNITS * VEROVIO_UNIT
    )

    # --- Calculate abstract Verovio page dimensions ---

    width_units = (
        staff_units * float(page_width_mm)
        / float(staff_height_mm)
    )

    height_units = (
        staff_units * float(page_height_mm)
        / float(staff_height_mm)
    )

    if not all(
        np.isfinite(value)
        for value in (width_units, height_units)
    ):

        raise ValueError(
            "Calculated engraving dimensions are not finite."
        )

    verovio_width = round(width_units)
    verovio_height = round(height_units)

    # --- Validate Verovio operational limits ---

    if not (
        VEROVIO_PAGE_WIDTH_MIN
        <= verovio_width
        <= VEROVIO_PAGE_WIDTH_MAX
    ):

        raise ValueError(
            f"Unsupported Verovio page width: {verovio_width}."
        )

    if not (
        VEROVIO_PAGE_HEIGHT_MIN
        <= verovio_height
        <= VEROVIO_PAGE_HEIGHT_MAX
    ):

        raise ValueError(
            f"Unsupported Verovio page height: {verovio_height}."
        )

    # --- Calculate rasterization dimensions ---

    width_pixels = (
        float(page_width_mm)
        / MM_PER_INCH
        * rasterization_dpi
    )

    height_pixels = (
        float(page_height_mm)
        / MM_PER_INCH
        * rasterization_dpi
    )

    if not all(
        np.isfinite(value)
        for value in (width_pixels, height_pixels)
    ):

        raise ValueError(
            "Calculated rasterization dimensions are not finite."
        )

    pixel_width = round(width_pixels)
    pixel_height = round(height_pixels)

    # --- Validate rasterized image dimensions ---

    if pixel_width <= 0 or pixel_height <= 0:

        raise ValueError(
            "Rasterization dimensions must be positive."
        )

    # --- Prevent excessive memory allocation ---

    total_pixels = pixel_width * pixel_height

    if total_pixels > MAX_RASTERIZATION_PIXELS:

        raise ValueError(
            f"Rasterization requires {total_pixels:,} pixels "
            f"per page, exceeding the supported limit of "
            f"{MAX_RASTERIZATION_PIXELS:,} pixels."
        )

    # --- Return the calculated dimensions ---

    return (
        verovio_width,
        verovio_height,
        pixel_width,
        pixel_height
    )


# --- Render SVG notation as PNG ---


def render_svg_to_png(
    svginput: str,
    width: int,
    height: int
) -> bytes:
    """Render an SVG string to PNG bytes using resvg_py.

    Args:
        svginput (str): SVG content to render.
        width (int): Target image width in pixels.
        height (int): Target image height in pixels.

    Returns:
        bytes: Rendered PNG image stored in memory.

    Raises:
        RuntimeError: If SVG normalization or rasterization fails,
            or if the resulting image dimensions are incorrect.

    Notes:
        The SVG canvas is normalized to the requested physical
        rasterization dimensions before rendering.

        The original viewBox is preserved, and uniform scaling
        is used to maintain the proportions of musical notation.

        Rasterization uses an opaque white background and does
        not require subsequent image resizing.
    """

    try:

        # --- Normalize the SVG canvas ---

        svg_root = ET.fromstring(
            svginput
        )

        # Preserve the original coordinate system when the SVG
        # provides explicit dimensions but no viewBox.

        if not svg_root.get("viewBox"):

            original_width = float(
                svg_root.get("width").rstrip("px")
            )

            original_height = float(
                svg_root.get("height").rstrip("px")
            )

            svg_root.set(
                "viewBox",
                f"0 0 {original_width} {original_height}"
            )

        # Set the requested rasterization dimensions.

        svg_root.set(
            "width",
            str(width)
        )

        svg_root.set(
            "height",
            str(height)
        )

        # Preserve the proportions of musical notation.

        svg_root.set(
            "preserveAspectRatio",
            "xMidYMid meet"
        )

        # Serialize the normalized SVG.

        normalized_svg = ET.tostring(
            svg_root,
            encoding="unicode"
        )

        # --- Rasterize the normalized SVG ---

        png_bytes = resvg_py.svg_to_bytes(
            svg_string=normalized_svg,
            background="white"
        )

        # --- Verify the rasterization dimensions ---

        with Image.open(BytesIO(png_bytes)) as image:

            if image.size != (width, height):

                raise ValueError(
                    f"Unexpected PNG dimensions: "
                    f"{image.size}. "
                    f"Expected: {(width, height)}."
                )

        # Return the original rasterized PNG bytes.

        return png_bytes

    except Exception as e:

        raise RuntimeError(
            f"SVG rasterization failed: {e}"
        ) from e


# --- Extract a selected MusicXML instrumental part ---

def extract_part_xml(
    xml_path: str,
    part_name: str = None
):
    """Extract an instrumental part from a MusicXML or MXL score.

    Args:
        xml_path (str): Path to the MusicXML or compressed MXL file.
        part_name (str, optional): Requested instrumental part,
            identified by its part name, instrument name, or part ID.

    Returns:
        str: XML representation of the selected instrumental part,
        or the complete score when no part is requested.

    Notes:
        When the requested part cannot be found, the first
        available part is selected.

        Compressed MXL files are read using the container
        metadata to locate the main MusicXML document.
    """

    # --- Parse MusicXML or compressed MXL ---

    try:

        # Identify compressed MusicXML files by their extension.
        if xml_path.lower().endswith('.mxl'):

            # Open the MXL archive.
            with zipfile.ZipFile(xml_path, 'r') as archive:

                # Retrieve the MusicXML container metadata.
                container = ET.fromstring(
                    archive.read('META-INF/container.xml')
                )

                # Locate the rootfile declaration.
                rootfile = container.find('.//{*}rootfile')

                # Report a missing rootfile declaration.
                if rootfile is None:
                    raise ValueError(
                        "No rootfile found in MXL container."
                    )

                # Retrieve the internal path of the MusicXML document.
                inner_path = rootfile.get('full-path')

                # Report a missing internal document path.
                if not inner_path:
                    raise ValueError(
                        "MXL rootfile has no full-path."
                    )

                # Parse the MusicXML document stored in the archive.
                root = ET.fromstring(
                    archive.read(inner_path)
                )

        else:

            # Parse an uncompressed MusicXML document.
            tree = ET.parse(xml_path)
            root = tree.getroot()

    # --- Handle MusicXML parsing errors ---

    except Exception as e:

        # Preserve the original exception and its underlying cause.
        raise RuntimeError(
            f"Failed to parse MusicXML/MXL: {e}"
        ) from e

    # --- Identify the XML namespace ---

    # Extract the namespace URI when the root element is namespaced.
    if "}" in root.tag:

        ns_uri = root.tag.split("}")[0].strip("{")

        ns = {
            "mxl": ns_uri
        }

    else:

        # Preserve the absence of a namespace.
        ns = {}

    # --- Define namespace-aware XML helpers ---

    def find_child(parent, tag):
        """Find the first matching child using the active namespace.

        Args:
            parent: Parent XML element.
            tag (str): Name of the child element.

        Returns:
            Element or None: First matching element, if found.
        """

        # Search using the namespace prefix when available.
        if ns:

            return parent.find(
                f"mxl:{tag}",
                ns
            )

        # Search without a namespace otherwise.
        return parent.find(tag)

    def find_children(parent, tag):
        """Find all matching children using the active namespace.

        Args:
            parent: Parent XML element.
            tag (str): Name of the child elements.

        Returns:
            list: Matching XML elements.
        """

        # Search using the namespace prefix when available.
        if ns:

            return parent.findall(
                f"mxl:{tag}",
                ns
            )

        # Search without a namespace otherwise.
        return parent.findall(tag)

    def local_name(tag):
        """Return the local element name without its namespace prefix.

        Args:
            tag (str): XML element tag, optionally including a namespace.

        Returns:
            str: Local element name.
        """

        return tag.split("}")[-1]

    # --- Return the complete MusicXML score when no part is requested ---

    # Preserve the complete document when part_name is not specified.
    if not part_name:

        return ET.tostring(
            root,
            encoding="unicode",
            xml_declaration=True
        )

    # --- Locate the MusicXML part list ---

    # Retrieve the part-list element using the namespace-aware helper.
    part_list = find_child(
        root,
        "part-list"
    )

    # Report the absence of the part list.
    if part_list is None:

        raise ValueError(
            "No <part-list> found."
        )

    # --- Collect available instrumental parts ---

    # Initialize the list of parts declared in the MusicXML score.
    available_parts = []

    # Process each score-part element in the part list.
    for score_part in find_children(
        part_list,
        "score-part"
    ):

        # --- Retrieve the part identifier ---

        # Extract the XML part ID, using an empty string if absent.
        current_id = score_part.get(
            "id",
            ""
        )

        # --- Retrieve the part name ---

        # Locate the part-name element.
        part_name_elem = find_child(
            score_part,
            "part-name"
        )

        # Extract and normalize the part name when available.
        if (
            part_name_elem is not None
            and part_name_elem.text
        ):

            current_part_name = (
                part_name_elem.text.strip()
            )

        else:

            current_part_name = ""

        # --- Retrieve the instrument name ---

        # Initialize the instrument name as an empty string.
        current_instrument_name = ""

        # Locate the score-instrument element.
        score_instrument = find_child(
            score_part,
            "score-instrument"
        )

        if score_instrument is not None:

            # Locate the instrument-name element.
            instrument_name_elem = find_child(
                score_instrument,
                "instrument-name"
            )

            # Extract and normalize the instrument name when available.
            if (
                instrument_name_elem is not None
                and instrument_name_elem.text
            ):

                current_instrument_name = (
                    instrument_name_elem.text.strip()
                )

        # --- Store the part information ---

        # Preserve the original identifiers and XML element.
        available_parts.append(
            {
                "id": current_id,
                "part_name": current_part_name,
                "instrument_name": current_instrument_name,
                "element": score_part
            }
        )

    # --- Validate available instrumental parts ---

    # Require at least one score-part declaration in the MusicXML document.
    if not available_parts:

        raise ValueError(
            "No <score-part> elements found."
        )

    # --- Search for the requested instrumental part ---

    # Normalize the requested name for case-insensitive comparison.
    requested = (
        str(part_name)
        .strip()
        .lower()
    )

    # Initialize the selected part.
    target_part = None

    # Compare the requested name with each available part.
    for part in available_parts:

        # Collect the supported identifiers for the current part.
        candidates = [
            part["id"],
            part["part_name"],
            part["instrument_name"]
        ]

        # Normalize identifiers and exclude empty values.
        candidates = [
            str(value).strip().lower()
            for value in candidates
            if value
        ]

        # Select the first part with an exact identifier match.
        if requested in candidates:

            target_part = part
            break

    # --- Handle an unmatched instrumental part ---

    # Select the first available part when the requested part is not found.
    if target_part is None:

        # Collect the available instrumental identifiers for the warning.
        available_names = []

        for part in available_parts:

            # Prefer the part name, followed by the instrument name or ID.
            display_name = (
                part["part_name"]
                or part["instrument_name"]
                or part["id"]
            )

            # Store the part identifier and its display name.
            available_names.append(
                f'{part["id"]}: {display_name}'
            )

        # Report the unavailable part and the fallback selection.
        print(
            f'⚠️ Part "{part_name}" was not found. '
            f'Available parts: {available_names}. '
            f'Falling back to the first part.'
        )

        # Preserve the original fallback behavior.
        target_part = available_parts[0]

    # --- Retrieve the selected MusicXML part identifier ---

    # Preserve the ID associated with the selected score-part.
    selected_part_id = target_part["id"]

    # --- Locate the corresponding MusicXML part ---

    # Initialize the reference to the selected part element.
    target_score_part = None

    # Search the score for the part with the matching XML ID.
    for score_part in find_children(
        root,
        "part"
    ):

        # Select the first part whose ID matches the requested part.
        if score_part.get("id") == selected_part_id:

            target_score_part = score_part
            break

    # Report when the corresponding part element does not exist.
    if target_score_part is None:

        raise ValueError(
            f'Could not find <part id="'
            f'{selected_part_id}"> in the MusicXML.'
        )

    # --- Build the selected-part MusicXML document ---

    # Create a new root element with the original tag and attributes.
    new_root = ET.Element(
        root.tag,
        root.attrib
    )

    # Process the original score-level elements in their existing order.
    for child in root:

        # Retrieve the element name without its XML namespace.
        tag = local_name(child.tag)

        # --- Rebuild the part list ---

        if tag == "part-list":

            # Create a part-list containing the selected instrument.
            new_part_list = ET.SubElement(
                new_root,
                child.tag,
                child.attrib
            )

            new_part_list.append(
                target_part["element"]
            )

        # --- Include the selected instrumental part ---

        elif tag == "part":

            # Include only the part matching the selected XML ID.
            if (
                child.get("id")
                == selected_part_id
            ):

                new_root.append(child)

        # --- Preserve other score-level elements ---

        else:

            # Retain all other elements in their original order.
            new_root.append(child)

    # --- Return the extracted MusicXML document ---

    # Serialize the document using the existing XML output settings.
    return ET.tostring(
        new_root,
        encoding="unicode",
        xml_declaration=True
    )


# --- Extract original MusicXML page dimensions ---

def extract_musicxml_page_size(
    xml_str: str
) -> tuple[float, float] | None:
    """Extract the default physical page size from MusicXML.

    MusicXML page dimensions are expressed in tenths and
    converted to millimeters using the document scaling.

    Args:
        xml_str (str): MusicXML document as an XML string.

    Returns:
        tuple[float, float] | None:
            Physical page width and height in millimeters,
            or None when valid dimensions are unavailable.

    Notes:
        Only the score-wide page layout declared in defaults
        is considered. Page-specific print overrides are not
        applied because PyRIM uses a consistent page size
        throughout each rendered score.
    """

    # --- Parse the MusicXML document ---

    root = ET.fromstring(xml_str)

    # --- Locate the score-wide defaults ---

    defaults = root.find("{*}defaults")

    if defaults is None:
        return None

    # --- Locate scaling and page layout definitions ---

    scaling = defaults.find("{*}scaling")
    page_layout = defaults.find("{*}page-layout")

    if scaling is None or page_layout is None:
        return None

    # --- Retrieve and convert numeric values ---

    try:

        millimeters = float(
            scaling.findtext("{*}millimeters")
        )

        tenths = float(
            scaling.findtext("{*}tenths")
        )

        page_width = float(
            page_layout.findtext("{*}page-width")
        )

        page_height = float(
            page_layout.findtext("{*}page-height")
        )

    except (TypeError, ValueError):

        return None

    # --- Validate the MusicXML scaling and dimensions ---

    values = (
        millimeters,
        tenths,
        page_width,
        page_height
    )

    if not all(
        np.isfinite(value) and value > 0
        for value in values
    ):

        return None

    # --- Convert MusicXML tenths to millimeters ---

    conversion_factor = millimeters / tenths

    width_mm = page_width * conversion_factor
    height_mm = page_height * conversion_factor

    # --- Validate the converted physical dimensions ---

    if not all(
        np.isfinite(value) and value > 0
        for value in (width_mm, height_mm)
    ):

        return None

    # --- Return the original physical page dimensions ---

    return (
        width_mm,
        height_mm
    )


# --- Calculate the Ink Amount indicator ---

def parse_pixels(
    score,
    mru_count,
    direc,
    part_name,
    output_image_path=None,
    *,
    use_original_page_size=False,
    page_width_mm=DEFAULT_PAGE_WIDTH_MM,
    page_height_mm=DEFAULT_PAGE_HEIGHT_MM,
    staff_height_mm=DEFAULT_STAFF_HEIGHT_MM,
    rasterization_dpi=DEFAULT_RASTERIZATION_DPI
):

    """Calculate the equivalent ink area per Musical Reading Unit.

    The selected MusicXML part is rendered using Verovio,
    converted from SVG to PNG in memory using resvg_py,
    and analyzed to estimate its equivalent physical ink area.

    Ink coverage is calculated continuously from pixel darkness
    rather than through binary pixel classification.

    Args:
        score (str): Name of the MusicXML or MXL score file.
        mru_count (int): Total number of Musical Reading Units.
        direc (str): Directory containing the score file.
        part_name (str): Name or identifier of the instrumental
            part to render.
            for compatibility with existing application calls.
        output_image_path (str, optional): Destination path
            for saving rendered score images.
        use_original_page_size (bool, optional): Use the physical
            page dimensions declared in MusicXML when available.
        page_width_mm (float, optional): Standard or fallback
            physical page width in millimeters.
        page_height_mm (float, optional): Standard or fallback
            physical page height in millimeters.
        staff_height_mm (float, optional): Physical height of a
            conventional five-line staff in millimeters.
        rasterization_dpi (int, optional): Rasterization resolution
            in dots per inch.

    Returns:
        float: Equivalent ink area in square millimeters per MRU.
        Returns 0.0 when mru_count is not greater than zero.

    Notes:
        Verovio page dimensions are calculated from the
        physical page size and the requested staff height.

        Rasterization dimensions are calculated independently
        from the physical page size and rasterization DPI.

        SVG canvases are normalized before rasterization to
        ensure the requested image dimensions while preserving
        the proportions of musical notation.

        Each pixel contributes an amount of ink proportional
        to its grayscale darkness:

            coverage = 1 - grayscale / 255

        Equivalent physical ink area is calculated as:

            area = sum(coverage) * (25.4 / DPI) ** 2

        The resulting area is accumulated across all rendered
        pages and divided by the number of MRUs.

        This method reduces sensitivity to rasterization
        resolution and antialiasing without requiring an
        arbitrary grayscale threshold.

        When the original MusicXML page size is requested
        but unavailable or unsupported, the supplied physical
        page dimensions are used as fallback.

        Only successfully processed pages trigger the
        configured page processing delay.
    """


    # --- Initialize ink measurement ---

    # Initialize the total equivalent ink area in square millimeters.
    total_ink_area_mm2 = 0.0

    # --- Construct the score file path ---

    # Retrieve the absolute path of the current working directory.
    local_path = os.path.abspath(
        os.getcwd()
    )

    # Combine the working directory, score directory, and file name.
    score_path = os.path.join(
        local_path,
        direc,
        score
    )

    # --- Extract the selected instrumental part ---

    # Retrieve the MusicXML document for the requested instrument.
    xml_str = extract_part_xml(
        score_path,
        part_name
    )


    # --- Resolve physical page dimensions ---

    # Validate the standard or fallback page configuration.

    dimensions = calculate_engraving_dimensions(
        page_width_mm,
        page_height_mm,
        staff_height_mm,
        rasterization_dpi
    )

    # Retrieve the original MusicXML dimensions when requested.

    if use_original_page_size:

        original_page_size = extract_musicxml_page_size(
            xml_str
        )

        if original_page_size is not None:

            original_width_mm, original_height_mm = (
                original_page_size
            )

            try:

                original_dimensions = (
                    calculate_engraving_dimensions(
                        original_width_mm,
                        original_height_mm,
                        staff_height_mm,
                        rasterization_dpi
                    )
                )

            except ValueError as error:

                print(
                    f"⚠️ Original page size is unsupported "
                    f"for {score}: {error} "
                    f"Using fallback page dimensions."
                )

            else:

                dimensions = original_dimensions

        else:

            print(
                f"⚠️ Original page size unavailable "
                f"for {score}. "
                f"Using fallback page dimensions."
            )

    # --- Unpack the calculated dimensions ---

    (
        verovio_width,
        verovio_height,
        pixel_width,
        pixel_height
    ) = dimensions


    # --- Initialize the Verovio rendering toolkit ---

    # Initialize Verovio with an explicit resource directory.
    # Automatic resource resolution may differ between threads.

    verovio_resource_dir = os.path.join(
        os.path.dirname(os.path.realpath(verovio.__file__)),
        "data"
    )

    tk = verovio.toolkit(False)

    if not tk.setResourcePath(verovio_resource_dir):

        raise RuntimeError(
            "Verovio failed to initialize font resources: "
            f"{verovio_resource_dir}"
        )


    # --- Configure Verovio rendering options ---

    # Configure engraving parameters before loading MusicXML
    # to ensure that pagination and system layout are calculated
    # using the requested page dimensions.

    tk.setOptions(
        {
            # Disable page headers and footers.
            "header": "none",
            "footer": "none",

            # Preserve the standard Verovio engraving unit.
            "unit": VEROVIO_UNIT,

            # Set the calculated engraving page dimensions.
            "pageWidth": verovio_width,
            "pageHeight": verovio_height,

            # Preserve the specified page dimensions.
            "adjustPageWidth": False,
            "adjustPageHeight": False,

            # Preserve system condensation and SVG viewBox settings.
            "condenseNotLastSystem": True,
            "svgViewBox": True
        }
    )

    # --- Load the extracted MusicXML document ---

    if not tk.loadData(xml_str):

        raise RuntimeError(
            "Verovio failed to load "
            "extracted MusicXML."
        )

    # --- Initialize and validate page rendering ---

    # Retrieve the total number of pages generated by Verovio.
    num_pages = tk.getPageCount()

    # Reject scores without renderable pages.
    if num_pages <= 0:

        raise RuntimeError(
            "Verovio did not generate any renderable pages."
        )

    # --- Process rendered score pages ---

    # Process every page generated by Verovio.
    for page_num in range(
        1,
        num_pages + 1
    ):

        # --- Render the current page as SVG ---

        # Retrieve the SVG representation of the current page.
        svg_str = tk.renderToSVG(
            page_num
        )

        # --- Determine SVG dimensions ---

        try:

            # Parse the SVG document.
            svg_root = ET.fromstring(
                svg_str
            )

            # Retrieve the explicit width and height attributes.
            width_attr = svg_root.get(
                "width"
            )

            height_attr = svg_root.get(
                "height"
            )

            # Use explicit dimensions when both are available.
            if (
                width_attr
                and height_attr
            ):

                svg_width = float(
                    width_attr.rstrip("px")
                )

                svg_height = float(
                    height_attr.rstrip("px")
                )

            else:

                # --- Retrieve dimensions from the SVG viewBox ---

                # Use the viewBox when explicit dimensions are unavailable.
                viewbox = svg_root.get(
                    "viewBox"
                )

                if viewbox:

                    # Split the viewBox into its four components.
                    parts = (
                        viewbox
                        .strip()
                        .split()
                    )

                    # Extract its width and height.
                    if len(parts) == 4:

                        svg_width = float(parts[2])
                        svg_height = float(parts[3])

                    else:

                        # Preserve the error for an invalid viewBox.
                        raise ValueError(
                            "Invalid viewBox format."
                        )

                else:

                    # Preserve the error when dimensions are unavailable.
                    raise ValueError(
                        "No width/height or "
                        "viewBox found."
                    )

        # --- Propagate SVG dimension parsing errors ---

        except Exception as e:

            # Reject pages with undetermined SVG dimensions.
            raise RuntimeError(
                f"Could not determine SVG dimensions "
                f"for page {page_num}: {e}"
            ) from e

        # --- Validate SVG dimensions ---

        if (
            not np.isfinite(svg_width)
            or not np.isfinite(svg_height)
            or svg_width <= 0
            or svg_height <= 0
        ):

            raise ValueError(
                f"Invalid SVG dimensions for page {page_num}: "
                f"{svg_width} x {svg_height}"
            )

        # --- Set physical rasterization dimensions ---

        width = pixel_width
        height = pixel_height


        # --- Rasterize the SVG page in memory ---

        try:

            png_bytes = render_svg_to_png(
                svg_str,
                width,
                height
            )

        except Exception as e:

            raise RuntimeError(
                f"Failed to render page {page_num} to PNG: {e}"
            ) from e

        # --- Analyze the rendered PNG image ---

        try:

            # Open the PNG directly from memory.

            with Image.open(BytesIO(png_bytes)) as img:

                # Preserve the RGB conversion.

                img = img.convert("RGB")

                # Convert the image into a NumPy array.

                data = np.array(img)

                # Apply the existing grayscale conversion.

                gray = (
                    0.299 * data[:, :, 0]
                    + 0.587 * data[:, :, 1]
                    + 0.114 * data[:, :, 2]
                )


                # Calculate fractional ink coverage per pixel.

                ink_coverage = 1.0 - gray / 255.0

                # Convert pixel coverage to equivalent ink area
                # in square millimeters.

                ink_area_mm2 = (
                    np.sum(ink_coverage)
                    * (MM_PER_INCH / rasterization_dpi) ** 2
                )

                # Accumulate equivalent ink area across pages.

                total_ink_area_mm2 += ink_area_mm2


        except Exception as e:

            raise RuntimeError(
                f"Failed to analyze ink for page {page_num}: {e}"
            ) from e

        # --- Optionally save the rendered PNG image ---

        if output_image_path:

            # Preserve single-page output naming.

            if num_pages == 1:

                final_path = output_image_path

            else:

                # Append the page number for multi-page scores.

                name, ext = os.path.splitext(
                    output_image_path
                )

                final_path = (
                    f"{name}_page{page_num}{ext}"
                )

            # Prepare the destination directory.

            output_dir = os.path.dirname(
                os.path.abspath(final_path)
            )

            os.makedirs(
                output_dir,
                exist_ok=True
            )

            # Write the original PNG bytes directly to disk.

            with open(final_path, "wb") as png_file:

                png_file.write(png_bytes)

        # --- Allow a short relaxation interval after each page ---

        if PAGE_PROCESSING_DELAY > 0:
            time.sleep(PAGE_PROCESSING_DELAY)

    # --- Calculate the average ink amount per MRU ---

    # Normalize the equivalent ink area by the number of MRUs.
    if mru_count > 0:

        ink_amount = (
            float(total_ink_area_mm2)
            / mru_count
        )

    else:

        # Return zero when no MRUs are available for normalization.
        ink_amount = 0.0

    # Return the normalized ink amount.
    return ink_amount