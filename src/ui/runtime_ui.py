"""Minutes beside the word count on the Write screen (piece F.3).

Two call lines in ``manuscript_editor.py`` (over 3,000 lines) put the
bottom bar's "Words:" and "Total:" through here. For a Novel they return
exactly the text they returned before ("Words: 1840", "Total: 9,400") and
read nothing. For a Video series or a Podcast they add the minutes at the
speaking pace and the target ("Words: 1840 · about 12 min · target 18–25
min"); for an Editorial series or Journalism, the reading time.

No new control: the minutes sit where the word count is (the labels give
up width and show their full text on hover when cut, U.3a).
"""

from __future__ import annotations

from typing import Any

from src.data import runtime


def words_text(chapter_editor: Any, words: int) -> str:
    """The chapter's "Words:" line."""
    project = getattr(chapter_editor, "project", None)
    if not runtime.applies(project):
        return f"Words: {words}"
    try:
        text = chapter_editor.editor.toPlainText()
    except Exception:
        text = None
    if text is not None and runtime.timed(project):    # F.4: the spoken words
        words = runtime.shown_words(project, words, runtime.timed_words(project, text))
    try:                                               # Z.2: the part's own length or its form's
        from src.ui import part_form_ui
        line = part_form_ui.words_label(project, getattr(chapter_editor, "chapter", None),
                                        words, text)
    except Exception:
        line = None
    return line or runtime.words_label(project, words, text)


def total_text(manuscript_editor: Any, total: int) -> str:
    """The manuscript's "Total:" line."""
    project = getattr(manuscript_editor, "project", None)
    if not runtime.applies(project):
        return f"Total: {total:,}"
    live = {}
    try:
        ce = manuscript_editor.current_chapter_editor
        cid = getattr(manuscript_editor, "_current_chapter_id", None)
        if ce is not None and cid:
            live[cid] = ce.editor.toPlainText()
    except Exception:
        pass
    ms = getattr(manuscript_editor, "manuscript", None)
    return runtime.total_label(project, total, getattr(ms, "chapters", None) or [], live)


def refresh(main_window: Any) -> None:
    """The kind, the pace or a target changed: show the new lines now."""
    me = getattr(main_window, "manuscript_editor", None)
    if me is None:
        return
    try:
        ce = getattr(me, "current_chapter_editor", None)
        if ce is not None and hasattr(ce, "_update_word_count"):
            ce._update_word_count()
        if hasattr(me, "_update_total_word_count"):
            me._update_total_word_count()
        tree = getattr(me, "manuscript_tree", None)
        if tree is not None and hasattr(tree, "rebuild"):
            tree.rebuild()
    except Exception as e:                       # a label never breaks a screen
        print(f"[runtime] could not refresh the counts: {e}")


def install(main_window: Any) -> None:
    """One call line in ``MainWindow.__init__``."""
    try:
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: refresh(main_window))
            from src.ui import script_marks_ui      # F.4: cues drawn, or plain again
            ppw.kind_changed.connect(lambda: script_marks_ui.redraw(main_window))
            from src.ui import source_links_ui      # F.7: a true story's links drawn, or not
            ppw.kind_changed.connect(lambda: source_links_ui.redraw(main_window))
        if ppw is not None and hasattr(ppw, "length_changed"):
            ppw.length_changed.connect(lambda: refresh(main_window))
    except Exception as e:
        print(f"[runtime] not installed: {e}")
