"""Makes the add-on's plain modules and the build script importable in tests."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The appModules folder comes last, because its code.py would hide Python's own code module.
for folder in (ROOT, ROOT / "addon", ROOT / "addon" / "appModules"):
    if str(folder) not in sys.path:
        sys.path.append(str(folder))
