# Claude Code Reader implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an NVDA add-on that keeps the user's browse mode position in the Claude Code panel when they leave VS Code, and lets them read or jump to any of the last 10 messages with one key.

**Architecture:** An app module named `code` extends NVDA's built-in one. It gives VS Code web documents a subclass of NVDA's Chromium browse mode document, which guards the position and lists the messages. All decisions that don't need NVDA live in three plain Python modules with automated tests.

**Tech stack:** Python as shipped with NVDA 2026, NVDA's add-on API, `unittest` and `zipfile` from the standard library. No dependencies to install.

**Spec:** `docs/superpowers/specs/2026-12-30-claude-code-nvda-addon-design.md`

## Global constraints

- `minimumNVDAVersion` is 2026.1.0 and `lastTestedNVDAVersion` is 2026.3.0.
- Keep everything that NVDA's `source/appModules/code.py` does.
- No personal paths, no network connections, and no reading of Claude's session files.
- License is GPL version 2. English interface, with every spoken string wrapped in `_()` and preceded by a `# Translators:` comment.
- The working name is "Claude Code Reader". The internal name is `claudeCodeReader`.
- The number keys and the switch key do nothing special outside the Claude panel. There they go to VS Code unchanged.
- Moving to a message never calls `setFocus`.
- Never read new replies automatically.
- Never close or restart NVDA, and never install the add-on. The user does both.
- Tell the user plainly what has not been tested.
- Log what the add-on did, never the text of a message.

## Review focus

1. VS Code may send the document and prompt box focus events twice on return. The place must still be kept (Task 1, `test_repeated_events_keep_place`).
2. The user presses Alt+Y or Enter within a second of returning. The prompt box must get focus mode as usual (Task 1, `test_key_after_return_ends_guard`).
3. The user switches between two VS Code windows, which share one process. That counts as leaving (Task 2, `leftWindow` step, and the trial list in Task 3).
4. A message has no readable text, such as an image. NVDA says so and does not stay silent (Task 5, `test_only_buttons_gives_empty_text`, and Task 6).
5. A message has a very long line with no spaces, such as encoded data. It must still be split below the limit (Task 5, `test_unbroken_text_is_cut`).

## File structure

| File | Responsibility |
|------|----------------|
| `addon/manifest.ini` | Add-on metadata |
| `addon/appModules/code.py` | App module with keys, spoken feedback and overlay selection |
| `addon/appModules/_claudeCodeReader/__init__.py` | Empty |
| `addon/appModules/_claudeCodeReader/placeGuard.py` | Decides which focus events to ignore on return (no NVDA imports) |
| `addon/appModules/_claudeCodeReader/messages.py` | Classifies labels and picks message number N (no NVDA imports) |
| `addon/appModules/_claudeCodeReader/speechText.py` | Turns message content into plain text and splits it (no NVDA imports) |
| `addon/appModules/_claudeCodeReader/panel.py` | The browse mode document for the Claude panel |
| `addon/doc/en/readme.html` | User guide shown by NVDA |
| `tests/` | Automated tests |
| `build.py` | Makes `dist/claudeCodeReader-<version>.nvda-addon` |
| `COPYING.txt` | GPL version 2 |

NVDA source for reference is at `https://github.com/nvaccess/nvda/tree/release-2026.3.1/source`.

---

### Task 1: Place guard

**Files:**
- Create: `addon/appModules/_claudeCodeReader/__init__.py`, `addon/appModules/_claudeCodeReader/placeGuard.py`, `.gitignore` (`dist/`, `__pycache__/`)
- Test: `tests/_path.py`, `tests/test_placeGuard.py`

**Interfaces:**
- Produces: `KEEP_SECONDS = 1.0`, `REQUEST_MARKER = "Shift+Tab goes to the request."`, and class `PlaceGuard` with:
  - `isWaiting: bool` (property), true from leaving in browse mode until the guard ends
  - `windowLeft(self, browseMode: bool, focus: object | None) -> None`
  - `shouldKeep(self, obj: object, isDocument: bool, now: float) -> bool`
  - `keyPressed(self) -> None`
  - `cancel(self) -> None`
  - `requestNotice(self, description: str | None) -> str | None`

Rules: `windowLeft` with `browseMode=False` cancels. The first `shouldKeep` call after leaving starts a clock. Until `KEEP_SECONDS` have passed, documents and the object that had focus on leaving are kept. Any other object cancels the guard. `keyPressed` cancels only once the clock has started, because the user also types in other programs while away.

- [ ] **Step 1: Write the failing tests**

`tests/_path.py` inserts the absolute path of `addon/appModules` into `sys.path`. Each test file starts with `import _path`.

```python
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
        self.guard.keyPressed()
        self.assertFalse(self.guard.shouldKeep("prompt", False, 10.2))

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
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `python -m unittest discover -s tests -v`
Expected: an import error for `placeGuard`.

- [ ] **Step 3: Implement `PlaceGuard` in `placeGuard.py`** with the interface and rules above. Compare objects with `==`, because NVDA creates new objects for the same control.

- [ ] **Step 4: Run the tests and see them pass**

Run: `python -m unittest discover -s tests -v`
Expected: 10 tests, OK.

- [ ] **Step 5: Commit** with the message `Add the logic that keeps the place on return`.

---

### Task 2: First add-on file that keeps the place

**Files:**
- Create: `addon/appModules/_claudeCodeReader/panel.py`, `addon/appModules/code.py`, `addon/manifest.ini`, `build.py`, `COPYING.txt`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: `PlaceGuard` from Task 1.
- Produces:
  - `panel.ClaudeVBuf(ChromeVBuf)` with attribute `guard: PlaceGuard` and method `isClaudePanel(self) -> bool`
  - `panel.ClaudeDocument(Document)`
  - `panel.nodeName(item) -> str`, the accessible name of a quick navigation item
  - `code.AppModule`
  - `build.build(outDir: pathlib.Path) -> pathlib.Path`

- [ ] **Step 1: Write the failing build test**

```python
class BuildTests(unittest.TestCase):
    def test_package_contents(self):
        with tempfile.TemporaryDirectory() as d:
            path = build.build(pathlib.Path(d))
            self.assertRegex(path.name, r"^claudeCodeReader-\d+\.\d+\.\d+\.nvda-addon$")
            names = zipfile.ZipFile(path).namelist()
        self.assertIn("manifest.ini", names)
        self.assertIn("appModules/code.py", names)
        self.assertIn("appModules/_claudeCodeReader/placeGuard.py", names)
        self.assertIn("COPYING.txt", names)
        self.assertFalse([n for n in names if "__pycache__" in n or "\\" in n])

    def test_no_personal_paths(self):
        for f in pathlib.Path("addon").rglob("*"):
            if f.suffix in (".py", ".ini", ".html"):
                self.assertNotRegex(f.read_text(encoding="utf-8"), r"(?i)[a-z]:\\\\?users")
```

`tests/_path.py` also adds the repository root to `sys.path`, so that `import build` works. Tests run from the repository root.

- [ ] **Step 2: Run it and see it fail**, with `python -m unittest discover -s tests -v`. Expected: no module named `build`.

- [ ] **Step 3: Write `addon/manifest.ini`, `COPYING.txt` and `build.py`**

```ini
name = claudeCodeReader
summary = "Claude Code Reader"
description = "Keeps your place in the Claude Code panel in Visual Studio Code, and reads or jumps to recent messages with one key."
author = "Claude Code Reader contributors"
version = 0.1.0
minimumNVDAVersion = 2026.1.0
lastTestedNVDAVersion = 2026.3.0
```

`COPYING.txt` is the unmodified text from `https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt`. `build.py` reads the version from the manifest, zips the contents of `addon/` at the archive root, adds `COPYING.txt`, and prints the path when run as a script. The default output folder is `dist`.

- [ ] **Step 4: Write `panel.py`**

`isClaudePanel` returns true if the document has an item of type `"edit"` named `Message input`, or a node whose `xml-roles` contains `region` and whose name is `Claude Code session`. Find nodes with `_iterNodesByType` and `_iterNodesByAttribs`. `nodeName` reads the `name` key from `item.textInfo._getControlFieldAttribs(*item.vbufFieldIdentifier)` and returns `""` if it is missing or the node is gone (`LookupError`).

`ClaudeVBuf` overrides two events:

- `event_treeInterceptor_loseFocus(self)`. Compare the root windows of `self.rootNVDAObject` and `api.getFocusObject()` with `winUser.getAncestor(handle, winUser.GA_ROOT)`, in a helper `leftWindow(self) -> bool`. If the user left the window and `isClaudePanel()` is true, call `guard.windowLeft(not self.passThrough, self._lastFocusObj)`. If they stayed in the window, call `guard.cancel()`. NVDA sets the new focus before this event, so `getFocusObject` is already the new one. The base classes in 2026.3.1 have no such method; call it if a later version has one.
- `event_gainFocus(self, obj, nextHandler)`. If `not self.passThrough` and `guard.shouldKeep(obj, obj.role == controlTypes.Role.DOCUMENT, time.monotonic())`, do what NVDA does when it ignores the event, which is to call `self._postGainFocus(obj)` and return without `nextHandler`. Set `self._enteringFromOutside = False` first. For an object that is not a document, pass `obj.description` to `guard.requestNotice` and speak the result with `speech.speakText`. In every other case call `super()`.

`event_treeInterceptor_gainFocus` stays as it is. NVDA already reads the current line there when the document is in browse mode.

`ClaudeDocument` overrides `_get_treeInterceptorClass`. It returns `ClaudeVBuf` when the inherited value is `ChromeVBuf`, and the inherited value otherwise.

Log one `log.info` line per return, such as `Claude Code Reader: kept place`, and one when the guard ends early, with the role of the object.

- [ ] **Step 5: Write `code.py`**

Start with `from nvdaBuiltin.appModules.code import *` and import `AppModule as BuiltinAppModule` and `VSCodeDocument` from there by name. Call `addonHandler.initTranslation()`.

- `chooseNVDAObjectOverlayClasses` calls `super()`, then inserts `ClaudeDocument` at index 0 if `Document` is in the list and `VSCodeDocument` is not. The main VS Code document must stay blocked.
- `event_gainFocus(self, obj, nextHandler)` ends a waiting guard when the focus settles elsewhere in the same VS Code window. `ClaudeVBuf` stores itself in `self.rootNVDAObject.appModule.waitingPanel` (a `weakref.ref`) when it starts waiting. If that panel is waiting, `obj.treeInterceptor` is a different object, the root windows are the same, and the role is not one of `DOCUMENT`, `WINDOW`, `PANE`, `FRAME`, `APPLICATION` or `UNKNOWN`, call `guard.cancel()`. Always call `nextHandler()`.
- `__init__` registers a handler with `inputCore.decide_executeGesture`, and `terminate` unregisters it. The handler calls `guard.keyPressed()` on the waiting panel unless `gesture.isModifier` is true, and always returns `True`. It runs for every key, so it only reads attributes and makes no COM calls.

- [ ] **Step 6: Run the tests and build**

Run: `python -m unittest discover -s tests -v`, then `python -m compileall -q addon`, then `python build.py`
Expected: 12 tests OK, no compile errors, and `dist/claudeCodeReader-0.1.0.nvda-addon`.

- [ ] **Step 7: Check the API names against NVDA's source.** Download `browseMode.py`, `eventHandler.py`, `inputCore.py` and `virtualBuffers/__init__.py` for both `release-2026.1` and `release-2026.3.1`, and confirm that every NVDA name used in `panel.py` and `code.py` exists in both.

- [ ] **Step 8: Commit** with the message `Keep the browse mode position when returning to VS Code`.

---

### Task 3: User trial of the place guard

This task is a stop. Do not start Task 4 until the user has reported back.

- [ ] **Step 1: Give the user the file and the steps.** Say that the NVDA part has not been tested. Tell them that installing asks for an NVDA restart, and that they choose when. To undo it, they open the NVDA menu with NVDA+N, then Tools, then Add-on store, find Claude Code Reader and remove it.

The trial list:

1. In a Claude conversation, go to the middle of a reply in browse mode. Alt+Tab away and back. NVDA should read the same line, still in browse mode.
2. Do it again, and wait for a new reply while away.
3. Type a few words in the prompt box, Alt+Tab away and back, and keep typing.
4. Return in browse mode, then press E and Enter, and type.
5. Return in browse mode and press Alt+Y at once, and type.
6. Leave in browse mode while Claude is about to ask for permission. On return NVDA should read the line and then say that Claude is waiting.
7. With two VS Code windows open, leave Claude in browse mode, switch to the other window and back.

- [ ] **Step 2: Act on the result.** If the place is lost, ask the user to press NVDA+F1 right after a failed return and copy the log, then use superpowers:systematic-debugging. The likely places to look are the order of focus events and whether `_lastFocusObj` was the prompt box. If it can't be made reliable, stop and discuss it with the user, as the spec says.

- [ ] **Step 3: Record the results** in `docs/trials.md` with the date, versions and what was not tried, and commit.

---

### Task 4: Message list logic

**Files:**
- Create: `addon/appModules/_claudeCodeReader/messages.py`
- Test: `tests/test_messages.py`

**Interfaces:**
- Produces:
  - `class Kind(enum.Enum)` with `TEXT`, `OUTPUT`, `STEP`, `THINKING`, `NOTICE`
  - `classify(name: str) -> Kind | None`
  - `isCounted(kind: Kind | None, everything: bool) -> bool`
  - `stepName(name: str) -> str | None`
  - `outermost(spans: list[tuple[int, int]]) -> list[int]`, the indexes of spans that are not inside another one, for spans in document order
  - `nthMessage(newestFirst: Iterable[T], number: int, everything: bool, nameOf: Callable[[T], str]) -> T | None`

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run them and see them fail**, with `python -m unittest discover -s tests -v`. Expected: an import error for `messages`.
- [ ] **Step 3: Implement `messages.py`** to the interface above.
- [ ] **Step 4: Run the tests and see them pass.** Expected: 18 tests, OK.
- [ ] **Step 5: Commit** with the message `Add message classification and numbering`.

---

### Task 5: Message text for speech

**Files:**
- Create: `addon/appModules/_claudeCodeReader/speechText.py`
- Test: `tests/test_speechText.py`

**Interfaces:**
- Produces:
  - `MAX_PIECE = 2000`
  - `plainText(fields: Iterable, skipRoles: frozenset, everything: bool) -> str`
  - `withStepName(step: str | None, text: str) -> str`
  - `splitForSpeech(text: str, limit: int = MAX_PIECE) -> list[str]`

`fields` is what NVDA's `getTextWithFields` returns, a list of strings and of objects with `command` (`"controlStart"`, `"controlEnd"`, `"formatChange"`) and `field` (a dict or `None`). `plainText` leaves out everything inside a control whose `role` is in `skipRoles`. When `everything` is false it also leaves out controls whose `IAccessible2::attribute_class` has a word that starts with `toolUse_`, which is how the panel marks the tool part of a message.

- [ ] **Step 1: Write the failing tests**

```python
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
```

- [ ] **Step 2: Run them and see them fail.** Expected: an import error for `speechText`.
- [ ] **Step 3: Implement `speechText.py`.** `splitForSpeech` fills each piece up to the limit. It cuts at the last line break that fits, then at the last sentence end (`.`, `!` or `?` followed by a space), then at the last space, then at the limit. Pieces are stripped and empty ones dropped. The step name check in `withStepName` ignores case.
- [ ] **Step 4: Run the tests and see them pass.** Expected: 25 tests, OK.
- [ ] **Step 5: Commit** with the message `Add plain text and splitting for speech`.

---

### Task 6: Keys for reading, moving and switching

**Files:**
- Modify: `addon/appModules/_claudeCodeReader/panel.py`, `addon/appModules/code.py`, `addon/manifest.ini` (version 0.2.0)
- Test: `tests/test_keys.py`

**Interfaces:**
- Consumes: `nthMessage`, `outermost`, `stepName` from Task 4. `plainText`, `withStepName`, `splitForSpeech` from Task 5. `ClaudeVBuf` and `nodeName` from Task 2.
- Produces, on `ClaudeVBuf`:
  - `findMessage(self, number: int, everything: bool)`, returning a quick navigation item or `None`
  - `messageText(self, item, everything: bool) -> str`
  - `hasOlderMessages(self) -> bool`, true if a button is named `Show older messages`
  - `moveToMessage(self, item) -> None`

- [ ] **Step 1: Write the failing key test.** `tests/test_keys.py` parses `code.py` with `ast`, since it can't be imported without NVDA. `code.py` holds the keys in a module constant that the test reads with `ast.literal_eval`.

```python
class KeyTests(unittest.TestCase):
    def test_key_table(self):
        keys = moduleConstant("addon/appModules/code.py", "NUMBER_KEYS")
        self.assertEqual(keys, ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0"))
        self.assertEqual(moduleConstant("addon/appModules/code.py", "SWITCH_KEY"), "kb:control+shift+-")
```

`moduleConstant(path, name)` is a helper in the same test file.

- [ ] **Step 2: Run it and see it fail.** Expected: the constant is not found.

- [ ] **Step 3: Extend `panel.py`**

- `findMessage` collects all nodes of type `"article"` in document order, keeps the `outermost` ones by their text offsets, reverses them and calls `nthMessage` with `nodeName`.
- `messageText` walks the item's text by `textInfos.UNIT_PARAGRAPH`, clamped to the end of the item, and joins the `plainText` of each paragraph with line breaks. Stop if a step makes no progress. `skipRoles` is `frozenset({controlTypes.Role.BUTTON, controlTypes.Role.TOGGLEBUTTON})`. Pass the result through `withStepName` with `stepName(nodeName(item))`. For a tool step whose summary is itself a button, use the text without skipping if the result would otherwise be only the step name.
- `moveToMessage` turns off `passThrough` and `disableAutoPassThrough` if focus mode is on, and calls `browseMode.reportPassThrough(self)`. It then collapses a copy of the item's text to its start, assigns it to `self.selection`, expands it to `textInfos.UNIT_LINE` and speaks it with `speech.speakTextInfo(info, unit=textInfos.UNIT_LINE, reason=controlTypes.OutputReason.CARET)`. Do not use the item's own `moveTo`, because it can move the real focus.

- [ ] **Step 4: Add the scripts to `code.py`**

- `config.conf.spec["claudeCodeReader"] = {"countEverything": "boolean(default=false)"}` at module level.
- 10 reading scripts `script_readMessage1` to `script_readMessage10` with gestures `kb:control+<key>`, and 10 moving scripts `script_moveToMessage1` to `script_moveToMessage10` with gestures `kb:control+shift+<key>`. Create them in a loop over `NUMBER_KEYS`, where `0` is number 10. Descriptions are "Read Claude message 1" and "Move to Claude message 1", counting from the newest. The script category is "Claude Code Reader".
- `script_switchCounting` on `SWITCH_KEY`, with the description "Switch message numbers between text only and everything".

All 21 scripts first find the panel. If the focus has no tree interceptor, or it is a ready one that is not a `ClaudeVBuf` with `isClaudePanel()` true, call `gesture.send()` and return. If it is not ready, say "Claude panel not ready" when the focus is named `Message input`, and send the key otherwise.

The spoken strings are exactly these:

| Case | String |
|------|--------|
| Switched to text only | `Text only` |
| Switched to everything | `Everything` |
| No such message | `No message {number}` |
| No such message, and `hasOlderMessages()` is true | `Message {number} is not loaded` |
| Message with no readable text | `Message {number} has no text` |
| Document not loaded | `Claude panel not ready` |

Reading speaks each piece from `splitForSpeech` with its own `speech.speakText` call. Use `ui.message` for the strings in the table, so that they also reach a braille display.

- [ ] **Step 5: Run all tests, compile and build**, with the same commands as Task 2 Step 6. Expected: 26 tests OK and `dist/claudeCodeReader-0.2.0.nvda-addon`. Repeat the API name check from Task 2 Step 7 for the new names.

- [ ] **Step 6: Commit** with the message `Add keys to read and move to recent messages`.

- [ ] **Step 7: User trial.** Give the user the file, say what is untested, and ask them to try this list:

1. Ctrl+1 to Ctrl+0 in the prompt box and in browse mode. The position and mode must not change.
2. Ctrl+Shift+1 to Ctrl+Shift+0 from both places, then Down Arrow. Pay attention to Ctrl+Shift+0, which Windows can reserve.
3. Ctrl+3, then Ctrl+Shift+3. Both should be the same message.
4. E then Enter after moving to a message, then type.
5. Ctrl+Shift+Minus, then Ctrl+1 while Claude is working. Restart VS Code and check that the choice was kept.
6. Ctrl+1 in the editor. It should move to the first editor group.
7. Two Claude tabs with different conversations.
8. A very long message with IBMTTS.
9. Ctrl+5 in a new session with fewer than 5 messages.

Add the results to `docs/trials.md`, fix what failed with superpowers:systematic-debugging, and commit.

---

### Task 7: Package for sharing

**Files:**
- Create: `addon/doc/en/readme.html`, `README.md`
- Modify: `addon/manifest.ini` (version 1.0.0, `docFileName = "readme.html"`)
- Test: `tests/test_build.py`

- [ ] **Step 1: Extend `test_package_contents`** with `self.assertIn("doc/en/readme.html", names)`. Run it and see it fail.
- [ ] **Step 2: Write both guides** with the `writing` skill. The readers are NVDA users who may not know VS Code well. Cover the keys, the two counting modes, what happens on return, E then Enter for the prompt box, changing keys in Input Gestures while VS Code has focus, the versions it was tested with, and the fact that a Claude extension update can break the keys. Say that it is not made by Anthropic. In `README.md`, add how to run the tests and build.
- [ ] **Step 3: Run all tests and build.** Expected: 26 tests OK and `dist/claudeCodeReader-1.0.0.nvda-addon`.
- [ ] **Step 4: Commit** with the message `Add the user guide and set version 1.0.0`, and give the user the file.
