"""Analyze ▾ entries run as Critique reports (piece D.5).

The editor's six analyses used to open a result window each
(``ProseAnalysisDialog``, ``PromiseCheckDialog``) offering only Copy and
Close. Each entry is now a shortcut: it switches to the Critique (Revise ▸
Critique, or its own window when it is out) and runs the matching reports
on the chapter open in Write (``src/ai/analysis_reports``), where the
result is rated, saved, exported and kept in the critique history.

Each analysis's main tab starts with a line of links, so nothing the old
windows did is lost and nothing is added to a menu or a button row:

* **Run again** (the Promise Check window's "Run Check");
* **Copy** (the old windows' "Copy to Clipboard").

The old windows and their "Show in a window (old)" link were retired in
D.11; the Critique itself can go in its own window (Critique ▸ Critique in
Its Own Window). Without a Critique (an editor on its own, outside the
app), an entry says where to run it.
"""

from __future__ import annotations

from typing import Any, Optional

from src.ui import notify

def install(grader) -> None:
    """Give the Critique the new report kinds' tab names (once per class)."""
    from src.ai.analysis_reports import LABELS
    for kind, label in LABELS.items():
        grader.REPORT_TAB_LABELS.setdefault(kind, label)


def main_window_of(widget) -> Optional[Any]:
    """The main window (the one with the Critique), from any widget in it or
    in one of its detached windows."""
    w = widget
    while w is not None:
        if hasattr(w, "grader_widget") and hasattr(w, "manuscript_editor"):
            return w
        w = w.parent() if hasattr(w, "parent") else None
    try:
        from PyQt6.QtWidgets import QApplication
        for top in QApplication.topLevelWidgets():
            if hasattr(top, "grader_widget") and hasattr(top, "manuscript_editor"):
                return top
    except Exception:
        pass
    return None


# ── Running ────────────────────────────────────────────────────────────

def run(chapter_editor, key: str, stay: bool = False, on_done=None, on_progress=None) -> bool:
    """The Analyze ▾ entry ``key``: run its reports in the Critique. Returns
    False (and says where to run it) when there is no Critique to run in.
    ``stay`` (D.19): the writer stays on Write while it runs (its card is in
    the Companion, ``review_cards``); ``on_done(report, error)`` and
    ``on_progress(message)`` are the Critique's own hooks."""
    try:
        mw = main_window_of(chapter_editor)
        grader = getattr(mw, "grader_widget", None)
        if grader is None:
            return _no_critique(chapter_editor, key)
        return run_in(grader, chapter_editor, key, mw, stay=stay, on_done=on_done,
                      on_progress=on_progress)
    except Exception as e:                        # never let an exception escape a slot
        print(f"[analysis] could not run {key}: {e}")
        return False


def run_in(grader, chapter_editor, key: str, main_window=None, stay: bool = False,
           on_done=None, on_progress=None) -> bool:
    from src.ai.analysis_reports import ITEMS, RUN_KIND_PREFIX
    label, kinds = ITEMS[key]
    text = chapter_editor.editor.toPlainText()
    if not text.strip():
        notify.empty(chapter_editor, "Empty Chapter", "Write some of the chapter first, then "
                     f"run “{label}”.")
        return False
    worker = getattr(grader, "_worker", None)
    if worker is not None and worker.isRunning():
        notify.empty(chapter_editor, "Critique running",
                     "A critique is already running in the Critique. Wait for it to finish, "
                     "or press Stop there, then run this again.")
        return False
    chapter = chapter_editor.chapter
    try:
        chapter_editor.save_to_model()
    except Exception as e:
        print(f"[analysis] could not sync the chapter: {e}")
    grader.set_current_chapter(text, chapter.title)
    if main_window is not None and not stay:
        from src.ui import screen_groups
        screen_groups.show(main_window, grader)         # D.4: raises its window when out
    grader.scope_single_radio.setChecked(True)
    chapters = [{"title": chapter.title or f"Chapter {chapter.number}", "text": text,
                 "index": _index_of(chapter_editor), "scope": grader._active_scope(),
                 "id": getattr(chapter, "id", "") or ""}]
    grader._start_critique(chapters, list(kinds), run_kind=RUN_KIND_PREFIX + key,
                           on_done=on_done, on_progress=on_progress)
    show = lambda *_: _safe(_show_result, grader, kinds[0])
    worker = grader._worker
    if worker is not None and worker.isRunning():
        worker.finished.connect(show)
    else:                                    # already done: after its result is drawn
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, show)
    grader._analysis_chapter_editor = chapter_editor
    return True


def _index_of(chapter_editor) -> int:
    ms = getattr(chapter_editor, "manuscript", None)
    chapters = getattr(ms, "chapters", None) or []
    for i, c in enumerate(chapters):
        if c is chapter_editor.chapter or getattr(c, "id", None) == getattr(chapter_editor.chapter, "id", ""):
            return i
    return 0


def _show_result(grader, kind) -> None:
    """Open the analysis's main tab and bring the results into view."""
    tabs = grader.results_tabs
    label = grader.REPORT_TAB_LABELS.get(kind, "")
    for i in range(tabs.count()):
        if tabs.tabText(i) == label:
            tabs.setCurrentIndex(i)
            break
    from PyQt6.QtWidgets import QScrollArea
    from src.ui.kind_words import kid
    scroll = kid(grader, QScrollArea)
    if scroll is not None and scroll.widget() is not None:     # the report at the top
        from PyQt6.QtCore import QPoint
        scroll.verticalScrollBar().setValue(tabs.mapTo(scroll.widget(), QPoint(0, 0)).y())


def _safe(fn, *args) -> None:
    try:
        fn(*args)
    except Exception as e:                       # an exception escaping a Qt slot aborts PyQt6
        print(f"[analysis] {e}")


# ── The links on an analysis's tab ─────────────────────────────────────

def tab_links(kind: Any) -> str:
    """HTML for the top of the tab, or "" when ``kind`` is no analysis's
    main report."""
    from src.ai.analysis_reports import AnalysisKind, item_for_kind
    from src.ui.ui_kit import PALETTE
    if kind == AnalysisKind.CLAIMS:              # G.9: View: Claims · Quotes
        from src.ui import quote_ledger_ui
        return quote_ledger_ui.view_links("claims")
    key = item_for_kind(kind)
    if not key:
        return ""
    links = [f"<a href='analysis:again:{key}'>Run again</a>",
             f"<a href='analysis:copy:{key}'>Copy</a>"]
    return (f"<p style='font-size:12px; color:{PALETTE['ink_faint']};'>"
            "From More reports ▾ in Write's Feedback · " + " · ".join(links) + "</p>")


def on_link(grader, url: str) -> None:
    """``analysis:<action>:<key>`` and ``wa-goto:`` (a quote) links."""
    try:
        if url.startswith("wa-goto:"):
            from src.ai.text_links import parse_link
            parsed = parse_link(url)
            issues = getattr(getattr(grader, "scorecard", None), "issues", None)
            if parsed and issues is not None:
                issues.show_requested.emit(parsed[0], parsed[1], 0)
            return
        _, action, key = (url.split(":", 2) + ["", ""])[:3]
        if action.startswith("claims-"):           # F.8: the claims report's links
            from src.ui import claims_report_ui
            claims_report_ui.on_link(grader, action, key)
        elif action.startswith("paper-"):          # Z.16: the paper's Form report
            from src.ui import paper_checks_ui
            paper_checks_ui.on_link(grader, action, key)
        elif action == "copy":
            _copy(grader, key)
        elif action in ("again", "old"):      # "old": a link from before D.11 runs it again
            ce = _chapter_editor(grader)
            if ce is None:
                notify.empty(grader, "No chapter open", "Open the chapter in Write first.")
            else:
                run(ce, key)
    except Exception as e:                       # never let an exception escape a slot
        print(f"[analysis] link {url}: {e}")


def _chapter_editor(grader):
    mw = main_window_of(grader)
    ce = getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)
    return ce or getattr(grader, "_analysis_chapter_editor", None)


def _copy(grader, key: str) -> None:
    from PyQt6.QtWidgets import QApplication
    from src.ai.analysis_reports import ITEMS
    kind = ITEMS[key][1][0]
    browser = (getattr(grader, "_report_tabs", {}).get(kind) or (None,))[0]
    text = browser.toPlainText() if browser is not None else ""
    if text:
        QApplication.clipboard().setText(text)
        notify.done(grader, "Copied", "Report copied to the clipboard.")


def _no_critique(chapter_editor, key: str) -> bool:
    from src.ai.analysis_reports import ITEMS
    label = ITEMS.get(key, (key,))[0]
    notify.empty(chapter_editor, label,
                 f"“{label}” runs as a report in the Critique (Revise ▸ Critique). "
                 "Run it from Write in the main window.")
    return False
