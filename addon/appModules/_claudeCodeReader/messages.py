# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""Tells the messages in the Claude panel apart by their labels, and numbers them.

This module has no NVDA imports, so it can be tested without NVDA.
"""

import enum
from collections.abc import Callable, Iterable
from typing import TypeVar

T = TypeVar("T")

_STEP_PREFIX = "Claude, "


class Kind(enum.Enum):
	TEXT = "text from Claude"
	OUTPUT = "output of a command the user ran"
	STEP = "tool step"
	THINKING = "folded line that says Claude was thinking"
	NOTICE = "notice from the extension"


_KINDS = {
	"Claude": Kind.TEXT,
	"Command output": Kind.OUTPUT,
	"Claude, thinking": Kind.THINKING,
	"Claude Code": Kind.NOTICE,
}


def classify(name: str) -> Kind | None:
	"""The kind of message with this label, or None if it is not one of Claude's."""
	if name in _KINDS:
		return _KINDS[name]
	return Kind.STEP if name.startswith(_STEP_PREFIX) else None


def isCounted(kind: Kind | None, everything: bool) -> bool:
	if everything:
		return kind is not None
	return kind in (Kind.TEXT, Kind.OUTPUT)


def stepName(name: str) -> str | None:
	"""The part of a label after "Claude, ", such as the name of the tool."""
	return name.removeprefix(_STEP_PREFIX) if name.startswith(_STEP_PREFIX) else None


def outermost(spans: list[tuple[int, int]]) -> list[int]:
	"""The indexes of the spans that are not inside another one. Spans are in document order."""
	indexes = []
	end = -1
	for index, (spanStart, spanEnd) in enumerate(spans):
		if spanStart >= end:
			indexes.append(index)
			end = spanEnd
	return indexes


def nthMessage(
	newestFirst: Iterable[T],
	number: int,
	everything: bool,
	nameOf: Callable[[T], str],
) -> T | None:
	"""Message number 1 is the newest one that counts. Reads no more names than it needs."""
	for item in newestFirst:
		if isCounted(classify(nameOf(item)), everything):
			number -= 1
			if number == 0:
				return item
	return None
