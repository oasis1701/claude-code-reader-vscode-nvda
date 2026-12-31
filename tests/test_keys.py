import _path  # noqa: F401

import unittest
from types import SimpleNamespace

import _nvda
from _nvda import Obj, Role

_nvda.install()

from appModules import code  # noqa: E402
from appModules._claudeCodeReader.panel import ClaudeVBuf  # noqa: E402

COPY = [
    SimpleNamespace(command="controlStart", field={"role": Role.BUTTON}),
    "Copy response",
    SimpleNamespace(command="controlEnd", field=None),
]


class KeyTests(unittest.TestCase):
    def setUp(self):
        for log in (_nvda.messages, _nvda.spoken, _nvda.lines):
            log.clear()
        _nvda.conf["claudeCodeReader"]["countEverything"] = False
        self.panel = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        self.panel.passThrough = True
        self.fill(
            ("You", [["A question"]]),
            ("Claude", [["First answer."], ["Second line."], COPY]),
            ("Claude, Bash", [["List files"]]),
            ("Claude", [["Newest answer."], COPY]),
        )
        _nvda.focus = Obj("prompt", Role.EDITABLETEXT, 101)
        _nvda.focus.treeInterceptor = self.panel
        self.app = code.AppModule.__new__(code.AppModule)
        self.sent = 0

    def fill(self, *messages):
        panel = self.panel
        panel.lines, panel.labels, panel.starts, panel.ends, panel.articles = [], {}, {}, {}, []
        for id, (label, lines) in enumerate(messages):
            panel.labels[id], panel.starts[id] = label, len(panel.lines)
            panel.lines += lines
            panel.ends[id] = len(panel.lines)
            panel.articles.append(id)

    def whenArticlesAreListed(self, change):
        """Runs change once, right after NVDA listed the messages."""
        find = self.panel._iterNodesByType

        def findThenChange(nodeType, *args):
            items = find(nodeType, *args)
            if nodeType == "article":
                self.panel._iterNodesByType = find
                items = list(items)
                change()
            return iter(items)

        self.panel._iterNodesByType = findThenChange

    def insertLineAtTop(self):
        self.panel.lines.insert(0, ["More text"])
        for offsets in (self.panel.starts, self.panel.ends):
            for id in offsets:
                offsets[id] += 1

    def press(self, name):
        def send():
            self.sent += 1

        getattr(self.app, "script_" + name)(SimpleNamespace(send=send))

    def test_keys(self):
        gestures = {
            name.removeprefix("script_"): value.gesture
            for name, value in vars(code.AppModule).items()
            if name.startswith("script_")
        }
        expected = {"switchCounting": "kb:control+shift+-", "sayStatus": "kb:control+shift+d"}
        for number, key in enumerate("1234567890", 1):
            expected[f"readMessage{number}"] = f"kb:control+{key}"
            expected[f"moveToMessage{number}"] = f"kb:control+shift+{key}"
        self.assertEqual(gestures, expected)

    def test_read_does_not_move(self):
        self.press("readMessage2")
        self.assertEqual(_nvda.spoken, ["First answer.\nSecond line."])
        self.assertIsNone(self.panel.selection)
        self.assertTrue(self.panel.passThrough)

    def test_long_message_is_spoken_in_pieces(self):
        self.fill(("Claude", [["word " * 1000]]))
        self.press("readMessage1")
        self.assertGreater(len(_nvda.spoken), 1)

    def test_move_turns_on_browse_mode_and_reads_first_line(self):
        self.panel.disableAutoPassThrough = True
        self.press("moveToMessage2")
        self.assertFalse(self.panel.passThrough)
        self.assertFalse(self.panel.disableAutoPassThrough)
        self.assertEqual(_nvda.messages, ["mode reported"])
        self.assertEqual((self.panel.selection.start, self.panel.selection.end), (1, 1))
        self.assertEqual(_nvda.lines, ["First answer."])

    def test_move_in_browse_mode_does_not_report_the_mode(self):
        self.panel.passThrough = False
        self.press("moveToMessage1")
        self.assertEqual(_nvda.messages, [])

    def test_switch_counts_tool_steps(self):
        self.press("switchCounting")
        self.press("readMessage2")
        self.press("switchCounting")
        self.press("readMessage2")
        self.assertEqual(_nvda.messages, ["Everything", "Text only"])
        self.assertEqual(_nvda.spoken, ["Bash\nList files", "First answer.\nSecond line."])

    def test_missing_message(self):
        self.press("readMessage3")
        self.press("moveToMessage10")
        self.assertEqual(_nvda.messages, ["No message 3", "No message 10"])

    def test_message_that_is_not_loaded(self):
        self.panel.lines.append(["Show older messages"])
        self.panel.buttons = [(len(self.panel.lines) - 1, len(self.panel.lines))]
        self.press("readMessage3")
        self.assertEqual(_nvda.messages, ["Message 3 is not loaded"])

    def test_message_without_text(self):
        self.fill(("Claude", [COPY]))
        self.press("readMessage1")
        self.assertEqual(_nvda.messages, ["Message 1 has no text"])

    def test_step_whose_text_is_all_in_a_button(self):
        self.press("switchCounting")
        self.fill(("Claude, Bash", [COPY]))
        self.press("readMessage1")
        self.assertEqual(_nvda.spoken, ["Bash\nCopy response"])

    def test_nested_article_is_not_counted(self):
        self.panel.articles.insert(2, "nested")
        self.panel.labels["nested"], self.panel.starts["nested"], self.panel.ends["nested"] = "Claude", 2, 3
        self.press("readMessage2")
        self.assertEqual(_nvda.spoken, ["First answer.\nSecond line."])

    def test_newest_message_is_read_when_text_above_it_changes(self):
        self.whenArticlesAreListed(self.insertLineAtTop)
        self.press("readMessage1")
        self.assertEqual(_nvda.spoken, ["Newest answer."])

    def test_move_uses_the_current_position(self):
        self.whenArticlesAreListed(self.insertLineAtTop)
        self.press("moveToMessage1")
        self.assertEqual(_nvda.lines, ["Newest answer."])

    def test_search_starts_again_when_a_message_was_replaced(self):
        def replace():
            self.fill(("Claude", [["First answer."]]), ("Claude", [["Rewritten answer."]]))
            for table in (self.panel.labels, self.panel.starts, self.panel.ends):
                table["new"] = table.pop(1)
            self.panel.articles = [0, "new"]

        self.whenArticlesAreListed(replace)
        self.press("readMessage1")
        self.assertEqual(_nvda.spoken, ["Rewritten answer."])

    def test_unreadable_message_is_not_skipped_silently(self):
        del self.panel.labels[3]
        self.press("readMessage1")
        self.assertEqual((_nvda.messages, _nvda.spoken), (["Claude panel not ready"], []))

    def test_everything_is_the_default(self):
        self.assertEqual(_nvda.conf.spec["claudeCodeReader"], {"countEverything": "boolean(default=true)"})

    def addButton(self, text):
        self.panel.lines.append([text])
        self.panel.buttons.append((len(self.panel.lines) - 1, len(self.panel.lines)))

    def test_status(self):
        self.addButton("7% context used, see usage or compact")
        self.press("sayStatus")
        self.assertEqual(_nvda.messages, ["my project, 7% context used"])

    def test_status_without_the_context_number(self):
        self.addButton("Send")
        self.press("sayStatus")
        self.assertEqual(_nvda.messages, ["my project, context use not shown"])

    def test_status_without_a_project(self):
        self.addButton("7% context used, see usage or compact")
        title, _nvda.foreground.name = _nvda.foreground.name, "Something else"
        self.addCleanup(setattr, _nvda.foreground, "name", title)
        self.press("sayStatus")
        self.assertEqual(_nvda.messages, ["Project unknown, 7% context used"])

    def test_keys_go_to_vs_code_elsewhere(self):
        _nvda.focus.treeInterceptor = None
        self.press("readMessage1")
        other = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        other.names = {"edit": ["Search"], "region": []}
        _nvda.focus.treeInterceptor = other
        self.press("moveToMessage1")
        self.press("switchCounting")
        self.press("sayStatus")
        self.assertEqual(self.sent, 4)
        self.assertEqual(_nvda.messages + _nvda.spoken, [])

    def test_panel_that_is_still_loading(self):
        self.panel.isReady = False
        self.press("readMessage1")
        self.assertEqual((self.sent, _nvda.messages), (0, ["Claude panel not ready"]))

    def test_loading_document_without_focus_in_the_prompt_box(self):
        # After NVDA restarts, the focus can be on the document while it loads.
        self.panel = _nvda.focus.treeInterceptor = ClaudeVBuf(Obj("doc", Role.DOCUMENT, 101))
        self.panel.isReady = False
        _nvda.focus.name = ""
        self.press("sayStatus")
        self.assertEqual((self.sent, _nvda.messages), (0, ["Claude panel not ready"]))

    def test_nothing_is_sent_to_vs_code_from_the_panel(self):
        for name in ("readMessage1", "readMessage9", "moveToMessage1", "switchCounting"):
            self.press(name)
        self.assertEqual(self.sent, 0)


if __name__ == "__main__":
    unittest.main()
