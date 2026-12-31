"""Makes the add-on's plain modules and the build script importable in tests."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

for folder in (ROOT, ROOT / "addon" / "appModules"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
