import _path

import pathlib
import tempfile
import unittest
import zipfile

import build


class BuildTests(unittest.TestCase):
    def test_package_contents(self):
        with tempfile.TemporaryDirectory() as d:
            path = build.build(pathlib.Path(d))
            self.assertRegex(path.name, r"^claudeCodeReader-\d+\.\d+\.\d+\.nvda-addon$")
            with zipfile.ZipFile(path) as package:
                names = package.namelist()
        self.assertIn("manifest.ini", names)
        self.assertIn("appModules/code.py", names)
        self.assertIn("appModules/_claudeCodeReader/placeGuard.py", names)
        self.assertIn("COPYING.txt", names)
        self.assertIn("doc/en/readme.html", names)
        self.assertFalse([n for n in names if "__pycache__" in n or "\\" in n])

    def test_no_personal_paths(self):
        for f in (_path.ROOT / "addon").rglob("*"):
            if f.suffix in (".py", ".ini", ".html"):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"(?i)[a-z]:\\\\?users")


if __name__ == "__main__":
    unittest.main()
