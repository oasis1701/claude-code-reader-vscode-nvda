# User trials

## Version 0.1.0 on 2026-12-30

NVDA 2026.3.1, VS Code 1.151.1, Claude Code extension 2.1.358.

- Returning in browse mode kept the place. The NVDA log shows 11 returns, all kept. The panel's document got the focus first and the prompt box about 85 ms later. Once only the prompt box got it.
- Once, after switching to a second VS Code window that was in its prompt box and back, the user ended up in the prompt box. Five more tries did not repeat it. The log had no trace of it, because that version did not log every way the guard can end.
- E then Enter did nothing in the prompt box. This was so before the add-on too. The cursor is on the text inside the box, and NVDA activates that text.
- Alt+Y right after returning worked.
- Not tried or not reported: returning while Claude waits for permission, a new reply while away, and leaving in focus mode.

Changes that followed:

- Enter in the prompt box activates the box.
- A document that was once recognized as a Claude panel stays recognized. Reading the names can fail for a moment while Claude writes. This may be the cause of the one failure, but that is not confirmed.
- Every way the guard can end is logged, so that a repeat can be explained.

## Version 0.2.0 on 2026-12-30

Same versions as above.

- The user reported that the number keys and the return to the panel work well. They did not go through the trial list item by item, so Ctrl+Shift+0, a very long message with IBMTTS and a waiting permission request are not confirmed.
- The NVDA log shows no errors. It shows one lost place at 22:56:01. A key was pressed 10 ms after the panel's document got the focus and before the prompt box did, and the add-on took the prompt box event for the user's own move.

Changes that followed:

- A key pressed before the prompt box has its focus back no longer ends the protection.

## Version 1.0.0

Not tried on its own. The user went from 0.2.0 to 1.1.0, which includes these changes. A code review after version 0.2.0 led to these changes:

- Leaving the panel after NVDA's "Reload plugins" command no longer causes an error in the next program.
- If the conversation changes during a search, the search starts again. Before, the wrong message could be read.
- Each VS Code window protects its own place.
- A key pressed while NVDA compares two controls no longer causes an error.

## Version 1.1.0 on 2026-12-30

The user reported that this version works great. They did not go through the trial list item by item, so Ctrl+Shift+0, a very long message with IBMTTS and a waiting permission request are still not confirmed. New in this version:

- The number keys count everything by default.
- Ctrl+Shift+Equals says the project and how much of the context is used.

## Version 1.1.1

Never published. The key for the project and context use was Ctrl+Shift+Q, because the user wanted one that is easy to reach with the left hand. It closed the VS Code window. VS Code's log shows that it shut down. The cause is not known, because a search of the shortcuts in VS Code 1.151.1 and the Claude Code extension found nothing on that key.

## Version 1.1.2 on 2026-12-30

The user reported that this version works great. The key is now Ctrl+Shift+D. In VS Code it opens Run and Debug, so a press outside the panel does no harm. While a web document in VS Code is loading, the add-on's keys no longer go to VS Code.
