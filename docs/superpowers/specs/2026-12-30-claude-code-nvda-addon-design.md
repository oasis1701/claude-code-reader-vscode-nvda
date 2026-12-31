# NVDA add-on for the Claude Code panel in VS Code

This add-on lets an NVDA user leave VS Code and come back to the same line of a Claude conversation, and read or jump to any of the last 10 messages with one key.

Items marked "designer's choice" were proposed by the designer. The user approved the behavior in conversation unless the item says it is new in this document.

## Purpose

The user is blind and works with NVDA and a keyboard. Today, reading a reply after switching windows takes these steps:

1. Alt+Tab to VS Code, which puts them in the prompt box in focus mode.
2. NVDA+Space to turn on browse mode.
3. Shift+W to move back to the message.

With the add-on it takes Alt+Tab, Ctrl+Shift+1, then Down Arrow to read line by line. If they left in the middle of a message, Alt+Tab alone is enough.

The add-on is for the user first. They may share it with friends who use NVDA.

## Goals

- Keep the browse mode position when the user leaves the VS Code window and returns.
- Read any of the last 10 messages without moving.
- Move to any of the last 10 messages and read it line by line.

## Outside the first version

- A key for the prompt box or the newest message. Ctrl+Shift+1 covers the newest message. To return to the prompt box, the user presses E and then Enter in browse mode, which is standard NVDA behavior.
- Any change to NVDA+Space. The user decided to leave it alone.
- A list of projects.
- Project names before background replies.
- Reading new replies automatically. The user has a separate Claude Code hook that does this, and a second reader would make every reply play twice.
- Claude Code in a terminal, a browser or the desktop app.

## Results that would count as failure

- Ctrl+3 and Ctrl+Shift+3 refer to different messages when nothing new has arrived between the two presses.
- The number keys stop working normally in the editor, terminal or other parts of VS Code.
- The user is moved or switched to another mode when they didn't ask for it.
- NVDA becomes slow in VS Code, or the speech synthesizer crashes on a long message.

## Behavior

### The Claude panel

The number keys and the switch key work only when the focus is in a Claude Code conversation. This applies in browse mode and focus mode, including while the user is typing in the prompt box, and in both an editor tab and the side bar. In the panel, VS Code does not receive these keys. Everywhere else in VS Code they are passed on unchanged.

### Coming back to VS Code

Leaving means that another window becomes active, by Alt+Tab or any other route. Moving between tabs and views inside VS Code is not leaving, and the add-on does not change it.

- If the user left the Claude panel in browse mode, they return to the same line in browse mode. NVDA says the window title as usual, then reads that line. It does not mention the prompt box or play the focus mode sound.
- New messages that arrived in the meantime do not move the user.
- If the user left in focus mode, NVDA behaves as it does without the add-on.
- If the focus lands on a different control from the one that had it when the user left, NVDA handles it normally. The user needs to hear about it.
- If Claude is waiting for permission or for an answer when the user returns in browse mode, NVDA says so after the line. The prompt box carries this notice today, and keeping the user out of the prompt box would hide it. This is new in this document (designer's choice).
- If the text at the old position is gone, the user stays in browse mode at the nearest remaining text, and NVDA reads that line. This is new in this document (designer's choice).
- Keys that move to the prompt box, such as E then Enter or Alt+Y, still work right after returning.

The position is not kept after VS Code or NVDA restarts.

### Messages that count

There are two modes.

| Mode | Counted |
|------|---------|
| Text only | Everything Claude wrote to the user, including one-line updates between tool steps and the thinking that the panel shows as normal text |
| Everything (the default since version 1.1.0) | The same, plus tool steps and the folded "thinking" lines, as they appear in the panel |

The user's own messages are never counted. Number 1 is always the newest, so numbers shift when a new message arrives. While Claude is working, number 1 is the latest text so far, or the latest step in the "everything" mode.

These less common cases are new in this document (designer's choice).

- The output of a command the user ran, such as a slash command, counts in both modes because it answers the user.
- Notices from Claude Code itself, such as a stopped reply, count only in the "everything" mode.
- Text written by a subagent, which is a helper that Claude starts, counts only in the "everything" mode.
- If one message holds both text and a tool step, the "text only" mode reads just the text.

### Keys

| Key | Action |
|-----|--------|
| Ctrl+1 to Ctrl+9, Ctrl+0 | Read message 1 to 10 without moving |
| Ctrl+Shift+1 to Ctrl+Shift+9, Ctrl+Shift+0 | Move to message 1 to 10 |
| Ctrl+Shift+Minus | Switch between text only and everything |
| Ctrl+Shift+D | Say the project and how much of the context is used (added in version 1.1.0 as Ctrl+Shift+Equals) |

Either Ctrl key works. The digits are the ones on the number row. The keys can be changed in NVDA's Input Gestures dialog, in a category named after the add-on (designer's choice).

**Reading a message.** NVDA reads the whole message. The browse mode cursor, focus and mode stay as they are. A new number key stops the current message and starts the next one, and Ctrl stops speech as usual. The text is read without words such as "heading" or "link", and button labels are left out. In a tool step, NVDA says the tool name first. The last three sentences are new in this document (designer's choice).

**Moving to a message.** NVDA turns on browse mode if needed, puts the browse mode cursor at the start of the message and reads the first line. Down Arrow continues from there. The real focus does not move. E then Enter goes to the prompt box from there.

**Switching modes.** NVDA says "Text only" or "Everything". The choice is saved and applies to all Claude panels, also after a restart (designer's choice).

**Missing messages.** NVDA says "No message 7", for example. If the panel has a "Show older messages" button, NVDA says "Message 7 is not loaded" instead. If NVDA has not finished loading the panel, it says "Claude panel not ready". The exact wording is new in this document (designer's choice).

## Constraints

- NVDA 2026.3.1, VS Code 1.151.1 and the Claude Code extension 2.1.358 with `claudeCode.newLook` on are the versions the user has. The add-on's minimum NVDA version is 2026.1 (designer's choice), and it declares 2026.3 as the last tested version.
- NVDA already has an app module for VS Code, `source/appModules/code.py`. The add-on must keep everything it does.
- The IBMTTS driver seems to crash when it receives about 65,000 characters at once (davidacm/NVDA-IBMTTS-Driver issue 143). Long messages must be sent to NVDA in pieces well below that, split at line or sentence ends so that speech sounds continuous.
- The add-on contains no personal paths, makes no network connections and does not read Claude's session files.
- It is licensed under GPL version 2, like NVDA. The interface is in English, with the strings ready for translation (designer's choice).
- The name is "Claude Code Reader for VS Code", chosen by the user. The internal name is `claudeCodeReader`.

## Approaches

**A. Read everything from the panel through NVDA's browse mode document.** The user chose this. Reading and moving use the same list, so a number always means the same message, and the active tab is always the right session. The add-on can only reach messages that are loaded in the panel. If the extension changes its labels, the keys stop working until the add-on is updated.

**B. Read the text from Claude's session files and use the panel only for moving.** This could read messages that the panel has not loaded. It would have to work out which session is in the active tab, and a wrong guess would read another conversation. The two sources could also number messages differently, and either could change in an update.

For the position, the add-on prevents NVDA from moving when the prompt box gets focus on return. The alternative was to let NVDA move and then move back, which causes extra speech.

## Technical findings

These come from reading the source code, except where a live check is mentioned. None has been tested in NVDA.

### Position loss

In NVDA's `source/browseMode.py` (tag `release-2026.3.1`), `event_gainFocus` ignores the focus event on return only if `_enteringFromOutside` is true and the event is for the last focused object. The flag is cleared by the first focus event of any kind. VS Code seems to focus the panel's document first, so the event for the prompt box is no longer ignored. NVDA then moves the caret there and turns on focus mode.

The caret should survive in NVDA's browse mode document while the user is away, because VS Code keeps hidden Claude tabs loaded (`retainContextWhenHidden`). The add-on should therefore protect NVDA's own caret and not store an offset, which would go stale if text above it changes.

### Message labels

Messages in the panel have `role="article"`, which NVDA can search for as the node type "article". The accessible names are listed below.

| Name | Content |
|------|---------|
| `Claude` | Text from Claude, including progress notes that are stored as thinking but shown as normal text |
| `Claude, <tool name>` | A tool step |
| `Claude, thinking` | A folded line that says Claude was thinking |
| `Command output` | The output of a command the user ran |
| `Claude Code` | A notice from the extension |
| `You`, `You, queued` | The user's messages |

A message with both text and a tool call is named `Claude`. The code gives subagent text the same name. A look at the user's open panel through Windows accessibility on 2026-12-30 found no subagent text in the conversation, although that session had run a subagent. It also found no nested articles, and every tool step was an article of its own. The conversation is a region named `Claude Code session`, which is absent before the first message. The prompt box is a text box named `Message input`.

### Waiting requests

While Claude waits for permission, the prompt box has a description that ends with "Shift+Tab goes to the request."

### NVDA+Space and the prompt box

When NVDA+Space turns on focus mode, NVDA moves the real focus to the nearest focusable element at or above the browse mode cursor (`_focusLastFocusableObject`). The conversation region is focusable, so from a message the focus probably lands there and not in the prompt box. The user knows this and uses E then Enter.

### Key handling

NVDA offers a key to global plugins first and to the app module second, before it checks for browse mode. A script in the app module therefore receives the number keys in both modes. NVDA names digit keys by the key itself, so they also work with the user's second keyboard layout. The Minus key has the same name in both of the user's layouts. By default, Ctrl+Shift+Minus zooms out in VS Code, and so does Ctrl+Minus.

## Order of work

1. Keeping the position on return. This is the biggest risk, so the user tries it before the rest is built. If it can't be made reliable, stop and discuss it with the user.
2. The message list, the reading keys and the moving keys.
3. The mode switch, the messages for missing items and the add-on package for sharing.

## Testing

The developer cannot hear NVDA. Logic that doesn't need NVDA, such as classifying labels, choosing message number N and splitting long text, gets automated tests that run without it. After each stage the user gets an add-on file, installation steps and a short list of things to try. The developer must say plainly what has not been tested.

The user needs to try at least these:

- Leaving in browse mode and returning, with and without a new reply in between.
- Leaving while typing and returning.
- Returning while Claude waits for permission.
- All 20 number keys in browse mode and in the prompt box, including Ctrl+Shift+0, which Windows can reserve for switching keyboard layouts.
- Ctrl+1 in the editor, where it should still move to the first editor group.
- E then Enter after moving to a message and after returning to VS Code, followed by typing.
- A very long message with IBMTTS.
- Two Claude tabs with different conversations.

The developer never closes or restarts NVDA and never installs the add-on. The user does both.

## Left to the builder

- How the add-on extends the built-in app module.
- How it detects that the return to VS Code has finished, provided that later focus changes behave normally.
- The size of the speech pieces.
- How it handles articles nested inside other articles, provided that no message is counted twice.
- The build and test tools.
