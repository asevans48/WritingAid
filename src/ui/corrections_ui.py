"""Corrections on screen (piece G.10): call lines for the Article package
and the series page.

* **The Article package** (Publish ▸ Publishing, 📦 Article package) shows
  one more document, **Corrections**, in its list for a part whose status
  is Published (or that already has corrections written): the date, what
  was wrong, what it says now, one per paragraph, in the package's own text
  box (so Earlier versions, Export this document and the status line work
  as for every document). Its button reads **＋ Add a correction**: a new
  paragraph dated today, at the end, the cursor where "what was wrong"
  goes. It is never drafted by a model. The app never changes the article.
* **The series page** (F.13's Status column) marks a part with corrections:
  "Published · ✎ 2", the dates in its tip.

No new screen, button or menu: the document is one more entry in the
package's list, and its button is the package's own one.
"""

from __future__ import annotations

from typing import Any, Tuple

from src.data import corrections

ADD = "＋ Add a correction"
ADD_TIP = (f"{ADD}: one more correction at the end, dated today: what was wrong and what the "
           "article says now. Export ▸ Export Article prints them at the end, newest first. "
           "The article's text is never changed: correct it in Write.")


def docs(view: Any, base: Tuple[str, ...]) -> Tuple[str, ...]:
    """The package's documents for the part shown: Corrections after the
    article's own for a published part."""
    try:
        if corrections.offered(getattr(view, "project", None), getattr(view, "scope", None)):
            return tuple(base) + (corrections.DOC,)
    except Exception as e:
        print(f"[corrections] {e}")
    return tuple(base)


def sync_picker(view: Any) -> None:
    """The document list follows the part: Corrections added or taken away
    (no signal reaches the store while it changes)."""
    pick = getattr(view, "doc_pick", None)
    if pick is None:
        return
    want = corrections.DOC in view.docs()
    at = pick.findData(corrections.DOC)
    if want == (at >= 0):
        return
    was = view._loading
    view._loading = True
    try:
        if want:
            pick.addItem(corrections.LABEL, corrections.DOC)
        else:
            pick.removeItem(at)
    finally:
        view._loading = was


def is_shown(view: Any) -> bool:
    return getattr(view, "kind", "") == corrections.DOC


def label_buttons(view: Any) -> bool:
    """The package's button for Corrections; False for any other document."""
    if not is_shown(view):
        return False
    view.draft_btn.setText(ADD)
    view.draft_btn.setToolTip(ADD_TIP)
    view.act_template.setText(ADD)
    return True


def add(view: Any) -> bool:
    """``＋ Add a correction``: one more correction at the end of the text
    already there (an empty document is filled in from the template the
    usual way). False when the package's own draft should run."""
    if not is_shown(view) or view.project is None:
        return False
    editor = view.editor
    text = editor.toPlainText()
    if not text.strip():
        return False
    from PyQt6.QtGui import QTextCursor
    from src.ai import article_package as ap
    block = corrections.new_block(ap.today())
    lead = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
    cur = QTextCursor(editor.document())
    cur.movePosition(QTextCursor.MoveOperation.End)
    cur.beginEditBlock()
    cur.insertText(lead + block)
    cur.endEditBlock()
    # The cursor on what was wrong, the prompt chosen so typing replaces it.
    full = editor.toPlainText()
    at = full.rfind(corrections.PROMPTS[0])
    if at >= 0:
        sel = QTextCursor(editor.document())
        sel.setPosition(at)
        sel.setPosition(at + len(corrections.PROMPTS[0]), QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(sel)
    editor.setFocus()
    view.flush()
    return True


# ── The series page ────────────────────────────────────────────────────

def mark(project: Any, chapter_id: str) -> Tuple[str, str]:
    """(" · ✎ 2", the tip's line) for a part with corrections; ("", "")
    otherwise."""
    try:
        items = corrections.for_part(project, chapter_id)
    except Exception:
        items = []
    if not items:
        return "", ""
    dates = ", ".join(c.date for c in items if c.date)
    n = len(items)
    return (f" · ✎ {n}",
            f"\n✎ {n} correction{'s' if n != 1 else ''}" + (f" ({dates})" if dates else "")
            + ": Article package ▸ Corrections; printed at the end of the exported article.")
