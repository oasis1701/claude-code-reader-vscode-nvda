import _path  # noqa: F401

import unittest

import _nvda
from _nvda import Obj, Role

_nvda.install()

from _claudeCodeReader.panel import ClaudeVBuf  # noqa: E402

WAITING = "Waiting for permission. Shift+Tab goes to the request."


class PanelTests(unittest.TestCase):
    """Windows 101 and 102 belong to one VS Code window. Window 201 is another window."""

    def setUp(self):
        _nvda.spoken.clear()
        _nvda.logged.clear()
        self.panel = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        self.focus("prompt", Role.EDITABLETEXT)
        self.panel.passThrough = False
        self.panel.handledByNVDA.clear()

    def focus(self, id, role, description=None):
        self.panel.event_gainFocus(Obj(id, role, 101, description), lambda: None)

    def leaveTo(self, window):
        _nvda.focus = Obj("elsewhere", Role.BUTTON, window)
        self.panel.event_treeInterceptor_loseFocus()

    def comeBack(self, description=None):
        self.focus("inner doc", Role.DOCUMENT)
        self.focus("prompt", Role.EDITABLETEXT, description)

    def test_return_in_browse_mode_is_hidden_from_nvda(self):
        self.leaveTo(201)
        self.comeBack()
        self.assertEqual(self.panel.handledByNVDA, [])

    def test_return_in_focus_mode_is_left_to_nvda(self):
        self.panel.passThrough = True
        self.leaveTo(201)
        self.comeBack()
        self.assertEqual(self.panel.handledByNVDA, ["inner doc", "prompt"])

    def test_moving_inside_the_window_is_left_to_nvda(self):
        self.leaveTo(102)
        self.comeBack()
        self.assertEqual(self.panel.handledByNVDA, ["inner doc", "prompt"])

    def test_other_web_documents_are_left_to_nvda(self):
        self.panel = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        self.panel.names = {"edit": ["Search"], "region": ["Results"]}
        self.focus("search", Role.EDITABLETEXT)
        self.leaveTo(201)
        self.focus("inner doc", Role.DOCUMENT)
        self.focus("search", Role.EDITABLETEXT)
        self.assertEqual(self.panel.handledByNVDA, ["search", "inner doc", "search"])

    def test_conversation_without_prompt_box_is_a_claude_panel(self):
        self.panel = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        self.panel.names = {"edit": [], "region": ["Claude Code session"]}
        self.assertTrue(self.panel.isClaudePanel())

    def test_other_control_on_return_is_left_to_nvda(self):
        self.leaveTo(201)
        self.focus("inner doc", Role.DOCUMENT)
        self.focus("allow", Role.BUTTON)
        self.assertEqual(self.panel.handledByNVDA, ["allow"])

    def test_waiting_request_is_spoken_once(self):
        self.leaveTo(201)
        self.comeBack(WAITING)
        self.comeBack(WAITING)
        self.assertEqual(_nvda.spoken, [WAITING])

    def test_app_module_can_find_the_waiting_panel(self):
        self.leaveTo(201)
        self.assertIs(self.panel.rootNVDAObject.appModule.waitingPanel(), self.panel)

    def test_focus_without_a_window_counts_as_leaving(self):
        # NVDA raises no event for the new focus if this event fails, so it must cope.
        _nvda.focus = object()
        self.panel.event_treeInterceptor_loseFocus()
        self.assertTrue(self.panel.guard.isWaiting)

    def test_problem_while_leaving_does_not_reach_nvda(self):
        self.panel = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        del self.panel.names
        self.leaveTo(201)
        self.assertFalse(self.panel.guard.isWaiting)

    def test_panel_stays_known_while_its_content_changes(self):
        # Names can't be read for a moment while Claude writes, because the text moves.
        self.assertTrue(self.panel.isClaudePanel())
        self.panel.names = {"edit": [None], "region": [None]}
        self.leaveTo(201)
        self.comeBack()
        self.assertEqual(self.panel.handledByNVDA, [])

    def test_first_focus_makes_the_panel_known(self):
        self.panel.names = {"edit": [None], "region": [None]}
        self.leaveTo(201)
        self.assertTrue(self.panel.guard.isWaiting)

    def test_enter_in_the_prompt_box_activates_the_box(self):
        self.panel.currentFocusableNVDAObject = Obj("prompt", Role.EDITABLETEXT, 101)
        self.panel._activatePosition()
        self.assertEqual(self.panel.activated, "prompt")

    def test_enter_elsewhere_is_left_to_nvda(self):
        self.panel.currentFocusableNVDAObject = Obj("conversation", Role.DOCUMENT, 101)
        self.panel._activatePosition()
        self.assertEqual(self.panel.activated, "text at the cursor")

    def test_enter_on_a_given_object_is_left_to_nvda(self):
        self.panel.currentFocusableNVDAObject = Obj("prompt", Role.EDITABLETEXT, 101)
        self.panel._activatePosition(Obj("link", Role.BUTTON, 101))
        self.assertEqual(self.panel.activated, "link")

    def test_leaving_without_protection_is_logged(self):
        self.panel.passThrough = True
        self.leaveTo(201)
        self.assertEqual(_nvda.logged, ["Claude Code Reader: left in focus mode, place not kept"])

    def test_returning_makes_this_the_waiting_panel_again(self):
        # With two windows, the other panel may have been left later than this one.
        self.leaveTo(201)
        self.panel.rootNVDAObject.appModule.waitingPanel = None
        self.focus("inner doc", Role.DOCUMENT)
        self.assertIs(self.panel.rootNVDAObject.appModule.waitingPanel(), self.panel)

    def test_nvda_still_sends_focus_events_while_loading(self):
        self.assertTrue(ClaudeVBuf.event_gainFocus.ignoreIsReady)


if __name__ == "__main__":
    unittest.main()
