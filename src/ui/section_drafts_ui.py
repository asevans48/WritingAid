"""A paper's section drafted from its cards, on screen (piece Z.15).

* **Taking a draft** (:func:`link_taken`): each mark in the draft just put
  into the open section that matches exactly one reference in the
  section's cards is linked to it, as 📎 Citation… links one
  (``source_links_ui.link``); a mark that matches none stays plain text,
  listed as loose by Z.13. **Taking a draft never adds a source.**
* **Once** (:func:`first_line`): the first time a draft is asked for in a
  paper, one line in the draft's own window: "Check what your journal or
  university says about text written by a model." Kept in the app's
  settings (``QSettings``), never in a project; never a box.

Call lines in ``beat_draft_ui`` and ``draft_chat``. No model.
"""

from __future__ import annotations

from typing import Any, Dict

ONCE_KEY = "drafting/academic_policy_said"
ONCE_LINE = "Check what your journal or university says about text written by a model."


def applies(project: Any, chapter: Any) -> bool:
    from src.ai import references_check
    return references_check.applies(project, chapter)


def link_taken(ce: Any, project: Any, chapter: Any, text: str) -> Dict[str, int]:
    """Link the marks of ``text``, just put into the open section's editor
    (``ce``), or into ``chapter.content`` when it is not open."""
    out = {"linked": 0, "plain": 0}
    try:
        if not applies(project, chapter):
            return out
        from src.ai import references_check as rc
        editor = getattr(ce, "editor", None) if ce is not None else None
        if editor is None or getattr(ce, "chapter", None) is not chapter:
            return rc.link_taken(project, chapter, text)
        cards = rc.cards_only(project, chapter)
        body = (text or "").strip()
        whole = editor.toPlainText()
        at = whole.rfind(body) if body else -1
        if cards is None or at < 0:
            return out
        from PyQt6.QtGui import QTextCursor
        from src.data import citations
        from src.ui import source_links_ui
        for sp in rc.spans(body):
            mark = citations.mark_of(sp.marks[0], cards.refs) \
                if len(sp.marks) == 1 and not sp.numbers else None
            if mark is None or mark.ref_id not in cards.ids:
                out["plain"] += 1
                continue
            sel = QTextCursor(editor.document())
            sel.setPosition(at + sp.start)
            sel.setPosition(at + sp.end, QTextCursor.MoveMode.KeepAnchor)
            if source_links_ui.link(ce, mark.ref_id, sel) is None:
                out["plain"] += 1
            else:
                out["linked"] += 1
    except Exception as e:                                  # noqa: BLE001
        print(f"[section drafts] {e}")
    return out


def _settings() -> Any:
    from PyQt6.QtCore import QSettings
    return QSettings("WritingAid", "WritingAid")


def first_line(project: Any, chapter: Any = None) -> str:
    """The once-only line ("" after the first time, and for any other
    kind). Saying it marks it said, in the app's settings."""
    try:
        from src.models import project_kind as pk
        if project is None or pk.kind_of(project) != "academic":
            return ""
        s = _settings()
        if s.value(ONCE_KEY, False, type=bool):
            return ""
        s.setValue(ONCE_KEY, True)
        return ONCE_LINE
    except Exception as e:                                  # noqa: BLE001
        print(f"[section drafts] {e}")
        return ""
