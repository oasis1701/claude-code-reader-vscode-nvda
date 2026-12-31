import _path  # noqa: F401

import unittest

from _claudeCodeReader.placeGuard import PlaceGuard


class PlaceGuardTests(unittest.TestCase):
    def setUp(self):
        self.guard = PlaceGuard()

    def left(self, browseMode=True):
        self.guard.windowLeft(browseMode, "prompt")

    def test_not_waiting_at_first(self):
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.0))

    def test_document_then_prompt_keep_place(self):
        self.left()
        self.assertTrue(self.guard.shouldKeep("doc", True, 10.0))
        self.assertTrue(self.guard.shouldKeep("prompt", False, 10.1))

    def test_repeated_events_keep_place(self):
        self.left()
        for i, (obj, isDoc) in enumerate([("doc", True), ("prompt", False)] * 2):
            self.assertTrue(self.guard.shouldKeep(obj, isDoc, 10.0 + i / 10))

    def test_left_in_focus_mode_is_not_guarded(self):
        self.left(browseMode=False)
        self.assertFalse(self.guard.isWaiting)
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.0))

    def test_other_control_ends_guard(self):
        self.left()
        self.assertTrue(self.guard.shouldKeep("doc", True, 10.0))
        self.assertFalse(self.guard.shouldKeep("allow button", False, 10.1))
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.2))

    def test_guard_ends_after_time(self):
        self.left()
        self.guard.shouldKeep("doc", True, 10.0)
        self.assertFalse(self.guard.shouldKeep("prompt", False, 11.5))
        self.assertFalse(self.guard.isWaiting)

    def test_key_after_return_ends_guard(self):
        self.left()
        self.guard.shouldKeep("prompt", False, 10.0)
        self.assertTrue(self.guard.keyPressed())
        self.assertFalse(self.guard.keyPressed())
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.2))

    def test_key_before_the_prompt_box_gets_focus_keeps_place(self):
        # Seen on 2026-12-30: a key came 10 ms after the document got the focus.
        self.left()
        self.assertTrue(self.guard.shouldKeep("doc", True, 10.0))
        self.assertFalse(self.guard.keyPressed())
        self.assertTrue(self.guard.shouldKeep("prompt", False, 10.09))
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.2))

    def test_key_during_the_comparison_does_no_harm(self):
        # Keys come from another thread, and comparing NVDA objects takes time.
        guard = self.guard

        class Slow:
            def __eq__(self, other):
                guard.keyPressed()
                return True

        self.left()
        guard.shouldKeep("prompt", False, 10.0)
        self.assertFalse(guard.shouldKeep(Slow(), False, 10.1))

    def test_keys_while_away_do_not_end_guard(self):
        self.left()
        self.guard.keyPressed()
        self.assertTrue(self.guard.shouldKeep("prompt", False, 500.0))

    def test_request_notice_once_per_return(self):
        text = "Waiting for permission. Shift+Tab goes to the request."
        self.left()
        self.assertEqual(self.guard.requestNotice(text), text)
        self.assertIsNone(self.guard.requestNotice(text))
        self.left()
        self.assertEqual(self.guard.requestNotice(text), text)

    def test_other_descriptions_are_not_notices(self):
        self.left()
        self.assertIsNone(self.guard.requestNotice("Some hint"))
        self.assertIsNone(self.guard.requestNotice(None))


if __name__ == "__main__":
    unittest.main()
