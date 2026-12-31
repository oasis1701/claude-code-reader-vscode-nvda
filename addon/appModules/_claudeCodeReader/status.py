# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""Finds the project name and the context use in text that VS Code and the Claude panel show.

This module has no NVDA imports, so it can be tested without NVDA.
"""

import re
from collections.abc import Iterable

_APP_NAME = re.compile(r" - Visual Studio Code\b.*$")
_CONTEXT = re.compile(r"(\d+)% context used")


def projectName(title: str | None) -> str | None:
	"""The project in the title of a VS Code window, or None if the title has another form.
	By default a title is the tab, the project and the program, with " - " between them. A tab
	name can hold " - " too, so the project is the last part before the program.
	"""
	rest, count = _APP_NAME.subn("", title or "")
	return rest.split(" - ")[-1].strip() or None if count else None


def contextPercent(buttonTexts: Iterable[str]) -> int | None:
	"""The percentage in the text of the panel's context button, or None if there is no such button."""
	for text in buttonTexts:
		if match := _CONTEXT.search(text):
			return int(match[1])
	return None
