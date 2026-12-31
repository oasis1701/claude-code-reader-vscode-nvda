# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""The browse mode document for web content in VS Code, with extras for the Claude panel."""

import time
import weakref

import api
import controlTypes
import speech
import winUser
from logHandler import log
from NVDAObjects.IAccessible.chromium import ChromeVBuf, Document
from virtualBuffers import VBufStorage_findMatch_word

from .placeGuard import PlaceGuard

PROMPT_NAME = "Message input"
CONVERSATION_NAME = "Claude Code session"
LOG_NAME = "Claude Code Reader"


def rootWindow(obj) -> int:
	"""The handle of the top-level window that holds this object, or 0 if it has none."""
	handle = getattr(obj, "windowHandle", None)
	return winUser.getAncestor(handle, winUser.GA_ROOT) if handle else 0


def nodeName(item) -> str:
	"""The accessible name of a quick navigation item, or "" if it has none or is gone."""
	try:
		attribs = item.textInfo._getControlFieldAttribs(*item.vbufFieldIdentifier)
	except LookupError:
		return ""
	return attribs.get("name") or ""


class ClaudeVBuf(ChromeVBuf):
	"""Behaves like NVDA's own document, except in the Claude panel."""

	def __init__(self, rootNVDAObject):
		super().__init__(rootNVDAObject)
		self.guard = PlaceGuard()
		self._isKnownPanel = False

	def isClaudePanel(self) -> bool:
		"""Whether this document is a Claude conversation. A document that was one stays one,
		and while Claude writes the names can't always be read.
		"""
		self._isKnownPanel = self._isKnownPanel or self._looksLikeClaudePanel()
		return self._isKnownPanel

	def _looksLikeClaudePanel(self) -> bool:
		if any(nodeName(item) == PROMPT_NAME for item in self._iterNodesByType("edit")):
			return True
		regions = self._iterNodesByAttribs(
			{"IAccessible2::attribute_xml-roles": [VBufStorage_findMatch_word("region")]},
		)
		return any(nodeName(item) == CONVERSATION_NAME for item in regions)

	def leftWindow(self) -> bool:
		"""Whether the focus is now in another top-level window.
		Two VS Code windows share one process, so comparing programs would not be enough.
		"""
		return rootWindow(api.getFocusObject()) != rootWindow(self.rootNVDAObject)

	def event_treeInterceptor_loseFocus(self):
		# NVDA's own classes don't have this event in 2026.3.1, but a later version might.
		inherited = getattr(super(), "event_treeInterceptor_loseFocus", None)
		if inherited:
			inherited()
		self.guard.cancel()
		try:
			if not self.leftWindow():
				return
			if not self.isReady or not self.isClaudePanel():
				log.info(f"{LOG_NAME}: left a document that is not ready or not Claude's, place not kept")
				return
		except Exception:
			# An error here would stop NVDA from handling the focus in the next program.
			log.exception(f"{LOG_NAME}: could not check the panel")
			return
		self.guard.windowLeft(not self.passThrough, self._lastFocusObj)
		if not self.guard.isWaiting:
			log.info(f"{LOG_NAME}: left in focus mode, place not kept")
		else:
			log.info(f"{LOG_NAME}: left in browse mode, keeping the place")
			self.rootNVDAObject.appModule.waitingPanel = weakref.ref(self)

	def event_gainFocus(self, obj, nextHandler):
		if not self._isKnownPanel and obj.role == controlTypes.Role.EDITABLETEXT:
			self._isKnownPanel = obj.name == PROMPT_NAME
		if not self.guard.isWaiting or self.passThrough or not self.isReady:
			return super().event_gainFocus(obj, nextHandler)
		isDocument = obj.role == controlTypes.Role.DOCUMENT
		if not self.guard.shouldKeep(obj, isDocument, time.monotonic()):
			log.info(f"{LOG_NAME}: stopped keeping the place, focus went to {obj.role!r}")
			return super().event_gainFocus(obj, nextHandler)
		# With two windows, the panel in the other one may have been left later than this one.
		self.rootNVDAObject.appModule.waitingPanel = weakref.ref(self)
		# Do what NVDA does when it ignores the focus on return to a document.
		self._enteringFromOutside = False
		self._postGainFocus(obj)
		log.info(f"{LOG_NAME}: kept the place, ignored focus on {obj.role!r}")
		if not isDocument and (notice := self.guard.requestNotice(obj.description)):
			speech.speakText(notice)

	# NVDA's own method has this too. It lets NVDA handle the focus while the document loads.
	event_gainFocus.ignoreIsReady = True

	def _activatePosition(self, obj=None, info=None):
		# With the cursor in the prompt box, NVDA activates the text inside the box, which does
		# nothing. Activate the box, so that Enter turns on focus mode there.
		if obj is None and info is None and self.isClaudePanel():
			focusable = self.currentFocusableNVDAObject
			if focusable.role == controlTypes.Role.EDITABLETEXT:
				obj = focusable
		super()._activatePosition(obj=obj, info=info)


class ClaudeDocument(Document):
	def _get_treeInterceptorClass(self):
		inherited = super()._get_treeInterceptorClass()
		return ClaudeVBuf if inherited is ChromeVBuf else inherited
