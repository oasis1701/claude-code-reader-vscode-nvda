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
