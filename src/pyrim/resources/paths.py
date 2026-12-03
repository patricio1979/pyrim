
"""Centralized resource path resolution for PyRIM."""

from pathlib import Path


def resource_path(relative_path: str) -> str:
    """Return the absolute path to a packaged application resource.

    Resolve resources relative to the package's resources directory,
    independently of the current working directory.

    Args:
        relative_path (str): Path relative to the resources directory.

    Returns:
        str: Absolute path to the requested resource.
    """

    return str(Path(__file__).resolve().parent / relative_path)
