# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""Decides which focus events to ignore when the user returns to the Claude panel.

NVDA moves its browse mode cursor to a control that gets the focus. When the user returns to
VS Code, the prompt box gets the focus again although the user did nothing, and the place is lost.
This module has no NVDA imports, so it can be tested without NVDA.
"""

KEEP_SECONDS = 1.0
"""How long after the first focus event on return the place is protected."""

REQUEST_MARKER = "Shift+Tab goes to the request."
"""Ends the description of the prompt box while Claude waits for permission or an answer."""


class PlaceGuard:
	def __init__(self):
		self._isWaiting = False
		self._focus: object | None = None
		self._returnedAt: float | None = None
		self._isControlBack = False
		self._isKeyPressed = False
		self._noticeGiven = False

	@property
	def isWaiting(self) -> bool:
		"""True from leaving in browse mode until the guard ends."""
		return self._isWaiting

	def windowLeft(self, browseMode: bool, focus: object | None) -> None:
		"""The user left the window. focus is the control that had the focus in the panel."""
		self.cancel()
		self._isWaiting = browseMode
		self._focus = focus if browseMode else None
		self._noticeGiven = False

	def cancel(self) -> None:
		self._isWaiting = False
		self._focus = None
		self._returnedAt = None
		self._isControlBack = False
		self._isKeyPressed = False

	def shouldKeep(self, obj: object, isDocument: bool, now: float) -> bool:
		"""Whether to ignore this focus event, so that the browse mode cursor stays in place.
		now is a time in seconds from a clock that never goes back.
		"""
		if not self._isWaiting:
			return False
		returnedAt = self._returnedAt
		if returnedAt is None:
			returnedAt = self._returnedAt = now
		isExpected = isDocument or obj == self._focus
		if not self._isWaiting:
			# Comparing objects takes time, and a key ended the guard meanwhile.
			return False
		if not isExpected or now - returnedAt > KEEP_SECONDS:
			self.cancel()
			return False
		if not isDocument:
			self._isControlBack = True
			if self._isKeyPressed:
				# This was the last focus change of the return. The next one belongs to the key.
				self.cancel()
		return True

	def keyPressed(self) -> bool:
		"""A key other than a modifier was pressed, in any program. May run on another thread.
		Keys pressed while the user is away don't matter. After the return, the next focus change
		is probably one the user asked for. A quick user can press a key before the control has
		its focus back, and then that one focus change still has to be ignored.
		Returns whether this ended the guard.
		"""
		if self._returnedAt is None:
			return False
		if not self._isControlBack:
			self._isKeyPressed = True
			return False
		self.cancel()
		return True

	def requestNotice(self, description: str | None) -> str | None:
		"""Returns the description if it says that Claude is waiting, once for each return."""
		if self._noticeGiven or not description or not description.rstrip().endswith(REQUEST_MARKER):
			return None
		self._noticeGiven = True
		return description
