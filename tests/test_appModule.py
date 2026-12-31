import _path  # noqa: F401

import unittest
from types import SimpleNamespace

import _nvda
from _nvda import Document, Obj, Role, VSCodeDocument

_nvda.install()

from appModules import code  # noqa: E402
from appModules._claudeCodeReader.panel import ClaudeDocument, ClaudeVBuf  # noqa: E402


class AppModuleTests(unittest.TestCase):
    """Windows 101 and 201 are two VS Code windows. Window 301 is another program."""

    def setUp(self):
        self.app = code.AppModule()
        self.addCleanup(self.app.terminate)
        self.first, self.second = self.panelLeftFrom(101), self.panelLeftFrom(201)

    def panelLeftFrom(self, window):
        panel = ClaudeVBuf(Obj(f"doc {window}", Role.DOCUMENT, window))
        panel.rootNVDAObject.appModule = self.app
        panel.event_gainFocus(Obj("prompt", Role.EDITABLETEXT, window), lambda: None)
        _nvda.focus = Obj("elsewhere", Role.BUTTON, 301)
        panel.event_treeInterceptor_loseFocus()
        return panel

    def focusSettles(self, role, window, treeInterceptor=None):
        obj = Obj("control", role, window)
        obj.treeInterceptor = treeInterceptor
        passedOn = []
        self.app.event_gainFocus(obj, lambda: passedOn.append(True))
        self.assertEqual(passedOn, [True])

    def pressKey(self, isModifier=False):
        for handler in _nvda.gestures.handlers:
            self.assertIs(handler(gesture=SimpleNamespace(isModifier=isModifier)), True)

    def waiting(self):
        return [self.first.guard.isWaiting, self.second.guard.isWaiting]

    def test_both_windows_can_wait(self):
        self.assertEqual(self.waiting(), [True, True])

    def test_editor_in_one_window_ends_only_that_guard(self):
        self.focusSettles(Role.EDITABLETEXT, 101)
        self.assertEqual(self.waiting(), [False, True])

    def test_window_and_document_on_the_way_back_do_not_end_the_guard(self):
        self.focusSettles(Role.WINDOW, 101)
        self.focusSettles(Role.DOCUMENT, 101)
        self.assertEqual(self.waiting(), [True, True])

    def test_focus_in_the_panel_does_not_end_the_guard(self):
        self.focusSettles(Role.EDITABLETEXT, 101, self.first)
        self.assertEqual(self.waiting(), [True, True])

    def test_key_ends_the_guard_of_the_panel_the_user_is_in(self):
        self.first.event_gainFocus(Obj("prompt", Role.EDITABLETEXT, 101), lambda: None)
        self.pressKey(isModifier=True)
        self.assertEqual(self.waiting(), [True, True])
        self.pressKey()
        self.assertEqual(self.waiting(), [False, True])

    def test_key_handler_is_removed(self):
        app = code.AppModule()
        count = len(_nvda.gestures.handlers)
        app.terminate()
        self.assertEqual(len(_nvda.gestures.handlers), count - 1)

    def test_only_web_content_gets_the_claude_document(self):
        web, main = [Document], [VSCodeDocument, Document]
        self.app.chooseNVDAObjectOverlayClasses(None, web)
        self.app.chooseNVDAObjectOverlayClasses(None, main)
        self.assertEqual((web, main), ([ClaudeDocument, Document], [VSCodeDocument, Document]))


if __name__ == "__main__":
    unittest.main()
