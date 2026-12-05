import PyInstaller.__main__
import sys
import platform
from pathlib import Path

import verovio

# --- Resolve project and package directories ---

PROJECT_ROOT = Path(__file__).resolve().parent

PACKAGE_ROOT = PROJECT_ROOT / "src" / "pyrim"

RESOURCES_ROOT = PACKAGE_ROOT / "resources"

VEROVIO_ROOT = Path(verovio.__file__).resolve().parent


# --- Detect the operating system and architecture ---

SYSTEM = platform.system().lower()

ARCHITECTURE = platform.machine().lower()


# --- Select platform-specific resources ---

if SYSTEM == "darwin":

    ICON_NAME = "pyRIM_icon.icns"

    separator = ":"

    if ARCHITECTURE not in ("arm64", "aarch64", "x86_64", "amd64"):

        raise RuntimeError(
            f"Unsupported macOS architecture: {ARCHITECTURE}"
        )

elif SYSTEM == "windows":

    ICON_NAME = "pyRIM_logo.ico"

    separator = ";"

    if ARCHITECTURE not in ("x86_64", "amd64"):

        raise RuntimeError(
            f"Unsupported Windows architecture: {ARCHITECTURE}"
        )

elif SYSTEM == "linux":

    ICON_NAME = None

    separator = ":"

    if ARCHITECTURE not in ("x86_64", "amd64"):

        raise RuntimeError(
            f"Unsupported Linux architecture: {ARCHITECTURE}"
        )

else:

    raise RuntimeError(
        f"Unsupported operating system: {SYSTEM}"
    )

# --- Build the PyInstaller argument list ---

args = [
    str(PACKAGE_ROOT / "app.py"),

    "--name=PyRIM",

    # Create a directory-based application bundle.
    "--onedir",

    # Build a graphical application without a console.
    "--windowed",
    "--clean",

    # Include the internal Python package.
    f"--paths={PROJECT_ROOT / 'src'}",

    # Define the build and distribution directories.
    f"--workpath={PROJECT_ROOT / 'build'}",
    f"--distpath={PROJECT_ROOT / 'dist'}",
    f"--specpath={PROJECT_ROOT}",
]

# --- Add the platform-specific application icon ---

if ICON_NAME is not None:

    icon_path = RESOURCES_ROOT / "images" / ICON_NAME

    if not icon_path.is_file():

        raise FileNotFoundError(
            f"Application icon not found: {icon_path}"
        )

    args.append(f"--icon={icon_path}")


# --- Define the resource directories to bundle ---

data_folders = [

    # Application images and logos.
    (
        RESOURCES_ROOT / "images",
        "pyrim/resources/images",
    ),

    # Musical terminology and notation thesauri.
    (
        RESOURCES_ROOT / "thesauri",
        "pyrim/resources/thesauri",
    ),

    # Verovio notation rendering resources.
    (
        VEROVIO_ROOT / "data",
        "verovio/data",
    ),
]

# --- Add and validate the required data directories ---

for src, dest in data_folders:

    if not src.is_dir():

        raise FileNotFoundError(
            f"Required resource directory not found: {src}"
        )

    args.append(
        f"--add-data={src}{separator}{dest}"
    )


# --- Include additional scientific library imports ---

hidden_imports = [

    # scikit-learn internal modules.
    "sklearn.utils._typedefs",
    "sklearn.tree._criterion",
    "sklearn.utils._weight_vector",
    "sklearn.utils._openmp_helpers",
    "sklearn.metrics._dist_metrics",

    # SciPy internal modules.
    "scipy.sparse.csgraph._validation",
    "scipy._lib.messagestream",
    "scipy.linalg._fblas",
    "scipy.linalg._flapack",
    "scipy.special._ufuncs_cxx",
]

for module in hidden_imports:

    args.append(f"--hidden-import={module}")

# --- Run PyInstaller ---
print("Running PyInstaller with args:")
print("\n".join(args))
PyInstaller.__main__.run(args)