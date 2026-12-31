import _path  # noqa: F401

import unittest

from _claudeCodeReader.status import contextPercent, projectName


class StatusTests(unittest.TestCase):
    def test_project_name(self):
        cases = {
            "Fix the parser - my project - Visual Studio Code": "my project",
            "Fix - the - parser - my-project - Visual Studio Code": "my-project",
            "my project - Visual Studio Code": "my project",
            "Chat - my project - Visual Studio Code [Administrator]": "my project",
            "Chat - my project - Visual Studio Code - Insiders": "my project",
            "Chat - both (Workspace) - Visual Studio Code": "both (Workspace)",
            "Visual Studio Code": None,
            "Notepad": None,
            "": None,
            None: None,
        }
        for title, name in cases.items():
            with self.subTest(title):
                self.assertEqual(projectName(title), name)

    def test_context_percent(self):
        buttons = ["Copy response", "42% context used, see usage or compact", "Send"]
        self.assertEqual(contextPercent(buttons), 42)
        self.assertEqual(contextPercent(["0% context used, click to compact"]), 0)
        self.assertIsNone(contextPercent(["Copy response"]))
        self.assertIsNone(contextPercent([]))


if __name__ == "__main__":
    unittest.main()
