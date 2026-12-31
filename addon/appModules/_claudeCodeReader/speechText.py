# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""Turns the content of a message into plain text for speech, and splits long text.

This module has no NVDA imports, so it can be tested without NVDA.
"""

import re
from collections.abc import Iterable

MAX_PIECE = 2000
"""Characters in one piece of speech. Some synthesizers crash on very long text."""

_CLASS = "IAccessible2::attribute_class"
_TOOL_CLASS_PREFIX = "toolUse_"
_SENTENCE_END = re.compile(r"[.!?](?=\s)")


def _isToolPart(field: dict) -> bool:
	classes = (field.get(_CLASS) or "").split()
	return any(name.startswith(_TOOL_CLASS_PREFIX) for name in classes)


def plainText(fields: Iterable, skipRoles: frozenset, everything: bool) -> str:
	"""The text in the result of NVDA's getTextWithFields.
	Leaves out controls with these roles, and tool parts unless everything is wanted.
	"""
	text = []
	skipDepth = 0
	for item in fields:
		if isinstance(item, str):
			if not skipDepth:
				text.append(item)
		elif item.command == "controlStart":
			isSkipped = item.field.get("role") in skipRoles or (not everything and _isToolPart(item.field))
			if skipDepth or isSkipped:
				skipDepth += 1
		elif item.command == "controlEnd" and skipDepth:
			skipDepth -= 1
	return "".join(text).strip()


def withStepName(step: str | None, text: str) -> str:
	"""Puts the name of a tool step first, unless the text already starts with it."""
	if not step or text.casefold().startswith(step.casefold()):
		return text
	return f"{step}\n{text}" if text else step


def _cutPosition(text: str, limit: int) -> int:
	"""Where to end the first piece of a text that is longer than the limit."""
	window = text[: limit + 1]
	if (line := window.rfind("\n")) > 0:
		return line
	sentenceEnds = [match.end() for match in _SENTENCE_END.finditer(window)]
	if sentenceEnds:
		return sentenceEnds[-1]
	if (space := window.rfind(" ")) > 0:
		return space
	return limit


def splitForSpeech(text: str, limit: int = MAX_PIECE) -> list[str]:
	"""Splits text at line ends, sentence ends or spaces, in that order of preference."""
	pieces = []
	text = text.strip()
	while len(text) > limit:
		cut = _cutPosition(text, limit)
		pieces.append(text[:cut].rstrip())
		text = text[cut:].lstrip()
	if text:
		pieces.append(text)
	return pieces
