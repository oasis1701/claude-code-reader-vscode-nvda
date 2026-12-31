# Claude Code Reader for VS Code

This NVDA add-on makes Claude Code easier to read and use in Visual Studio Code. It works in the Claude Code panel, both while you read in browse mode and while you type in the prompt box.

- **Keeps your place.** Switch to another window while you are reading, and NVDA returns you to the same line, still in browse mode. If you were typing, you come back to the prompt box.
- **Reads recent messages from where you are.** Ctrl+1 reads the newest message, Ctrl+2 the one before it, and so on up to Ctrl+0 for the tenth. You don't lose your place or leave the prompt box.
- **Jumps to recent messages.** Ctrl+Shift+1 to Ctrl+Shift+0 move you to the same messages in browse mode. NVDA reads the first line, and you continue with Down Arrow.
- **Lets you choose which messages count.** Ctrl+Shift+Minus switches between everything, which includes the tools Claude uses, and only the text Claude writes to you. NVDA remembers your choice.
- **Says your project and context use.** Ctrl+Shift+D says something like "my project, 42% context used".
- **Gets you back to typing.** In browse mode, press E to reach the prompt box and Enter to start typing. Without the add-on, Enter may do nothing there.
- **Tells you when Claude needs you.** If Claude is waiting for permission or an answer when you come back in browse mode, NVDA is meant to say so after your line. This has not been confirmed in daily use yet.
- **Handles long messages.** Long text goes to your voice in smaller pieces, because some voices can crash on very long text.
- **Stays out of the way.** The keys do their normal job in the rest of VS Code. You can change them all in NVDA's Input Gestures dialog.
- **Keeps your conversations private.** The add-on doesn't connect to the internet, and it doesn't open Claude's saved conversation files.

The [user guide](addon/doc/en/readme.html) explains each feature. After you install the add-on, you can also open the guide from its Help in NVDA's Add-on Store.

This is a community project. It is not made or supported by Anthropic, Microsoft or NV Access.

## Install

1. Open the [releases page](https://github.com/oasis1701/claude-code-reader-vscode-nvda/releases) and download the file that ends in `.nvda-addon`.
2. Press Enter on the downloaded file and answer Yes when NVDA asks to install it.
3. Let NVDA restart.

You need NVDA 2026.1 or later, and the Claude Code extension for VS Code with its "New Look" setting turned on.

## Tips for VS Code

A few VS Code settings make Claude Code easier to use with NVDA. You don't have to change them yourself, because Claude can do it for you. Open a Claude conversation in VS Code with Shift+Alt+Y and send it this message:

```text
Read the tips at https://github.com/oasis1701/claude-code-reader-vscode-nvda and set up the VS Code settings and shortcuts for me. I use NVDA. Tell me what you will change first, and keep the settings I already have.
```

You can also ask for only the ones you want. When Claude is done, press Ctrl+Shift+P, type "reload window" and press Enter.

### Settings Claude can change for you

- **Show the context number all the time.** Ctrl+Shift+D can then always tell you how much of the context is used. Normally the number appears only after half of it is used. The setting is `claudeCode.contextUsageThreshold`, set to 0.
- **Turn off VS Code's own chat.** It is easy to mistake for Claude Code, and you could end up typing to the wrong assistant. This also turns off GitHub Copilot, so skip it if you use Copilot. The setting is `chat.disableAIFeatures`, set to true.
- **Use the new look of Claude Code.** This add-on was tested with it. The setting is `claudeCode.newLook`, set to true.
- **Hide the time on messages.** NVDA then doesn't read the time before each message. The setting is `claudeCode.showMessageTimestamps`, set to false.
- **Keep the empty side panel closed.** You then have one less area to move through in a new project. The setting is `workbench.secondarySideBar.defaultVisibility`, set to "hidden".
- **Keep screen reader support on.** VS Code then doesn't have to detect NVDA each time. The setting is `editor.accessibilitySupport`, set to "on".

### Shortcuts Claude can add for you

- **Shift+Alt+S for your past conversations.** It goes to the list of sessions, where you can open an earlier one. The command is `claudeVSCodeSessionsList.focus`.
- **Alt+Y for the prompt box.** It then works from anywhere in VS Code. Without this change, it moves you out of the Claude panel if you are already there. The command is `claude-vscode.focus`.

### Moving from message to message

Claude's messages are articles to NVDA. NVDA has commands that move to the next and previous article, but it gives them no keys, and this add-on doesn't set any either. You can choose your own. You need to do this part yourself in NVDA.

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
