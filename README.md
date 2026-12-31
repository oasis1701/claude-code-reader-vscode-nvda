# Claude Code Reader for VS Code

Claude Code Reader for VS Code is an NVDA add-on for the Claude Code panel in Visual Studio Code. It keeps the browse mode position when the user switches windows, and reads or moves to any of the last 10 messages with one key. The [user guide](addon/doc/en/readme.html) lists the keys and settings.

It is a community project and is not made or supported by Anthropic, Microsoft or NV Access.

## Install

1. Open the [releases page](https://github.com/oasis1701/claude-code-reader-vscode-nvda/releases) and download the file that ends in `.nvda-addon`.
2. Press Enter on the downloaded file and answer Yes when NVDA asks to install it.
3. Let NVDA restart.

You need NVDA 2026.1 or later, and the Claude Code extension for VS Code with its "New Look" setting turned on.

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
- `placeGuard.py`, `messages.py` and `speechText.py` in the same folder hold the logic that doesn't need NVDA.
- `docs/superpowers` has the design and the build plan.

## License

GNU General Public License, version 2. See [COPYING.txt](COPYING.txt).
