"""Unsourced claims on the Write screen (piece F.8): call lines for the
editor's hover card, its ✓ Checks ▾ menu and its tooltips.

For a true story (``claim_flags.applies``: Journalism, Editorial series, or
a project ticked "A true story"), a sentence that states a figure, a date,
a quote, a superlative, a claim credited in the text or an allegation
against a named person, with no source linked to it, gets a **dotted
line** (✓ Checks ▾ ▸ Style checks ▸ **Unsourced claims**, ticked to start
for Journalism and Editorial series; drawn even with Style highlighting
off, since it is about sources, not style).

* **The hover card** (the editor's own, D.7's shorter one): "Unsourced
  claim", what was found ("No source attached to this figure. The app does
  not say whether it is true."), **Link a source…** (the same 🔗 Source
  list as the right-click, F.7, for the claim's words), **Not a claim** and
  **Common knowledge** (remembered like Not a problem: ``claims_answers``),
  and More ▾ with the card's usual 💬 Ask, ✨ Rewrite with AI and Ignore.
* **Linked words** show their source's name when the pointer rests on them
  (F.7 asked for it): "🔗 Source: Maria Ortiz (Person)".
* **The menu** lists Unsourced claims under "For a true story:" only where
  claims apply; for any other project, and above all a Novel, it is hidden
  (absent from the menu) and nothing here does anything.
"""

from __future__ import annotations

from typing import Any, Optional

from src.utils.claim_checks import KIND
from src.ui.styles import T  # the theme's tokens (N.4)

LINK = "Link a source…"
NOT_A_CLAIM = "Not a claim"
COMMON = "Common knowledge"
HEADING = "For a true story:"
KEEP = (NOT_A_CLAIM, COMMON)
MENU_TIP = ("Marks a figure, a date, a quote, a superlative, a claim credited in the text or "
            "an allegation against a named person with no source linked to its sentence. "
            "Shown even with Style off. The app never says whether a claim is true.")


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[claims] {e}")
        return None


def chapter_editor_of(editor: Any) -> Any:
    """The chapter editor holding ``editor`` (an ``EnhancedTextEditor``)."""
    w = editor
    while w is not None:
        if getattr(w, "chapter", None) is not None and getattr(w, "editor", None) is editor:
            return w
        w = w.parent() if hasattr(w, "parent") else None
    return None


def applies(project: Any) -> bool:
    from src.utils import claim_flags
    return claim_flags.applies(project)


# ── The hover card ─────────────────────────────────────────────────────

def is_claim(error: Any) -> bool:
    return getattr(error, "style_kind", "") == KIND


def add_to_card(card: Any, actions: Any, error: Any) -> None:
    """One call line in ``ErrorCard.show_for``, before the row is folded:
    for a claim, its head, **Link a source…** and the two answers; for any
    other flag nothing (the card is as before)."""
    card.keep_on_card = None
    if not is_claim(error):
        return
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton
        from src.ui.seen import word_ink
        head = card._layout.itemAt(0).widget() if card._layout.count() else None
        if isinstance(head, QLabel):
            import html
            colour = word_ink(card.COLORS.get("style", T["text-body-strong"]), "surface")
            project = getattr(chapter_editor_of(card.editor), "project", None)
            head.setText(f"<span style='color:{colour}; font-weight:bold'>"
                         f"{_cite(project, 'Unsourced claim')}</span>"
                         f" · <b>{html.escape(error.word[:60])}</b>")
        project = getattr(chapter_editor_of(card.editor), "project", None)
        from src.ui import source_words
        if source_words.changes(project):          # Z.11b: the card's sentence, "No reference attached…"
            for n in range(1, card._layout.count()):
                w = card._layout.itemAt(n).widget()
                if isinstance(w, QLabel) and w.text():
                    w.setText(source_words.say(project, w.text()))
        row = QHBoxLayout()
        row.setSpacing(4)
        btn = QPushButton(_cite(project, LINK))
        btn.setObjectName("fix")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(_cite(project, "Point the claim's words at a source (the 🔗 Source "
                                      "list), or add a new one."))
        btn.clicked.connect(lambda _=False: _safe(link_from_card, card))
        row.addWidget(btn)
        row.addStretch()
        card._layout.addLayout(row)
        card._action(actions, NOT_A_CLAIM, lambda _=False: _safe(answer_from_card, card,
                                                                 "not a claim"))
        card._action(actions, COMMON, lambda _=False: _safe(answer_from_card, card,
                                                            "common knowledge"))
        for n in range(actions.count()):
            w = actions.itemAt(n).widget()
            if w is not None and w.text() == NOT_A_CLAIM:
                w.setToolTip(_cite(project, "Not a claim to source: stop marking these words "
                                            "anywhere in this project (the Critique's claims "
                                            "report lists it as answered)."))
            elif w is not None and w.text() == COMMON:
                w.setToolTip(_cite(project, "Common knowledge: no source needed. Remembered "
                                            "for these words in this project, and listed as "
                                            "answered in the claims report."))
        card.keep_on_card = KEEP
    except Exception as e:
        print(f"[claims] card: {e}")


def _select_span(card: Any):
    from PyQt6.QtGui import QTextCursor
    editor = card.editor
    cur = QTextCursor(editor.document())
    cur.setPosition(card.span[0])
    cur.setPosition(card.span[1], QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cur)
    return cur


def link_from_card(card: Any):
    """The claim's words highlighted, and the 🔗 Source list under them."""
    from PyQt6.QtWidgets import QMenu
    from src.ui import source_links_ui
    editor = card.editor
    ce = chapter_editor_of(editor)
    card.hide()
    if ce is None:
        return None
    cur = _select_span(card)
    menu = QMenu(editor)
    source_links_ui.fill(ce, menu)
    rect = editor.cursorRect(cur)
    ce._claims_menu = menu                       # kept alive while it is shown
    menu.popup(editor.viewport().mapToGlobal(rect.bottomLeft()))
    return menu


def answer_from_card(card: Any, which: str) -> bool:
    """Not a claim / Common knowledge: remembered for the words in this
    project; the line goes at once."""
    from src.ai import claims_answers
    error = card.error
    editor = card.editor
    card.hide()
    project = getattr(editor, "_project", None)
    if error is None or project is None:
        return False
    ce = chapter_editor_of(editor)
    chapter = getattr(getattr(ce, "chapter", None), "title", "") or ""
    ok = claims_answers.answer(project, error.word, which, chapter, error.reason or "")
    if ok:
        rehighlight(editor)
        _status(editor, f"Remembered: “{_short(error.word)}” is "
                        f"{'not a claim' if which == 'not a claim' else 'common knowledge'}. "
                        "The claims report lists it as answered.")
    else:
        _status(editor, "Couldn't save the answer (see the readiness file).")
    return ok


def _short(text: str, n: int = 40) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _status(editor: Any, text: str) -> None:
    try:
        w = editor.window()
        bar = w.statusBar() if hasattr(w, "statusBar") else None
        if bar is not None:
            bar.showMessage(text, 6000)
    except Exception:
        pass


def rehighlight(editor: Any) -> None:
    hl = getattr(editor, "writing_highlighter", None)
    if hl is not None:
        try:
            hl.rehighlight()
        except Exception as e:
            print(f"[claims] not redrawn: {e}")


# ── Linked words: the source's name ────────────────────────────────────

def source_at(editor: Any, viewport_pos: Any) -> Optional[str]:
    """"Maria Ortiz (Person)" for the link under the pointer, or None."""
    ce = chapter_editor_of(editor)
    if ce is None:
        return None
    anchors = getattr(ce, "_source_anchors", None)
    if not anchors:
        return None
    from src.data import source_links as sl
    from src.data import sources_store as store
    at = editor.cursorForPosition(viewport_pos).position()
    by_id = {a.id: a for a in sl.links_in(ce.chapter)}
    for lid, cur in anchors.items():
        if cur.selectionStart() <= at < cur.selectionEnd() and lid in by_id:
            link = by_id[lid]
            source = store.get(getattr(ce, "project", None), link.referenced_id or "")
            if source is None:
                return link.referenced_name or "a source"
            kind = store.type_word(source)
            return store.shown_name(source) + (f" ({kind})" if kind else "")
    return None


def source_tip(editor: Any, global_pos: Any, viewport_pos: Any) -> bool:
    """One call line in the editor's tooltip handler, when no flag is under
    the pointer: linked words show their source. False (nothing shown) for
    any other place and any other project."""
    try:
        name = source_at(editor, viewport_pos)
        if not name:
            return False
        from PyQt6.QtWidgets import QToolTip
        project = getattr(chapter_editor_of(editor), "project", None)
        QToolTip.showText(global_pos, _cite(project, "🔗 Source: ") + name + _cite(
            project, "\nRight-click ▸ 🔗 Source to open it or unlink it."), editor)
        return True
    except Exception as e:
        print(f"[claims] tip: {e}")
        return False


# ── ✓ Checks ▾ ▸ Style checks ──────────────────────────────────────────

def show_in_menu(chapter_editor: Any, actions: dict, heading: Any) -> None:
    """The Unsourced claims switch and its heading, shown only where claims
    apply (hidden, so absent, for any other project)."""
    on = applies(getattr(chapter_editor, "project", None))
    act = actions.get(KIND)
    if act is not None:
        act.setVisible(on)
    if heading is not None:
        heading.setVisible(on)
        sep = getattr(heading, "_claims_separator", None)
        if sep is not None:
            sep.setVisible(on)


def switched(chapter_editor: Any, kind: str) -> None:
    """The claims switch was ticked or unticked: redraw even with Style off."""
    if kind == KIND:
        rehighlight(chapter_editor.editor)


def redraw(main_window: Any) -> None:
    """The kind or the true-story tick changed: the open chapter's claims
    are drawn, or gone."""
    try:
        ce = getattr(getattr(main_window, "manuscript_editor", None),
                     "current_chapter_editor", None)
        if ce is not None and KIND in ce.editor.writing_highlighter._style_kinds:
            rehighlight(ce.editor)
    except Exception as e:
        print(f"[claims] {e}")


def menu_tip(kind: str) -> str:
    """The switch's tip: what it marks, and how it scored."""
    if kind != KIND:
        return ""
    from src.utils import claim_checks as cc
    met = cc.meets()
    return ("\n" + MENU_TIP + " Its flags were " + cc.score_words()
            + (" (meets four in five), so it starts ticked for Journalism and Editorial "
               "series." if met else " (below four in five), so it starts unticked."))


# ── The next-fix card (F.15, as F.8 (e) recommended) ───────────────────

CARD_LINK = "claim-link"


def card_link(queue: Any, entry: Any) -> str:
    """" · Link a source…" on the Companion's next-fix card for an unsourced
    claim ("" for anything else, so a Novel's card is unchanged)."""
    item = getattr(entry, "item", None)
    if item is None or getattr(item, "kind", "") != "claim":
        return ""
    return f" · <a href='{CARD_LINK}'>{_cite(_queue_project(queue), LINK)}</a>"


def _queue_project(queue: Any) -> Any:
    return getattr(getattr(getattr(queue, "cc", None), "ce", None), "project", None)


def _cite(project: Any, text: str) -> str:
    """Z.11b: "source" in the kind's word ("Uncited claim", "Add a citation…"
    for a paper); every other kind's text unchanged."""
    try:
        from src.ui import source_words
        return source_words.say(project, text)
    except Exception:
        return text


def on_card_link(queue: Any, href: str) -> Optional[Any]:
    """The claim on the card highlighted, and the 🔗 Source list under it
    (the hover card's Link a source…)."""
    if href != CARD_LINK:
        return None
    try:
        from PyQt6.QtGui import QTextCursor
        from PyQt6.QtWidgets import QMenu
        from src.ui import source_links_ui
        entry = queue.entries[queue.index] if queue.entries else None
        ce = getattr(queue.cc, "ce", None)
        item = getattr(entry, "item", None)
        if ce is None or item is None or getattr(item, "kind", "") != "claim":
            return None
        editor = ce.editor
        text = editor.toPlainText()
        start, end = item.start, item.end
        if text[start:end] != item.text:          # the text moved: find the words again
            at = text.find(item.text)
            if at < 0:
                return None
            start, end = at, at + len(item.text)
        from src.ai.passage_critique import py_to_qt_index
        cur = QTextCursor(editor.document())
        cur.setPosition(py_to_qt_index(text, start))
        cur.setPosition(py_to_qt_index(text, end), QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cur)
        menu = QMenu(editor)
        source_links_ui.fill(ce, menu)
        ce._claims_menu = menu                     # kept alive while it is shown
        menu.popup(editor.viewport().mapToGlobal(editor.cursorRect(cur).bottomLeft()))
        return menu
    except Exception as e:                         # never escape a slot (rule 7)
        print(f"[claims] card link: {e}")
        return None
