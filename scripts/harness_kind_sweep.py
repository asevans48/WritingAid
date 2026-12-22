"""F.15: the harness's sweep of the new kinds.

Every main screen (the five groups' pages, the side panels, the sidebar,
the tiled windows) is drawn for one sample project of each kind
(``kind_samples``: long titles, a renamed 20-letter word, cues, speakers,
sources, a chapter's video, a published part), as the app shows it with the
kind's words (``kind_words``). On top of rule 12's checks, each screen is
checked for **novel words left on screen**: "Chapter", "Novella" or
"Manuscript" shown in a project of another kind, outside the writer's own
names and text and the kind list itself (the Prose Profile's Kind row,
where the words are meant).

Screens are named ``kinds_<kind>_<screen>``. Drawn, not counted: each
kind's counts are reported beside the baseline (``kinds``) and compared
with the figures recorded for the kind (``screens_baseline.json``,
``"kinds"``).
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kind_samples  # noqa: E402

KINDS = kind_samples.NEW_KINDS
PAGES = ("write", "plot", "characters", "world", "attributions", "visuals", "prose_profile",
         "critique", "video_studio", "publishing", "assistant")   # D.17: outline retired
PANELS = ("companion", "planner", "feedback", "preview")     # E.8: Preview at the first look
WINDOWS = ("improve", "improve_critique")          # the Improve window, with a sample reply
TILED = ("write_tiled", "critique_tiled", "publishing_tiled", "prose_profile_tiled")
DIALOGS = ("import_guide", "json_import", "chapter_deck")   # long texts F.1 left (one kind)
SCREENS: Dict[str, Tuple[str, str]] = {}
for _k in KINDS:
    for _s in PAGES + PANELS + TILED + WINDOWS:
        SCREENS[f"kinds_{_k}_{_s}"] = (_k, _s)
for _s in DIALOGS:
    SCREENS[f"kinds_podcast_{_s}"] = ("podcast", _s)

# Counted for each kind on the count project, beside F.1's write,
# prose_profile, critique, attributions, characters and plot (rule 13).
MORE_COUNTED = ("world", "visuals", "video_studio", "publishing", "assistant")
# D.17 retired "outline" (the sidebar's Chapter Outline tab): its beats are
# the Planner's Events tab, counted for each kind as "planner".
COUNT_KEYS = ("buttons", "menu_items", "sections", "inner_tabs")

WORDS = re.compile(r"\b(chapters?|novellas?|manuscripts?|books?)\b", re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")


def describe(name: str) -> str:
    kind, screen = SCREENS[name]
    return (f"{screen.replace('_', ' ')} for a {kind.replace('_', ' ')} sample, its words "
            "on screen, no novel word left (F.15)")


def _sample(kind: str):
    folder = Path(tempfile.mkdtemp(prefix=f"kinds_{kind}_", dir=os.environ.get("HOME")))
    return kind_samples.build(kind, folder)


def build(h: Any, name: str):
    """(window, focus) for one sweep screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind, screen = SCREENS[name]
    p = _sample(kind)
    pk.set_current(p)
    kind_words.install_filter()
    avail = QApplication.primaryScreen().availableGeometry()
    if screen in PANELS:
        from src.ui.manuscript_editor import ChapterEditor
        ed = ChapterEditor(p.manuscript.chapters[0], project=p)
        h._show_full(ed)
        panel = h.PANELS[screen](ed)
        ed._show_right_panel(panel)
        kind_words.relabel(ed)
        ed.setProperty("kinds_project", p)
        return ed, panel
    if screen in WINDOWS:                         # the Improve window on this kind
        win, _ = h._improve(p, h.IMPROVE_SCREENS[screen])
        kind_words.relabel(win)
        win.setProperty("kinds_project", p)
        return win, win
    if screen == "chapter_deck":                  # F.10's deck editor, its own words
        win, _ = h._window_screen("vs_chapter_deck", p)
        kind_words.relabel(win)
        win.setProperty("kinds_project", p)
        return win, win
    if screen in DIALOGS:
        module, cls, _what = h.DIALOG_SCREENS[screen]
        dlg = getattr(__import__(module, fromlist=[cls]), cls)()
        dlg.show()
        kind_words.relabel(dlg)
        dlg.setProperty("kinds_project", p)
        return dlg, dlg
    base = screen[:-len("_tiled")] if screen.endswith("_tiled") else screen
    w = h._page(base, p)
    if hasattr(w, "set_manuscript") and base == "attributions":
        w.set_manuscript(p.manuscript)
    if screen.endswith("_tiled"):
        from src.ui import screen_groups
        share = max(420, int(avail.width() * screen_groups.SHARE))
        if base == "write":                       # what the main window keeps
            share = avail.width() - share
        w.resize(share, avail.height())
        w.move(avail.topLeft())
        w.show()
        w.setProperty("harness_share", share)
    else:
        h._show_full(w)
    tree = getattr(w, "manuscript_tree", None)
    if tree is not None:
        tree.rebuild()
    kind_words.relabel(w)
    w.setProperty("kinds_project", p)
    return w, w


# ── Novel words left on screen ─────────────────────────────────────────

def _plain(text: str) -> str:
    text = TAG.sub(" ", text or "")
    return (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
            .replace("&gt;", ">").replace("&&", "&"))


def _writers(p: Any) -> List[str]:
    """What the writer typed or named: never counted as a left-over word."""
    from src.models import project_kind as pk
    out = list(pk._names(p))
    for _scope, ms in p.iter_manuscripts():
        for ch in ms.chapters:
            out.extend(line for line in (ch.content or "").splitlines() if line.strip())
    return sorted(set(out), key=len, reverse=True)


def _meant(widget: Any, top: Any) -> bool:
    """The kind list itself (where the novel words are meant), or the
    writer's own text being edited."""
    from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit, QTextEdit
    w = widget
    while w is not None and w is not top.parentWidget():
        if type(w).__name__ in ("KindRow", "NewProjectBox", "EnhancedTextEditor"):
            return True
        if w.property("kind_words_meant"):
            return True
        w = w.parentWidget()
    if isinstance(widget, (QTextEdit, QPlainTextEdit)) and not widget.isReadOnly():
        return True                                # the writer types here
    if isinstance(widget, QLineEdit) and widget.text():
        return True
    return False


def shown_texts(top: Any, focus: Any) -> List[Tuple[str, Any, str]]:
    """(where, widget, text) for every piece of text visible in ``focus``."""
    from PyQt6.QtWidgets import (
        QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit, QListWidget, QTabBar,
        QTableWidget, QTextEdit, QPlainTextEdit, QTreeWidget, QTreeWidgetItemIterator,
    )
    out: List[Tuple[str, str]] = []

    def vis(w):
        return w.isVisibleTo(top)
    for w in focus.findChildren(QLabel):
        if vis(w) and w.text():
            out.append((f"label in {type(w.parentWidget()).__name__}", w, w.text()))
    for w in focus.findChildren(QAbstractButton):
        if vis(w) and w.text():
            out.append(("button", w, w.text()))
    for w in focus.findChildren(QGroupBox):
        if vis(w) and w.title():
            out.append(("group", w, w.title()))
    for w in focus.findChildren(QTabBar):
        if vis(w):
            out.extend(("tab", w, w.tabText(i)) for i in range(w.count()))
    for w in focus.findChildren(QComboBox):
        if vis(w) and w.currentText():
            out.append(("list", w, w.currentText()))
    for w in focus.findChildren(QLineEdit):
        if vis(w) and not w.text() and w.placeholderText():
            out.append(("placeholder", w, w.placeholderText()))
    for w in focus.findChildren((QTextEdit, QPlainTextEdit)):
        if vis(w):
            if w.toPlainText():
                out.append((f"text in {type(w).__name__}", w, w.toPlainText()))
            if w.placeholderText():
                # G.19: a placeholder is checked even behind text (the samples'
                # chapters are never empty, so Write's was never seen).
                out.append(("placeholder", w, w.placeholderText()))
    for w in focus.findChildren(QTreeWidget):
        if not vis(w):
            continue
        head = w.headerItem()
        out.extend(("header", w, head.text(c)) for c in range(w.columnCount()))
        it = QTreeWidgetItemIterator(w)
        while it.value():
            item = it.value()
            if not item.isHidden():
                out.extend(("tree", w, item.text(c)) for c in range(w.columnCount()))
            it += 1
    for w in focus.findChildren(QListWidget):
        if vis(w):
            out.extend(("list", w, w.item(i).text()) for i in range(w.count())
                       if not w.item(i).isHidden())
    for w in focus.findChildren(QTableWidget):
        if vis(w):
            for c in range(w.columnCount()):
                hi = w.horizontalHeaderItem(c)
                if hi is not None:
                    out.append(("header", w, hi.text()))
    if focus is top and top.windowTitle():
        out.append(("window title", top, top.windowTitle()))
    return out


def left_over(top: Any, focus: Any) -> List[str]:
    """Novel words shown in a project of another kind ("where: …text…")."""
    p = top.property("kinds_project")
    if p is None:                                  # another piece's screen of a kind
        from src.models import project_kind as pk
        p = pk.current()
        if p is None or pk.unchanged(p):
            return []
    mine = _writers(p)
    found: List[str] = []
    seen = set()
    from src.ui import source_words                # Z.11b: "source" on a paper's screen
    cite = source_words.word_pattern(p)
    for where, widget, text in shown_texts(top, focus):
        if _meant(widget, top):
            continue
        plain = _plain(text)
        for name in mine:
            if name and name in plain:
                plain = plain.replace(name, " ")
        plain = re.sub(r"“[^”]*”", " ", plain)                    # the writer's words, quoted
        hits = list(WORDS.finditer(plain))
        if cite is not None:
            hits += list(cite.finditer(plain))
        for m in hits:
            s = max(0, m.start() - 30)
            snippet = " ".join(plain[s:m.end() + 30].split())
            key = (where, snippet)
            if key not in seen:
                seen.add(key)
                found.append(f"{where}: …{snippet}…")
    return found


def problems(top: Any, focus: Any) -> List[str]:
    found = left_over(top, focus)
    if not found:
        return []
    shown = len(found) if os.environ.get("HARNESS_ALL_WORDS") else 8
    return [f"{len(found)} novel word(s) left on screen (F.15): " + "; ".join(found[:shown])
            + (" …" if len(found) > shown else "")]


# ── Counts (rule 13) ───────────────────────────────────────────────────

def counts(h: Any, app: Any, kind: str, p: Any) -> Dict[str, Any]:
    """The side panels and the chapter text's right-click for one kind, on
    the count project ``p`` (already of ``kind`` and current)."""
    from PyQt6.QtWidgets import QMenu
    from src.ui import kind_words
    from src.ui.manuscript_editor import ChapterEditor
    out: Dict[str, Any] = {}
    for panel in PANELS:
        try:
            ed = ChapterEditor(p.manuscript.chapters[0], project=p)
            h._show_full(ed)
            w = h.PANELS[panel](ed)
            ed._show_right_panel(w)
            kind_words.relabel(ed)
            h._settle(app)
            c = h.count_widget(w)
            out[f"{kind} {panel}"] = {k: c[k] for k in COUNT_KEYS}
            ed.close()
        except Exception as e:
            out[f"{kind} {panel}"] = {"error": str(e)[:200]}
    try:
        ed = ChapterEditor(p.manuscript.chapters[0], project=p)
        h._show_full(ed)
        h._settle(app)
        captured = []
        original = QMenu.exec
        QMenu.exec = lambda self, *a, **k: captured.append(self)
        try:
            cur = ed.editor.textCursor()
            cur.setPosition(9)
            ed.editor.setTextCursor(cur)
            ed._show_context_menu(ed.editor.cursorRect().center())
            cur.setPosition(0)
            cur.setPosition(40, cur.MoveMode.KeepAnchor)
            ed.editor.setTextCursor(cur)
            ed._show_context_menu(ed.editor.cursorRect().center())
        finally:
            QMenu.exec = original
        for menu in captured:
            kind_words.relabel_menu(menu)
        if len(captured) == 2:
            for key, menu in zip(("text_no_selection", "text_selection"), captured):
                out[f"{kind} right-click {key}"] = {
                    "menu_items": h._menu_items(menu),
                    "menu_items_itemised": h._menu_items(menu, itemised=True)}
        ed.close()
    except Exception as e:
        out[f"{kind} right-click"] = {"error": str(e)[:200]}
    return out


def compare(kinds: Dict[str, Any], baseline: Dict[str, Any]) -> List[str]:
    """Each kind's count above its recorded figure (``baseline["kinds"]``),
    or, where none is recorded, above the Novel's for the same screen."""
    rises = []
    recorded = baseline.get("kinds", {}) or {}
    for key, now in kinds.items():
        if isinstance(now, dict) and "error" in now:            # G.19: never dropped in silence
            rises.append(f"kind {key}: could not be counted: {now['error']}")
            continue
        if not isinstance(now, dict):
            continue
        kind, _, screen = key.partition(" ")
        if screen.startswith("right-click "):
            novel = {"menu_items": baseline.get("right_click", {}).get(screen.split(" ", 1)[1])}
        else:
            novel = baseline.get("screens", {}).get(screen, {})
        allowed = recorded.get(key) or novel
        for k in COUNT_KEYS:
            if k in now and allowed.get(k) is not None and now[k] > allowed[k]:
                rises.append(f"kind {key}: {k} {allowed[k]} → {now[k]}"
                             + ("" if key in recorded else " (above the Novel's)"))
    return rises
