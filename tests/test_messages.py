import _path  # noqa: F401

import unittest

from _claudeCodeReader.messages import Kind, classify, isCounted, nthMessage, outermost, stepName



class MessageTests(unittest.TestCase):
    def test_classify(self):
        cases = {
            "Claude": Kind.TEXT,
            "Command output": Kind.OUTPUT,
            "Claude, Bash": Kind.STEP,
            "Claude, thinking": Kind.THINKING,
            "Claude Code": Kind.NOTICE,
            "You": None,
            "You, queued": None,
            "": None,
            "Claudette": None,
        }
        for name, kind in cases.items():
            with self.subTest(name):
                self.assertEqual(classify(name), kind)

    def test_counted(self):
        self.assertEqual([k for k in Kind if isCounted(k, False)], [Kind.TEXT, Kind.OUTPUT])
        self.assertEqual([k for k in Kind if isCounted(k, True)], list(Kind))
        self.assertFalse(isCounted(None, True))

    def test_step_name(self):
        self.assertEqual(stepName("Claude, Bash"), "Bash")
        self.assertEqual(stepName("Claude, thinking"), "thinking")
        self.assertIsNone(stepName("Claude"))
        self.assertIsNone(stepName("You, queued"))

    def test_nested_articles_are_dropped(self):
        self.assertEqual(outermost([(0, 10), (10, 50), (12, 20), (30, 50), (50, 60)]), [0, 1, 4])

    def test_nth_message(self):
        newest = ["Claude, Bash", "Claude", "You", "Claude, thinking", "Claude", "Claude Code"]
        items = list(enumerate(newest))
        name = lambda item: item[1]
        self.assertEqual(nthMessage(items, 1, False, name)[0], 1)
        self.assertEqual(nthMessage(items, 2, False, name)[0], 4)
        self.assertIsNone(nthMessage(items, 3, False, name))
        self.assertEqual(nthMessage(items, 1, True, name)[0], 0)
        self.assertEqual(nthMessage(items, 5, True, name)[0], 5)

    def test_names_are_read_only_as_needed(self):
        seen = []
        nthMessage(["Claude"] * 100, 2, False, lambda n: seen.append(n) or n)
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
