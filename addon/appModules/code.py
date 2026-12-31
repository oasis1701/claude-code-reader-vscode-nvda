# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""App module for Visual Studio Code. Adds to the one in NVDA and keeps what that one does."""

import functools
import weakref

import addonHandler
import api
import config
import controlTypes
import inputCore
import speech
import ui
from logHandler import log
from NVDAObjects.IAccessible.chromium import Document
from nvdaBuiltin.appModules.code import AppModule as BuiltinAppModule
from nvdaBuiltin.appModules.code import VSCodeDocument
from scriptHandler import script

from ._claudeCodeReader.panel import LOG_NAME, ClaudeDocument, ClaudeVBuf, rootWindow
from ._claudeCodeReader.speechText import splitForSpeech
from ._claudeCodeReader.status import projectName

addonHandler.initTranslation()

CONFIG_SECTION = "claudeCodeReader"
config.conf.spec[CONFIG_SECTION] = {"countEverything": "boolean(default=true)"}

NUMBER_KEYS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0")
"""The keys for message 1, the newest, to message 10."""
SWITCH_KEY = "kb:control+shift+-"
STATUS_KEY = "kb:control+shift+d"
"""Outside the panel this opens Run and Debug, which does no harm. Don't use control+shift+q. It
closed VS Code for a user, although VS Code lists no shortcut on it.
"""

# Translators: The category of this add-on's commands in the Input Gestures dialog.
SCRIPT_CATEGORY = _("Claude Code Reader for VS Code")

PASSING_ROLES = frozenset(
	{
		controlTypes.Role.DOCUMENT,
		controlTypes.Role.WINDOW,
		controlTypes.Role.PANE,
		controlTypes.Role.FRAME,
		controlTypes.Role.APPLICATION,
		controlTypes.Role.UNKNOWN,
	},
)
"""The focus can touch these for a moment on its way back to the Claude panel."""


def _countsEverything() -> bool:
	return config.conf[CONFIG_SECTION]["countEverything"]


def _sayNotReady() -> None:
	# Translators: Spoken when NVDA has not finished loading the Claude panel, or it is changing.
	ui.message(_("Claude panel not ready"))


def _saysWhenNotReady(function):
	"""For scripts. If the message is gone or changes too fast, tells the user."""

	@functools.wraps(function)
	def wrapper(self, gesture):
		try:
			function(self, gesture)
		except LookupError:
			_sayNotReady()

	return wrapper


def _findPanel(gesture) -> ClaudeVBuf | None:
	"""The Claude panel with the focus. Outside it, the key goes to VS Code and this returns None."""
	focus = api.getFocusObject()
	document = focus.treeInterceptor
	if isinstance(document, ClaudeVBuf):
		if not document.isReady:
			# It may be the Claude panel, so don't let VS Code act on the key.
			_sayNotReady()
			return None
		if document.isClaudePanel():
			return document
	log.info(f"{LOG_NAME}: no Claude panel here, key goes to VS Code")
	gesture.send()
	return None


def _findMessage(panel: ClaudeVBuf, number: int):
	"""Finds a message, or tells the user that there is none."""
	item = panel.findMessage(number, _countsEverything())
	if item:
		return item
	if panel.hasOlderMessages():
		# Translators: Spoken when a message exists but the panel has not loaded it.
		text = _("Message {number} is not loaded")
	else:
		# Translators: Spoken when the conversation has fewer messages than the number asked for.
		text = _("No message {number}")
	ui.message(text.format(number=number))
	return None


def _makeReadScript(number: int, key: str):
	@_saysWhenNotReady
	def script_readMessage(self, gesture):
		panel = _findPanel(gesture)
		item = panel and _findMessage(panel, number)
		if not item:
			return
		pieces = splitForSpeech(panel.messageText(item, _countsEverything()))
		if not pieces:
			# Translators: Spoken when a message holds nothing to read, such as only an image.
			ui.message(_("Message {number} has no text").format(number=number))
		for piece in pieces:
			speech.speakText(piece)

	script_readMessage.__name__ = f"script_readMessage{number}"
	return script(
		# Translators: Describes a command in the Input Gestures dialog. Number 1 is the newest message.
		description=_("Read Claude message {number}, counting from the newest").format(number=number),
		category=SCRIPT_CATEGORY,
		gesture=f"kb:control+{key}",
		speakOnDemand=True,
	)(script_readMessage)


def _makeMoveScript(number: int, key: str):
	@_saysWhenNotReady
	def script_moveToMessage(self, gesture):
		panel = _findPanel(gesture)
		item = panel and _findMessage(panel, number)
		if item:
			panel.moveToMessage(item)

	script_moveToMessage.__name__ = f"script_moveToMessage{number}"
	return script(
		# Translators: Describes a command in the Input Gestures dialog. Number 1 is the newest message.
		description=_("Move to Claude message {number}, counting from the newest").format(number=number),
		category=SCRIPT_CATEGORY,
		gesture=f"kb:control+shift+{key}",
		speakOnDemand=True,
	)(script_moveToMessage)


class AppModule(BuiltinAppModule):
	waitingPanels: "tuple[weakref.ref[ClaudeVBuf], ...]" = ()
	"""The Claude panels that the user left in browse mode. Each VS Code window can have one."""

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		inputCore.decide_executeGesture.register(self._onGesture)

	def terminate(self):
		inputCore.decide_executeGesture.unregister(self._onGesture)
		super().terminate()

	def _getWaitingPanels(self) -> list[ClaudeVBuf]:
		return [panel for ref in self.waitingPanels if (panel := ref()) and panel.guard.isWaiting]

	def _onGesture(self, gesture) -> bool:
		# This runs for every key in every program, so it only looks at attributes.
		if not getattr(gesture, "isModifier", False):
			for panel in self._getWaitingPanels():
				if panel.guard.keyPressed():
					log.info(f"{LOG_NAME}: stopped keeping the place, a key was pressed")
		return True

	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		super().chooseNVDAObjectOverlayClasses(obj, clsList)
		if Document in clsList and VSCodeDocument not in clsList:
			clsList.insert(0, ClaudeDocument)

	def event_gainFocus(self, obj, nextHandler):
		# If the focus settles elsewhere in the window, a later visit to the panel is not a return.
		for panel in self._getWaitingPanels():
			if (
				obj.treeInterceptor is not panel
				and obj.role not in PASSING_ROLES
				and rootWindow(obj) == rootWindow(panel.rootNVDAObject)
			):
				log.info(f"{LOG_NAME}: stopped keeping the place, focus settled on {obj.role!r} outside the panel")
				panel.guard.cancel()
		nextHandler()

	# NVDA collects scripts from the class body, so they are made here and not added later.
	for _number, _key in enumerate(NUMBER_KEYS, 1):
		locals()[f"script_readMessage{_number}"] = _makeReadScript(_number, _key)
		locals()[f"script_moveToMessage{_number}"] = _makeMoveScript(_number, _key)
	del _number, _key

	@script(
		# Translators: Describes a command in the Input Gestures dialog.
		description=_("Switch message numbers between text only and everything"),
		category=SCRIPT_CATEGORY,
		gesture=SWITCH_KEY,
		speakOnDemand=True,
	)
	def script_switchCounting(self, gesture):
		if not _findPanel(gesture):
			return
		everything = not _countsEverything()
		config.conf[CONFIG_SECTION]["countEverything"] = everything
		# Translators: Spoken when message numbers count tool steps too, or only text from Claude.
		ui.message(_("Everything") if everything else _("Text only"))

	@script(
		# Translators: Describes a command in the Input Gestures dialog.
		description=_("Say the project and how much of the context is used"),
		category=SCRIPT_CATEGORY,
		gesture=STATUS_KEY,
		speakOnDemand=True,
	)
	def script_sayStatus(self, gesture):
		panel = _findPanel(gesture)
		if not panel:
			return
		# Translators: Spoken in place of a project name when NVDA can't find it in the window title.
		project = projectName(api.getForegroundObject().name) or _("Project unknown")
		percent = panel.contextPercent()
		if percent is None:
			# Translators: Spoken after the project name when the Claude panel shows no percentage.
			context = _("context use not shown")
		else:
			# Translators: Spoken after the project name.
			context = _("{percent}% context used").format(percent=percent)
		ui.message(f"{project}, {context}")
