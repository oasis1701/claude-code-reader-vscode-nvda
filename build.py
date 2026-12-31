"""Makes the add-on file. Run "python build.py" and look in the dist folder."""

import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
ADDON = ROOT / "addon"


def build(outDir: pathlib.Path) -> pathlib.Path:
	manifest = (ADDON / "manifest.ini").read_text(encoding="utf-8")
	version = re.search(r"^version = (\S+)$", manifest, re.MULTILINE)[1]
	outDir.mkdir(parents=True, exist_ok=True)
	path = outDir / f"claudeCodeReader-{version}.nvda-addon"
	with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as package:
		for file in sorted(ADDON.rglob("*")):
			if file.is_file() and "__pycache__" not in file.parts:
				package.write(file, file.relative_to(ADDON).as_posix())
		package.write(ROOT / "COPYING.txt", "COPYING.txt")
	return path


if __name__ == "__main__":
	print(build(ROOT / "dist"))
