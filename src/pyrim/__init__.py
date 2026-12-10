"""
PyRIM: Readability Index for Music.

Scientific software for analyzing the readability of musical scores.
"""

# Central application version
__version__ = "0.9.0b0"

# Human-readable version
release, beta, beta_number = __version__.partition("b")
major, minor, patch = release.split(".")

VERSION_LABEL = f"v{int(major)}.{int(minor):02d}"

if int(patch) != 0:
    VERSION_LABEL += f".{patch}"

if beta:
    VERSION_LABEL += " beta_open"

APP_VERSION = f"pyRIM {VERSION_LABEL}"