"""Entry point for the PyRIM application."""

import sys
from pathlib import Path

if __name__ == "__main__":
    if not getattr(sys, "frozen", False):
        sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

    from pyrim.app import main

    main()