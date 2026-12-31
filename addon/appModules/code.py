# Claude Code Reader, an NVDA add-on
# This file is covered by the GNU General Public License, version 2.
# See the file COPYING.txt for more details.

"""App module for Visual Studio Code. Adds to the one in NVDA and keeps what that one does."""

import weakref

import addonHandler
import controlTypes
import inputCore
from logHandler import log
from NVDAObjects.IAccessible.chromium import Document
from nvdaBuiltin.appModules.code import AppModule as BuiltinAppModule
from nvdaBuiltin.appModules.code import VSCodeDocument

from ._claudeCodeReader.panel import LOG_NAME, ClaudeDocument, ClaudeVBuf, rootWindow

addonHandler.initTranslation()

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


class AppModule(BuiltinAppModule):
	waitingPanel: "weakref.ref[ClaudeVBuf] | None" = None
	"""The Claude panel that the user left in browse mode, if any."""

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		inputCore.decide_executeGesture.register(self._onGesture)

	def terminate(self):
		inputCore.decide_executeGesture.unregister(self._onGesture)
		super().terminate()

	def _getWaitingPanel(self) -> ClaudeVBuf | None:
		panel = self.waitingPanel and self.waitingPanel()
		return panel if panel and panel.guard.isWaiting else None

	def _onGesture(self, gesture) -> bool:
		# This runs for every key in every program, so it only looks at attributes.
		if not getattr(gesture, "isModifier", False) and (panel := self._getWaitingPanel()):
			if panel.guard.keyPressed():
				log.info(f"{LOG_NAME}: stopped keeping the place, a key was pressed")
		return True

	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		super().chooseNVDAObjectOverlayClasses(obj, clsList)
		if Document in clsList and VSCodeDocument not in clsList:
			clsList.insert(0, ClaudeDocument)

	def event_gainFocus(self, obj, nextHandler):
		# If the focus settles elsewhere in the window, a later visit to the panel is not a return.
		panel = self._getWaitingPanel()
		if (
			panel
			and obj.treeInterceptor is not panel
			and obj.role not in PASSING_ROLES
			and rootWindow(obj) == rootWindow(panel.rootNVDAObject)
		):
			log.info(f"{LOG_NAME}: stopped keeping the place, focus settled on {obj.role!r} outside the panel")
			panel.guard.cancel()
		nextHandler()
