# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""The browse mode document for web content in VS Code, with extras for the Claude panel."""

import time
import weakref

import api
import browseMode
import controlTypes
import speech
import textInfos
import winUser
from logHandler import log
from NVDAObjects.IAccessible.chromium import ChromeVBuf, Document
from virtualBuffers import VBufStorage_findMatch_word

from .messages import nthMessage, outermost, stepName
from .placeGuard import PlaceGuard
from .speechText import plainText, withStepName

PROMPT_NAME = "Message input"
CONVERSATION_NAME = "Claude Code session"
OLDER_MESSAGES_NAME = "Show older messages"
LOG_NAME = "Claude Code Reader"

BUTTON_ROLES = frozenset({controlTypes.Role.BUTTON, controlTypes.Role.TOGGLEBUTTON})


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

	def findMessage(self, number: int, everything: bool):
		"""The quick navigation item of a message, or None. Number 1 is the newest."""
		articles = list(self._iterNodesByType("article"))
		spans = [(article.textInfo._startOffset, article.textInfo._endOffset) for article in articles]
		newestFirst = (articles[index] for index in reversed(outermost(spans)))
		return nthMessage(newestFirst, number, everything, nodeName)

	def hasOlderMessages(self) -> bool:
		# NVDA stores no name for a button, because its name is its text.
		return any(
			item.textInfo.text.strip() == OLDER_MESSAGES_NAME for item in self._iterNodesByType("button")
		)

	def messageText(self, item, everything: bool) -> str:
		"""The text of a message as it should be spoken."""
		step = stepName(nodeName(item))
		text = self._itemText(item, BUTTON_ROLES, everything)
		if step and not text:
			text = self._itemText(item, frozenset(), everything)
		return withStepName(step, text)

	def _itemText(self, item, skipRoles: frozenset, everything: bool) -> str:
		whole = item.textInfo
		position = whole.copy()
		position.collapse()
		paragraphs = []
		while position.compareEndPoints(whole, "startToEnd") < 0:
			paragraph = position.copy()
			paragraph.expand(textInfos.UNIT_PARAGRAPH)
			if paragraph.compareEndPoints(position, "startToStart") < 0:
				paragraph.setEndPoint(position, "startToStart")
			if paragraph.compareEndPoints(whole, "endToEnd") > 0:
				paragraph.setEndPoint(whole, "endToEnd")
			if paragraph.compareEndPoints(position, "endToStart") <= 0:
				break
			paragraphs.append(plainText(paragraph.getTextWithFields(), skipRoles, everything))
			position = paragraph.copy()
			position.collapse(end=True)
		return "\n".join(filter(None, paragraphs))

	def moveToMessage(self, item) -> None:
		"""Puts the browse mode cursor at the start of a message and reads the first line.
		The item's own moveTo is not used, because it can move the real focus.
		"""
		if self.passThrough:
			self.passThrough = False
			self.disableAutoPassThrough = False
			browseMode.reportPassThrough(self)
		info = item.textInfo.copy()
		info.collapse()
		self.selection = info.copy()
		info.expand(textInfos.UNIT_LINE)
		speech.speakTextInfo(info, unit=textInfos.UNIT_LINE, reason=controlTypes.OutputReason.CARET)


class ClaudeDocument(Document):
	def _get_treeInterceptorClass(self):
		inherited = super()._get_treeInterceptorClass()
		return ClaudeVBuf if inherited is ChromeVBuf else inherited
