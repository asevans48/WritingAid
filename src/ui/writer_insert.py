"""Putting Write mode's prose in the chapter, in one place (piece A.11, 4 Dec).

Before A.11 the same insert code was written twice in the main window
(the JSON reply and the old markdown reply), and "Replace chapter" used
``setPlainText``: the editor's undo was emptied and no revision of the
writer's text was made first.

:func:`insert` now does all four ways:

* **Replace selection** (at the cursor when nothing is selected);
* **Insert at cursor**;
* **Append to chapter** (a blank line first when needed);
* **Replace chapter**: the writer's text is first kept as a revision
  ("Pre-rewrite draft", as the long-form writer keeps it), then the text
  is replaced through the cursor, so Ctrl+Z puts it back.

It returns where the new text starts and ends, read from the cursor that
inserted it (the old code read the editor's own cursor, which had not
moved).
"""

from __future__ import annotations

from typing import Any, Tuple

ACTIONS = {"replace_selection": "replaced selection", "insert_at_cursor": "inserted at cursor",
           "append_to_chapter": "appended to chapter", "replace_chapter": "replaced chapter"}


def _keep_old(mw: Any, ce: Any) -> None:
    """The chapter's text kept as a revision before it is replaced."""
    try:
        ce.save_to_model()
    except Exception as e:
        print(f"[writer insert] typing not kept before replacing: {e}")
    chapter = getattr(ce, "chapter", None)
    if chapter is None or not (chapter.content or "").strip():
        return
    try:
        mw._snapshot_chapter_as_draft(chapter)
    except Exception as e:
        print(f"[writer insert] no revision made: {e}")


def insert(mw: Any, ce: Any, text: str, mode: str) -> Tuple[int, int, str]:
    """Put ``text`` in the open chapter's editor; (start, end, words for
    what was done)."""
    from PyQt6.QtGui import QTextCursor
    editor = ce.editor
    cursor = editor.textCursor()
    if mode == "replace_selection" and cursor.hasSelection():
        start = min(cursor.selectionStart(), cursor.selectionEnd())
        action = ACTIONS[mode]
    elif mode == "append_to_chapter":
        cursor.movePosition(QTextCursor.MoveOperation.End)
        current = editor.toPlainText()
        if current and not current.endswith("\n\n"):
            cursor.insertText("\n\n" if not current.endswith("\n") else "\n")
        start = cursor.position()
        action = ACTIONS[mode]
    elif mode == "replace_chapter":
        _keep_old(mw, ce)
        cursor.select(QTextCursor.SelectionType.Document)
        start = 0
        action = ACTIONS[mode]
    else:
        start = cursor.position()
        action = ACTIONS.get(mode, "inserted") if mode != "replace_selection" else "inserted at cursor"
    cursor.insertText(text)
    end = cursor.position()
    editor.setTextCursor(cursor)
    return start, end, action
