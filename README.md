# Claude Code Reader for VS Code

Claude Code Reader for VS Code is an NVDA add-on for the Claude Code panel in Visual Studio Code. It keeps the browse mode position when the user switches windows, and reads or moves to any of the last 10 messages with one key. Another key says the project and how much of the context is used. The [user guide](addon/doc/en/readme.html) lists the keys and settings.

It is a community project and is not made or supported by Anthropic, Microsoft or NV Access.

## Install

1. Open the [releases page](https://github.com/oasis1701/claude-code-reader-vscode-nvda/releases) and download the file that ends in `.nvda-addon`.
2. Press Enter on the downloaded file and answer Yes when NVDA asks to install it.
3. Let NVDA restart.

You need NVDA 2026.1 or later, and the Claude Code extension for VS Code with its "New Look" setting turned on.

## Tips for VS Code

These settings and shortcuts are optional, but they make Claude Code easier to use with NVDA.

### Settings

1. In VS Code, press Ctrl+Shift+P, type "open user settings json" and press Enter.
2. Add the lines you want between the outer braces. Put a comma between entries, and leave out a setting that is already there.
3. Press Ctrl+S to save. Then press Ctrl+Shift+P, type "reload window" and press Enter.

```json
{
    "claudeCode.newLook": true,
    "claudeCode.contextUsageThreshold": 0,
    "chat.disableAIFeatures": true,
    "claudeCode.showMessageTimestamps": false,
    "workbench.secondarySideBar.defaultVisibility": "hidden",
    "editor.accessibilitySupport": "on"
}
```

- `claudeCode.newLook` turns on the look that this add-on was tested with.
- `claudeCode.contextUsageThreshold` set to 0 shows how much of the context is used from the first reply. Ctrl+Shift+Equals needs this. Without it, the number appears only when more than half is used.
- `chat.disableAIFeatures` turns off VS Code's built-in chat, which is easy to mistake for Claude Code. It also turns off GitHub Copilot, so leave it out if you use Copilot.
- `claudeCode.showMessageTimestamps` set to false stops NVDA from reading the time before each message.
- `workbench.secondarySideBar.defaultVisibility` keeps the empty side panel closed in new projects.
- `editor.accessibilitySupport` keeps VS Code's screen reader support on.

### Shortcuts

Shift+Alt+Y opens a new Claude conversation without any setup. To add two more shortcuts, press Ctrl+Shift+P, type "open keyboard shortcuts json" and press Enter. Then add these entries between the square brackets and save.

```json
[
    { "key": "shift+alt+s", "command": "claudeVSCodeSessionsList.focus" },
    { "key": "alt+y", "command": "claude-vscode.focus" }
]
```

- Shift+Alt+S goes to the list of past conversations.
- Alt+Y goes to the prompt box from anywhere in VS Code. Without this entry it moves out of the panel when you are in the conversation.

### Moving from message to message

Claude's messages are articles to NVDA. NVDA has commands that move to the next and previous article, but it gives them no keys, and this add-on doesn't set any either. You can choose your own.

The author of this add-on uses W for the next article and Shift+W for the previous one. That is only an example. A key you assign replaces what it did before in browse mode, on web pages too. W and Shift+W normally move between spelling errors, so pick other keys if you use those.

1. Open any web page and make sure NVDA is in browse mode.
2. Press NVDA+N, then choose Preferences and Input Gestures.
3. Type "article" in the filter box, then go to the list and open "Browse mode".
4. Select the command for the next article, press Tab to reach the Add button and press Enter.
5. Press the key you want. If a menu opens, choose the keyboard layout it is for.
6. Do the same for the previous article, then press the OK button.

## Build and test

You need Python 3.11 or later and nothing else. Run these from this folder:

```
python -m unittest discover -s tests
python build.py
```

The add-on file goes to the `dist` folder. Press Enter on it to install it in NVDA.

The tests run without NVDA. `tests/_nvda.py` has small stand-ins for the parts of NVDA that the add-on uses, so a change still has to be tried in NVDA itself. [docs/trials.md](docs/trials.md) records what was tried.

## Source layout

- `addon/appModules/code.py` has the keys. It extends NVDA's own module for VS Code.
- `addon/appModules/_claudeCodeReader/panel.py` works with NVDA's browse mode document.
- `placeGuard.py`, `messages.py`, `speechText.py` and `status.py` in the same folder hold the logic that doesn't need NVDA.
- `docs/superpowers` has the design and the build plan.

## License

GNU General Public License, version 2. See [COPYING.txt](COPYING.txt).
