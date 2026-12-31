import _path  # noqa: F401

import unittest
from types import SimpleNamespace

from _claudeCodeReader.speechText import MAX_PIECE, plainText, splitForSpeech, withStepName


def start(role, cls=""):
    return SimpleNamespace(command="controlStart", field={"role": role, "IAccessible2::attribute_class": cls})

END = SimpleNamespace(command="controlEnd", field=None)
FORMAT = SimpleNamespace(command="formatChange", field={})
SKIP = frozenset({"button"})

class SpeechTextTests(unittest.TestCase):
    def test_buttons_are_left_out(self):
        fields = [start("article"), FORMAT, "Hello ", start("link"), "world", END,
                  start("button"), start("graphic"), "Copy", END, END, END]
        self.assertEqual(plainText(fields, SKIP, False), "Hello world")

    def test_only_buttons_gives_empty_text(self):
        self.assertEqual(plainText([start("button"), "Copy", END], SKIP, False), "")

    def test_tool_part_only_in_everything(self):
        fields = ["Text. ", start("section", "a toolUse_uq5aLg"), "ls -la", END]
        self.assertEqual(plainText(fields, SKIP, False), "Text.")
        self.assertEqual(plainText(fields, SKIP, True), "Text. ls -la")

    def test_step_name_first(self):
        self.assertEqual(withStepName("Bash", "List files"), "Bash\nList files")
        self.assertEqual(withStepName("Bash", "Bash List files"), "Bash List files")
        self.assertEqual(withStepName("Bash", ""), "Bash")
        self.assertEqual(withStepName(None, "Hello"), "Hello")

    def test_short_text_is_one_piece(self):
        self.assertEqual(splitForSpeech("One.\nTwo."), ["One.\nTwo."])
        self.assertEqual(splitForSpeech("  \n "), [])

    def test_split_at_lines_then_sentences(self):
        self.assertEqual(splitForSpeech("aaaa\nbbbb\ncccc", 10), ["aaaa\nbbbb", "cccc"])
        self.assertEqual(splitForSpeech("Aaa bb. Ccc dd. Ee.", 10), ["Aaa bb.", "Ccc dd.", "Ee."])

    def test_unbroken_text_is_cut(self):
        pieces = splitForSpeech("x" * 100_000)
        self.assertEqual("".join(pieces), "x" * 100_000)
        self.assertLessEqual(max(map(len, pieces)), MAX_PIECE)


if __name__ == "__main__":
    unittest.main()
