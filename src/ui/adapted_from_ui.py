"""Adapted from, on screen (piece G.2).

The links themselves are kept by ``src/data/adapted_from.py``. This module
puts them where a part's menus and notes already are; no new screen,
button or setting:

* **The tree's chapter right-click ▸ Adapted from ▸**: each other
  manuscript, then its parts, ticked where linked (a pick links or unlinks,
  with Undo on the status bar); and, when a source has changed, **Show what
  changed** and **Mark as reviewed**. **Adapted as ▸** (only on a part that
  is a source) opens each part made from it. The same Adapted from ▸ is on
  the series page's Status menu (``series_columns.status_menu``).
* Offered in a hybrid project (a manuscript of another kind, G.1) or on a
  part that already has a link; a project of one kind sees nothing new.
* **The quiet note**, where notes already show: the tree's hover, the
  series page's "What's next" line and the Companion's next-fix card:
  "“The Pier” (Night Shift) changed since this episode was written · Show
  what changed · Mark as reviewed" (the source by its title, so no other
  kind's word is shown in a manuscript of this kind).
* **Show what changed** opens the chapter's Drafts window (its existing
  compare view) with the saved copy from then beside the current text,
  what changed marked (``open_compare``).
* **Deleting a part** with a link says so in the question it already asks;
  on Yes the link goes and the other part is untouched (``delete_note``,
  ``forget_deleted``).

Every part's name is in its own manuscript's words ("Chapter 4" of the
novel, "episode" for the podcast season).
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtWidgets import QMenu

from src.data import adapted_from as af
from src.models import project_kind as pk

MENU = "Adapted from"
AS_MENU = "Adapted as"
MENU_TIP = ("Which parts of another manuscript in this project this one is made from. "
            "When one of them changes, a note says so.")
MAX_NOTES = 3


# ── Patched in tests ───────────────────────────────────────────────────

def open_compare(parent: Any, chapter: Any, project_dir: Path, name: str, text: str) -> None:
    """The chapter's Drafts window, the saved copy beside the current text."""
    from src.ui import blank_version
    from src.ui.revision_dialog import RevisionDialog
    page = blank_version.page_of(parent, chapter)       # LF.8c: open in Write, maybe with new words
    if page is not None:
        page.save_to_model()
    dlg = RevisionDialog(chapter=chapter, project_dir=project_dir,
                         current_content=chapter.content or "",
                         current_html=getattr(chapter, "html_content", "") or "",
                         parent=parent, saved_copy=(name, text))
    dlg.setWindowTitle(f"What changed - {chapter.title}")
    if page is not None:
        dlg.page = page
        dlg.revision_restored.connect(
            lambda text, rich: page.editor.setHtml(rich) if rich else page.editor.setPlainText(text))
    dlg.exec()


# ── Names, in each manuscript's own words ─────────────────────────────

def _find(project: Any, chapter_id: str):
    try:
        return project.find_chapter_with_scope(chapter_id)
    except Exception:
        return None, None


def word(project: Any, chapter_id: str, capital: bool = False) -> str:
    """"chapter", "episode", … for the part's own manuscript."""
    scope, _ch = _find(project, chapter_id)
    with pk.as_manuscript(project, scope):
        return pk.word(project, "chapter", capital=capital)


def short_name(project: Any, chapter_id: str) -> str:
    """"Chapter 4" (its manuscript's word and its number)."""
    _scope, ch = _find(project, chapter_id)
    number = getattr(ch, "number", 0) or 0
    return word(project, chapter_id, capital=True) + (f" {number}" if number else "")


def title(project: Any, chapter_id: str) -> str:
    _scope, ch = _find(project, chapter_id)
    return getattr(ch, "title", "") or ""


def manuscript_name(project: Any, chapter_id: str) -> str:
    scope, _ch = _find(project, chapter_id)
    try:
        return project.scope_label(scope) or ""
    except Exception:
        return ""


def full_name(project: Any, chapter_id: str) -> str:
    """"Chapter 4 “The Pier” (Night Shift)"."""
    t = title(project, chapter_id)
    return (short_name(project, chapter_id) + (f" “{t}”" if t else "")
            + f" ({manuscript_name(project, chapter_id)})")


def source_name(project: Any, chapter_id: str) -> str:
    """"“The Pier” (Night Shift)": a part of another manuscript by its title
    (its kind's word, "Chapter 4 of Night Shift", only when it has none)."""
    t = title(project, chapter_id)
    where = manuscript_name(project, chapter_id)
    return f"“{t}” ({where})" if t else f"{short_name(project, chapter_id)} of {where}"


def changed_line(project: Any, link: af.Link) -> str:
    """"“The Pier” (Night Shift) changed since this episode was written"."""
    return (f"{source_name(project, link.source)} changed since this "
            f"{word(project, link.adaptation)} was written")


# ── Is it offered ──────────────────────────────────────────────────────

def offered(project: Any, scope: Optional[str], chapter_id: str) -> bool:
    """A hybrid project with another manuscript that has parts, or a part
    that already has a link (either end)."""
    if project is None or not chapter_id or not hasattr(project, "iter_manuscripts"):
        return False
    if af.sources(project, chapter_id) or af.adaptations(project, chapter_id):
        return True
    if not pk.mixed(project):
        return False
    return any((s or None) != (scope or None) and ms.chapters
               for s, ms in project.iter_manuscripts())


# ── The menus ──────────────────────────────────────────────────────────

Done = Callable[[str, Optional[Callable[[], Any]]], None]


def add_menus(menu: QMenu, project: Any, scope: Optional[str], chapter_id: str,
              done: Done, parent: Any = None, open_part: Optional[Callable] = None,
              before: Any = None) -> List[QMenu]:
    """Adapted from ▸ (and Adapted as ▸ when the part is a source, if
    ``open_part(scope, chapter_id)`` is given) in ``menu``, before the
    action ``before`` (else at the end). ``done(message, undo)`` is called
    after a change."""
    if not offered(project, scope, chapter_id):
        return []
    out = [_from_menu(menu, project, scope, chapter_id, done, parent)]
    links = af.adaptations(project, chapter_id)
    if links and open_part is not None:
        out.append(_as_menu(menu, project, links, open_part))
    for sub in out:
        if before is not None:
            menu.insertMenu(before, sub)
        else:
            menu.addMenu(sub)
    return out


def _short(text: str, n: int = 40) -> str:
    """A long title elided in a menu (its full words are in the hover)."""
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _mark(action: Any, data: str) -> None:
    action.setData(data)                         # names and their own words: not relabelled


def _from_menu(menu: QMenu, project: Any, scope: Optional[str], chapter_id: str,
               done: Done, parent: Any) -> QMenu:
    sub = QMenu(MENU, menu)
    _mark(sub.menuAction(), "adapted from")
    sub.setToolTipsVisible(True)
    sub.menuAction().setToolTip(MENU_TIP)
    linked = {l.source for l in af.sources(project, chapter_id)}
    saved = bool(getattr(project, "project_path", ""))
    for s, ms in project.iter_manuscripts():
        if (s or None) == (scope or None) or not ms.chapters:
            continue
        name = project.scope_label(s)
        kind = pk.label(pk.kind_of(project, s)) if pk.mixed(project) else ""
        m = sub.addMenu(f"{'📖' if s is None else '📘'} {name}" + (f" · {kind}" if kind else ""))
        _mark(m.menuAction(), "manuscript")
        for ch in ms.chapters:
            act = m.addAction(_short(f"{ch.number}. {ch.title}", 50))
            _mark(act, ch.id)
            act.setToolTip(f"{ch.number}. {ch.title}")
            act.setCheckable(True)
            act.setChecked(ch.id in linked)
            act.setEnabled(saved)
            act.triggered.connect(lambda on, sid=ch.id: _toggle(project, chapter_id, sid,
                                                               on, done))
    if not saved:
        sub.menuAction().setToolTip("Save the project first: the links are kept in the file "
                                    "beside the project.")
    for l in af.changed(project, chapter_id):
        sub.addSeparator()
        t = _short(title(project, l.source) or short_name(project, l.source))
        act = sub.addAction(f"Show what changed in “{t}”")
        _mark(act, "show")
        act.setToolTip(changed_line(project, l) + ".")
        act.triggered.connect(lambda _=False, ll=l: _say_back(done, show_changes(parent,
                                                                                 project, ll)))
        act = sub.addAction(f"Mark as reviewed (“{t}”)")
        _mark(act, "reviewed")
        act.setToolTip("This part is up to date with it as it is now.")
        act.triggered.connect(lambda _=False, ll=l: done(reviewed(project, ll), None))
    return sub


def _as_menu(menu: QMenu, project: Any, links: List[af.Link], open_part: Callable) -> QMenu:
    sub = QMenu(AS_MENU, menu)
    _mark(sub.menuAction(), "adapted as")
    sub.setToolTipsVisible(True)
    sub.menuAction().setToolTip("The parts made from this one. Pick one to open it.")
    for l in links:
        act = sub.addAction(_short(f"Open {as_name(project, l.adaptation)}", 60))
        act.setToolTip(f"Open {as_name(project, l.adaptation)}")
        _mark(act, l.adaptation)
        scope, _ch = _find(project, l.adaptation)
        act.triggered.connect(lambda _=False, s=scope, c=l.adaptation: open_part(s, c))
    return sub


def as_name(project: Any, chapter_id: str) -> str:
    """"Episode 1 of The Fall (“Low Tide”)"."""
    t = title(project, chapter_id)
    return (f"{short_name(project, chapter_id)} of {manuscript_name(project, chapter_id)}"
            + (f" (“{t}”)" if t else ""))


def _say_back(done: Done, message: str) -> None:
    if message:
        done(message, None)


def _toggle(project: Any, adaptation_id: str, source_id: str, on: bool, done: Done) -> None:
    try:
        a, s = title(project, adaptation_id), title(project, source_id)
        where = manuscript_name(project, source_id)
        if on:
            ok = af.link(project, adaptation_id, source_id)
            text = (f"“{a}” is adapted from “{s}” ({where})." if ok else
                    "The link could not be saved (the file beside the project could not be "
                    "written). Nothing was changed.")
            undo = (lambda: _toggle(project, adaptation_id, source_id, False,
                                    lambda *_a: done("Link taken away.", None))) if ok else None
        else:
            ok = af.unlink(project, adaptation_id, source_id)
            text = (f"“{a}” is no longer marked as adapted from “{s}”. Both are unchanged."
                    if ok else "The link could not be taken away. Nothing was changed.")
            undo = (lambda: _toggle(project, adaptation_id, source_id, True,
                                    lambda *_a: done("Link put back.", None))) if ok else None
        done(text, undo)
    except Exception as e:                       # never escape a slot
        print(f"[adapted from] {e}")


# ── Show what changed · Mark as reviewed ──────────────────────────────

def show_changes(parent: Any, project: Any, link: af.Link) -> str:
    """Open the compare view on the saved copy; "" when shown, else what to
    say instead."""
    try:
        _scope, ch = _find(project, link.source)
        if ch is None:
            return "That part is no longer in the project."
        if not af.is_changed(project, link):
            return f"“{ch.title}” is as it was when this part was made from it."
        copy = af.saved_copy(project, link)
        if copy is None:
            return (f"The copy of “{ch.title}” from {af.when(link) or 'then'} is no longer kept "
                    "(saved copies go after 14 days), so what changed can't be shown. Read it "
                    "and Mark as reviewed when this part is up to date.")
        open_compare(parent, ch, Path(project.project_path).parent, *copy)
        return ""
    except Exception as e:                       # never escape a slot
        print(f"[adapted from] compare: {e}")
        return "What changed could not be shown."


def reviewed(project: Any, link: af.Link) -> str:
    try:
        if af.mark_reviewed(project, link.adaptation, [link.source]):
            return (f"Marked as reviewed: “{title(project, link.adaptation)}” is up to date "
                    f"with “{title(project, link.source)}”.")
        return "Nothing to mark: it is up to date already."
    except Exception as e:
        print(f"[adapted from] reviewed: {e}")
        return "It could not be marked (the file beside the project could not be written)."


def _link_of(project: Any, href: str) -> Optional[af.Link]:
    _what, _, rest = href.partition(":")
    aid, _, sid = rest.partition(":")
    return next((l for l in af.sources(project, aid) if l.source == sid), None)


def on_link(parent: Any, project: Any, href: str) -> str:
    """``adapt-show:<part>:<source>`` or ``adapt-ok:…``; the message to show."""
    link = _link_of(project, href) if project is not None else None
    if link is None:
        return "That link is no longer there."
    if href.startswith("adapt-show:"):
        return show_changes(parent, project, link)
    return reviewed(project, link)


def _links_html(link: af.Link) -> str:
    key = f"{link.adaptation}:{link.source}"
    return (f" · <a href='adapt-show:{key}'>Show what changed</a>"
            f" · <a href='adapt-ok:{key}'>Mark as reviewed</a>")


# ── The quiet notes ────────────────────────────────────────────────────

def tree_notes(project: Any) -> Dict[str, str]:
    """Chapter id → the lines its tree hover gains ("" for none): one pass
    for the whole tree. {} for a project with no links."""
    links = af.all_links(project) if project is not None else []
    if not links:
        return {}
    out: Dict[str, List[str]] = {}
    for aid in dict.fromkeys(l.adaptation for l in links):
        lines = [f"Adapted from {full_name(project, l.source)}"
                 for l in af.sources(project, aid)]
        for l in af.changed(project, aid):
            lines.append(f"{changed_line(project, l)}: right-click ▸ {MENU} ▸ Show what "
                         "changed, or Mark as reviewed")
        out.setdefault(aid, []).extend(lines)
    for sid in dict.fromkeys(l.source for l in links):
        for l in af.adaptations(project, sid):
            out.setdefault(sid, []).append(f"Adapted as {as_name(project, l.adaptation)}: "
                                           f"right-click ▸ {AS_MENU} to open it")
    return {cid: "\n" + "\n".join(lines) for cid, lines in out.items()}


def series_note(project: Any, parts: List[Any]) -> str:
    """The series page's What's next line gains, for parts of this
    manuscript whose source changed (rich text; "" for none)."""
    out = []
    for ch in parts:
        for l in af.changed(project, getattr(ch, "id", "")):
            n = getattr(ch, "number", 0) or 0
            t = html.escape(getattr(ch, "title", "") or "")
            out.append(f"{html.escape(source_name(project, l.source))} changed since "
                       f"{html.escape(word(project, ch.id))}{f' {n}' if n else ''}"
                       f"{f' “{t}”' if t else ''} was written" + _links_html(l))
    if not out:
        return ""
    more = len(out) - MAX_NOTES
    return "<br>" + "<br>".join(out[:MAX_NOTES]) + (
        f"<br>and {more} more (each part's hover in Write lists them)" if more > 0 else "")


def card_note(project: Any, chapter_id: str) -> str:
    """The next-fix card's status line, for the open part (rich text)."""
    if project is None or not chapter_id:
        return ""
    links = af.changed(project, chapter_id)
    return "".join(f"<br>{html.escape(changed_line(project, l))}" + _links_html(l)
                   for l in links[:MAX_NOTES])


def on_chapter_loaded(queue: Any) -> None:
    """The card's first line for the chapter just opened gains the note."""
    try:
        project, chapter = queue.cc.project, queue.cc.chapter
        note = card_note(project, getattr(chapter, "id", ""))
        if note:
            queue.card.status.setText(queue.card.status.text() + note)
    except Exception as e:                       # the card still shows
        print(f"[adapted from] card: {e}")


def on_card_link(queue: Any, href: str) -> None:
    try:
        project = getattr(queue.cc, "project", None)
        message = on_link(queue.card, project, href)
        if href.startswith("adapt-ok:"):
            queue.chapter_loaded()               # the note goes
        if message:
            card = queue.card
            card.status.setText(html.escape(message) + "<br>" + card.status.text())
    except Exception as e:                       # never escape a slot
        print(f"[adapted from] card link: {e}")


# ── Hosts ──────────────────────────────────────────────────────────────

def add_to_chapter_menu(tree: Any, menu: QMenu) -> None:
    """The tree's chapter right-click (the call in ``manuscript_tree.add_move_menu``):
    Adapted from ▸ (and Adapted as ▸) after Move to ▸."""
    me = tree.me
    project = tree._project()
    target = getattr(tree, "_menu_target", None)
    if target is None:
        ch = me._get_context_chapter()
        if ch is None:
            return
        target = (tree._active(), ch.id)
    scope, cid = target
    acts = menu.actions()
    move = next((i for i, a in enumerate(acts) if a.menu() is not None
                 and a.text() == "Move to"), None)
    before = acts[move + 1] if move is not None and move + 1 < len(acts) else None

    def done(message: str, undo) -> None:
        tree.announce(message, undo=undo is not None, undo_fn=undo)
        tree.rebuild()
        refresh_card(me)
    add_menus(menu, project, scope, cid, done, parent=me,
              open_part=lambda s, c: tree.open_chapter(s, c), before=before)


def refresh_card(me: Any) -> None:
    """The open part's card shows the note as it is now (only while the card
    is at its first line, not part way through a list of fixes)."""
    try:
        ce = getattr(me, "current_chapter_editor", None)
        queue = getattr(getattr(ce, "companion", None), "queue", None)
        if queue is not None and queue.card.fix is None and not queue.entries:
            queue.chapter_loaded()
    except Exception as e:
        print(f"[adapted from] card refresh: {e}")


def delete_note(project: Any, chapter_id: str) -> str:
    """The line the Delete question gains for a part with links ("")."""
    try:
        froms, tos = af.involved(project, chapter_id)
    except Exception:
        return ""
    lines = []
    for l in froms:
        lines.append(f"It is adapted from {full_name(project, l.source)}: the link goes; "
                     f"that {word(project, l.source)} is kept.")
    for l in tos:
        lines.append(f"{full_name(project, l.adaptation)} is adapted from it: the link goes; "
                     f"that {word(project, l.adaptation)} is kept.")
    return ("\n\n" + "\n".join(lines)) if lines else ""


def several_note(project: Any, chapter_ids: Any) -> str:
    """G.19 (G.2 (e)): the line a question about removing several parts
    gains when any has links (Bulk Cut Chapters, Drop novella); ""
    otherwise: "2 of them are linked by Adapted from: the links go; the
    linked parts are kept"."""
    try:
        linked = [c for c in chapter_ids or [] if any(af.involved(project, c))]
    except Exception:
        return ""
    if not linked:
        return ""
    n = len(linked)
    return (f"{n} of them {'is' if n == 1 else 'are'} linked by Adapted from: the "
            f"link{'' if n == 1 else 's'} go; the linked parts are kept.")


def html_note(project: Any, chapter_ids: Any) -> str:
    """``several_note`` as a paragraph for a rich-text question ("")."""
    import html as _html
    line = several_note(project, chapter_ids)
    return f"<br><br>{_html.escape(line)}" if line else ""


def forget_deleted(project: Any, chapter_id: str) -> None:
    try:
        af.forget_chapter(project, chapter_id)
    except Exception as e:
        print(f"[adapted from] not dropped: {e}")
