"""Review's results as cards in the Companion (piece D.19).

Asked for by the writer (29 Nov 2026): "for things like tests and the items
in the review tab of the write module, lets make those element appear in
the companion sidebar ... I think critique is great for a deep dive".
Settled the same day (checklist section 3, D.16 to D.19 (b) to (d)).

What started from Write's ribbon ▸ Review shows what it found in the
Companion's third view, **Results** (``companion_views.TESTS_NAME``), above
the Tests cards, each a D.15 card (``test_result_card.Card``):

* **🔍 Analyze ▾'s six single reports** still run as reports in the
  Critique, where they are rated and kept (D.5). The writer stays on Write:
  a card says the report is under way (Cancel is the Critique's Stop), then
  shows the report's first five findings with Go to, Right · Not right
  where the Critique has them (the Critique's own count, ``answer_scores_ui``,
  so an answer on either counts once), and **Open in the Critique ▸**.
  Shift held on the entry goes to the Critique as before. **Critique this
  chapter (all reports)** is unchanged: the deep dive.
* **Style issues panel…** and **Check consistency…** (✓ Checks ▾, and
  Analyze ▾'s Check consistency…) show their first five findings as a card,
  with **Open the full list ▸**: the Next fixes card stepping through every
  style issue, or the Consistency check box. Shift held on the entry opens
  those as before.

Nothing is run twice and nothing new is stored: a card is a view of a
result that already has a home (the Critique's kept report, the editor's
style flags, the consistency check). An Analyze report kept in the
Critique's history that is current for the chapter (the same number of
words) shows its card, folded, when the chapter opens. Which cards are open
is remembered while the app runs (``test_result_card._SHOWN``), never stored.
"""

from __future__ import annotations

import html
import re
import weakref
from datetime import datetime
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from src.ui.test_result_card import Card

ANALYZE, STYLE, CONSISTENCY = "analyze", "style", "consistency"
FROM = {ANALYZE: "Review ▸ 🔍 Analyze", STYLE: "Review ▸ ✓ Checks",
        CONSISTENCY: "Review ▸ ✓ Checks"}
SIGNS = {ANALYZE: "🔍", STYLE: "✓", CONSISTENCY: "✓"}
TITLES = {STYLE: "Style issues", CONSISTENCY: "Consistency (names, spellings)"}
ROWS = 5                          # the first findings; "and N more ▸" opens the rest
SHOWN = 6                         # cards drawn; older ones drop off (nothing is stored)
CRITIQUE_WORDS = "Open in the Critique"
FULL_WORDS = "Open the full list"
SCAN, NEEDS = "Scan", "Needs a model"
_IDS = {"next": 1}
ANALYZE_TIP = (" (runs in the Critique, where it is rated and kept; you stay here and its card "
               "shows in the Companion's Results. Hold Shift to go to the Critique)")
STYLE_TIP = ("The first style issues in the Companion's Results, with Open the full list. Hold "
             "Shift to step through every one in Next fixes, as before.")
CONSISTENCY_TIP = ("Names, spellings, hyphens and numbers across the whole text: the first "
                   "findings in the Companion's Results, with Open the full list. Hold Shift "
                   "for the Consistency check box, as before.")


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _alive(obj: Any) -> bool:
    if obj is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except Exception:
        return True


def _say(text: str, project: Any = None) -> str:
    """The kind's words (decision 18): "chapter" and "manuscript"."""
    try:
        from src.models import project_kind as pk
        for key in ("manuscript", "chapter"):
            text = text.replace("{" + key + "}", pk.word(project, key))
    except Exception:
        text = text.replace("{manuscript}", "manuscript").replace("{chapter}", "chapter")
    return text


def shift_held() -> bool:
    """Shift held as a menu entry is chosen: the older way in (rule 11)."""
    try:
        from PyQt6.QtWidgets import QApplication
        return bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier)
    except Exception:
        return False


def _panel(ce: Any) -> Any:
    panel = getattr(getattr(ce, "companion", None), "panel", None)
    return panel if _alive(panel) and hasattr(panel, "review_cards_box") else None


def _main_window(ce: Any) -> Any:
    """The main window ``ce`` is in (or, for Write in its own window, the
    one whose Write has ``ce`` open); never another window that happens to
    be open (``main_window_of`` falls back to any top-level window)."""
    try:
        w = ce
        while w is not None:
            if hasattr(w, "grader_widget") and hasattr(w, "manuscript_editor"):
                return w
            w = w.parent() if hasattr(w, "parent") else None
        from src.ui.analysis_menu import main_window_of
        mw = main_window_of(ce)
        me = getattr(mw, "manuscript_editor", None)
        return mw if getattr(me, "current_chapter_editor", None) is ce else None
    except Exception:
        return None


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _title_of(chapter: Any) -> str:
    return (getattr(chapter, "title", "") or f"Chapter {getattr(chapter, 'number', '')}").strip()


def _new(source: str, ce: Any, **fields) -> Dict[str, Any]:
    res = {"source": source, "chapter_id": getattr(getattr(ce, "chapter", None), "id", "") or "",
           "date": _now(), "rows": [], "total": 0, "notice": "", "chip": SCAN,
           "_id": _IDS["next"]}
    _IDS["next"] += 1
    res.update(fields)
    return res


# ── In the Companion ───────────────────────────────────────────────────

def install(panel: Any, layout: QVBoxLayout) -> None:
    """The call line in ``companion_views._install``: the cards' box, first
    in the Results view (above the Tests cards)."""
    box = QWidget()
    box.setObjectName("reviewCards")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(6, 6, 2, 0)           # in line with the Tests cards under it
    from src.ui.test_result_card import GAP
    lay.setSpacing(GAP)
    layout.insertWidget(0, box)
    box.hide()
    panel.review_cards_box = box
    panel._review = []                            # results, newest first
    panel._review_running = None                  # the report under way


def count(panel: Any) -> int:
    return len(getattr(panel, "_review", None) or [])


def running(panel: Any) -> bool:
    return getattr(panel, "_review_running", None) is not None


def add(panel: Any, res: Dict[str, Any]) -> Dict[str, Any]:
    """``res`` first; an earlier card of the same entry gives way to it."""
    same = lambda r: r.get("source") == res.get("source") and r.get("key") == res.get("key")
    panel._review = ([res] + [r for r in panel._review if not same(r)])[:SHOWN]
    draw(panel)
    return res


def reveal(ce: Any) -> None:
    """The side panel on the Companion, at Results, at the top."""
    panel = _panel(ce)
    if panel is None:
        return
    try:
        ce._show_right_panel(panel)
        from src.ui import companion_views
        companion_views.show_tests(panel)
        bar = panel.scroll.verticalScrollBar()
        bar.setValue(bar.minimum())
    except Exception as e:
        print(f"[review] {e}")


def _key(res: Dict[str, Any]) -> tuple:
    return ("review", res.get("source"), res.get("key", ""), res.get("date", ""))


def _is_open(res: Dict[str, Any], i: int) -> bool:
    from src.ui.test_result_card import _SHOWN
    chosen = _SHOWN["open"].get(_key(res))
    if chosen is not None:
        return chosen
    return i == 0 and not res.get("stored")


def draw(panel: Any) -> None:
    box = getattr(panel, "review_cards_box", None)
    if box is None or not _alive(box):
        return
    try:
        _draw(panel, box)
    except Exception as e:                        # never in the writer's way
        print(f"[review] cards not drawn: {e}")


def _draw(panel: Any, box: QWidget) -> None:
    from src.ui import companion_views
    from src.ui.ui_kit import relayout
    lay = box.layout()
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.setObjectName("")                   # never found again while it waits to go
            for child in w.findChildren(QWidget):
                child.setObjectName("")
            w.deleteLater()                       # a link may be calling from inside it
    run = panel._review_running
    if run is not None:
        lay.addWidget(RunningCard(panel, run))
    for i, res in enumerate(panel._review):
        lay.addWidget(ReviewCard(panel, res, _is_open(res, i)))
    box.setVisible(lay.count() > 0)
    companion_views.sync_tests(panel, len(getattr(panel, "_tests", None) or []))
    relayout(box)


def cards_of(panel: Any) -> List[Any]:
    """The Review cards drawn now (tests and the harness)."""
    box = getattr(panel, "review_cards_box", None)
    if box is None or not _alive(box):
        return []
    lay = box.layout()
    return [lay.itemAt(i).widget() for i in range(lay.count())
            if lay.itemAt(i).widget() is not None
            and lay.itemAt(i).widget().objectName() == "testResultCard"]


def chapter_loaded(ce: Any) -> None:
    """The call line in ``CompanionController.chapter_loaded``: the cards
    start again with the chapter, and an Analyze report kept in the
    Critique's history that is current for it comes back, folded."""
    panel = _panel(ce)
    if panel is None:
        return
    try:
        _bind(panel, ce)
        if panel._review_running is not None and \
                panel._review_running.get("chapter_id") != getattr(ce.chapter, "id", ""):
            panel._review_running = None
        panel._review = [r for r in stored(ce)][:SHOWN]
        draw(panel)
    except Exception as e:
        print(f"[review] {e}")


def _bind(panel: Any, ce: Any) -> None:
    """A weak reference (as ``tests_cards`` keeps): no cycle between the
    panel and its editor for Python's collector to break at a moment of its
    own."""
    panel._review_ce = weakref.ref(ce)


def _ce(panel: Any) -> Any:
    ref = getattr(panel, "_review_ce", None)
    ce = ref() if ref is not None else None
    return ce if _alive(ce) else None


# ── The cards ──────────────────────────────────────────────────────────

def _row_line(panel: Any, res: Dict[str, Any], n: int, row: Dict[str, Any]) -> str:
    line = _e(row["words"])
    if row.get("go") is not None:
        line += f" <a href='go:{n}'>Go to</a>"
    if row.get("change"):
        line += " <a href='change'>Change…</a>"
    if row.get("retry"):
        line += " <a href='retry'>Try again</a>"
    grader = res.get("_grader")
    section = row.get("section")
    if section is not None and _alive(grader):    # M.2: the Critique's own Right · Not right
        try:
            from src.ui import answer_scores_ui
            links = answer_scores_ui.links(grader, section, row.get("raw") or row["words"])
            line += links.replace("<span style='font-size:11px'>",
                                  "<span style='font-size:10px'>")
        except Exception:
            pass
    return line


def _summary(res: Dict[str, Any]) -> str:
    if res.get("notice"):
        return res["notice"]
    rows = res.get("rows") or []
    return rows[0]["words"] if rows else ""


def _from_line(res: Dict[str, Any]) -> str:
    from src.ui.test_result_card import when
    return " · ".join(b for b in (FROM.get(res.get("source"), "Review"), res.get("read", ""),
                                  when(res)) if b)


def _title(res: Dict[str, Any]) -> str:
    return res.get("title") or TITLES.get(res.get("source"), "Review")


class ReviewCard(Card):
    """One Review result: head, what was read and when, the first findings
    with Go to, "and N more ▸", and the deep dive's link."""

    def __init__(self, panel: Any, res: Dict[str, Any], is_open: bool):
        super().__init__(self._link)
        from src.ui.test_result_card import DISMISS_TIP, _chapter_word
        self.panel, self.res, self.is_open = panel, res, is_open
        sign = SIGNS.get(res.get("source"), "")
        title = _title(res)
        self.set_head(" ".join(b for b in ("▾" if is_open else "▸", sign, title) if b),
                      res.get("chip", ""), self._toggle,
                      DISMISS_TIP.format(chapter=_chapter_word()))
        self.head.setToolTip(("Fold this result" if is_open else "Open this result")
                             + f": {title}")
        self.setProperty("reviewSource", res.get("source"))
        self.add_sub(_from_line(res))
        if not is_open:
            words = _summary(res)
            if words:
                self.add_summary(words)
            return
        rows = res.get("rows") or []
        if res.get("notice"):
            self.add_row(_e(res["notice"])
                         + (" <a href='retry'>Try again</a>" if res.get("retry") else ""))
        for n, row in enumerate(rows[:ROWS]):
            self.add_row(_row_line(panel, res, n, row))
        more = max(0, int(res.get("total") or len(rows)) - min(ROWS, len(rows)))
        if more:
            self.add_fold(f"and {more} more", "more", False)
        if res.get("source") == ANALYZE:
            self.add_fold(CRITIQUE_WORDS, "critique", False)
        else:
            self.add_fold(FULL_WORDS, "full", False)

    def _toggle(self) -> None:
        from src.ui.test_result_card import _SHOWN
        _SHOWN["open"][_key(self.res)] = not self.is_open
        draw(self.panel)

    def _link(self, href: str) -> None:
        on_link(self.panel, self.res, href)


class RunningCard(Card):
    """A report under way: the same head and the Critique's progress line,
    with Cancel (the Critique's Stop)."""

    def __init__(self, panel: Any, run: Dict[str, Any]):
        super().__init__(lambda href, p=panel: _cancel(p) if href == "cancel" else None)
        self.setProperty("reviewSource", run.get("source"))
        self.set_head(" ".join(b for b in (SIGNS.get(run.get("source"), ""), _title(run)) if b),
                      run.get("chip", ""))
        self.add_sub(_from_line(run))
        status = run.get("status") or "Starting…"
        self.progress = self.add_row(f"Running in the Critique: {_e(status)} "
                                     "<a href='cancel'>Cancel</a>")


# ── Links ──────────────────────────────────────────────────────────────

def on_link(panel: Any, res: Dict[str, Any], href: str) -> None:
    try:
        _on_link(panel, res, href)
    except Exception as e:                        # never escape a slot
        print(f"[review] link {href}: {e}")


def _on_link(panel: Any, res: Dict[str, Any], href: str) -> None:
    ce = _ce(panel)
    if href == "dismiss":                         # off the list; nothing stored is touched
        from src.ui.test_result_card import _SHOWN
        panel._review = [r for r in panel._review if r is not res]
        _SHOWN["open"].pop(_key(res), None)
        draw(panel)
    elif href.startswith("go:"):
        rows = res.get("rows") or []
        n = int(href.split(":")[1])
        if ce is not None and 0 <= n < len(rows):
            go_to(ce, rows[n].get("go"))
    elif href.startswith("score:"):               # the Critique's count: once
        grader = res.get("_grader")
        if _alive(grader):
            from src.ui import answer_scores_ui
            answer_scores_ui.on_critique_link(grader, href)
            draw(panel)
    elif href in ("critique", "more") and res.get("source") == ANALYZE:
        open_in_critique(ce, res)
    elif href in ("full", "more"):
        open_full(ce, res)
    elif href == "change" and ce is not None:
        change_model(ce)
    elif href == "retry" and ce is not None and res.get("source") == ANALYZE:
        analyze(ce, res.get("key", ""))


def go_to(ce: Any, where: Any) -> bool:
    """Select the words a finding is about (nothing in the text changes)."""
    if ce is None or not where:
        return False
    kind = where[0]
    if kind == "passage":                         # a quote from the chapter
        from src.ui.feedback_sources import go_to as select
        return select(ce, where[1], where[2] if len(where) > 2 else -1)
    if kind == "qt":                              # the editor's own positions (style flags)
        from PyQt6.QtGui import QTextCursor
        _k, start, end, text = where
        doc = ce.editor.document()
        cursor = QTextCursor(doc)
        n = doc.characterCount() - 1
        cursor.setPosition(min(start, n))
        cursor.setPosition(min(end, n), QTextCursor.MoveMode.KeepAnchor)
        if text and cursor.selectedText() != text:   # the text moved: find the words
            from src.ui.feedback_sources import go_to as select
            return select(ce, text)
        ce.editor.setTextCursor(cursor)
        ce.editor.ensureCursorVisible()
        ce.editor.setFocus()
        return True
    if kind == "range":                           # a consistency occurrence
        _k, chapter_id, start, end, text = where
        if chapter_id == getattr(getattr(ce, "chapter", None), "id", ""):
            from src.ui.feedback_sources import go_to as select
            return select(ce, text, start)
        mw = _main_window(ce)
        if mw is None or not hasattr(mw, "_navigate_to_range"):
            return False
        from PyQt6.QtCore import QTimer           # after the click: the chapter's panel may go
        QTimer.singleShot(0, lambda: _alive(mw) and mw._navigate_to_range(chapter_id, start, end))
        return True
    return False


def _grader_of(ce: Any) -> Any:
    mw = _main_window(ce)
    return getattr(mw, "grader_widget", None) if mw is not None else None


def open_in_critique(ce: Any, res: Dict[str, Any]) -> bool:
    """**Open in the Critique ▸**: the Critique, on the report's tab."""
    mw = _main_window(ce)
    grader = getattr(mw, "grader_widget", None) if mw is not None else None
    if grader is None:
        return False
    from src.ui import analysis_menu, screen_groups
    screen_groups.show(mw, grader)
    kinds = res.get("kinds") or []
    if kinds:
        analysis_menu._safe(analysis_menu._show_result, grader, kinds[0])
    return True


def open_full(ce: Any, res: Dict[str, Any]) -> bool:
    """**Open the full list ▸**: the panel or box the entry opened before."""
    if ce is None:
        return False
    if res.get("source") == STYLE:
        ce._open_style_panel()
        return True
    if res.get("source") == CONSISTENCY:
        ce.consistency_requested.emit()
        return True
    return False


def change_model(ce: Any) -> bool:
    """Change…: the Critique's Analysis model list (Settings' Critique &
    analysis task is its default; rule 2)."""
    mw = _main_window(ce)
    grader = getattr(mw, "grader_widget", None) if mw is not None else None
    if grader is None:
        return False
    from src.ui import screen_groups
    screen_groups.show(mw, grader)
    combo = getattr(grader, "analysis_model_combo", None)
    if combo is not None:
        combo.setFocus()
    return True


# ── 🔍 Analyze ▾: a report in the Critique, its card here ───────────────

def analyze(ce: Any, key: str) -> bool:
    """An Analyze ▾ entry: the report runs in the Critique and the writer
    stays on Write (Shift: the Critique, as before)."""
    from src.ui import analysis_menu
    try:
        panel = _panel(ce)
        mw = _main_window(ce)
        grader = getattr(mw, "grader_widget", None) if mw is not None else None
        if shift_held() or panel is None or grader is None:
            return analysis_menu.run(ce, key)
        from src.ai.analysis_reports import ITEMS
        label, kinds = ITEMS[key]
        run = _new(ANALYZE, ce, key=key, title=label, read=f"“{_title_of(ce.chapter)}”",
                   kinds=list(kinds), status="Starting…", chip=_spec_name(grader))
        _bind(panel, ce)
        panel._review_running = run
        draw(panel)
        reveal(ce)
        wp, wc = weakref.ref(panel), weakref.ref(ce)     # the run may outlive them
        started = analysis_menu.run_in(
            grader, ce, key, mw, stay=True,
            on_done=lambda report, error: _landed(wp(), wc(), run, report, error),
            on_progress=lambda message: _progress(wp(), run, message))
        if not started and _alive(panel) and panel._review_running is run:
            panel._review_running = None          # nothing ran: the line said why
            draw(panel)
        return started
    except Exception as e:                        # never escape a slot
        print(f"[review] could not run {key}: {e}")
        return False


def _spec_name(grader: Any) -> str:
    try:
        spec = grader._analysis_model_spec() or ""
    except Exception:
        spec = ""
    if not spec or spec.startswith("__"):
        return ""
    from src.ai import character_tests as ct
    return ct.short_name(spec.split(":", 1)[-1])


_USING = re.compile(r"^Using (.+) for analysis…$")


def _progress(panel: Any, run: Dict[str, Any], message: str) -> None:
    try:
        if not _alive(panel) or panel._review_running is not run:
            return
        m = _USING.match(message or "")
        if m:
            from src.ai import character_tests as ct
            run["model"] = m.group(1)
            run["chip"] = ct.short_name(m.group(1))
        run["status"] = message
        draw(panel)
    except Exception as e:
        print(f"[review] {e}")


def _cancel(panel: Any) -> None:
    """Cancel: the Critique's Stop (finished reports are kept there)."""
    try:
        run = panel._review_running
        ce = _ce(panel)
        grader = _grader_of(ce) if ce is not None else None
        worker = getattr(grader, "_worker", None)
        if run is None or worker is None:
            return
        from src.ui.critique_live import STOP_TEXT
        if grader.critique_btn.text() == STOP_TEXT and grader.critique_btn.isEnabled():
            grader.critique_btn.click()
        else:
            worker.stop_requested = True
        run["status"] = "Stopping after the report in progress…"
        draw(panel)
    except Exception as e:
        print(f"[review] {e}")


def _landed(panel: Any, ce: Any, run: Dict[str, Any], report: Any, error: Any) -> None:
    """The report came back (or failed): its card, if the chapter it was
    made for is still the one open here (rule 15; it is in the Critique
    either way)."""
    try:
        if not _alive(panel) or not _alive(ce):
            return
        if panel._review_running is run:
            panel._review_running = None
        if getattr(getattr(ce, "chapter", None), "id", "") != run.get("chapter_id"):
            draw(panel)
            return
        res = from_report(_grader_of(ce), report, error, run, ce)
        add(panel, res)
    except Exception as e:
        print(f"[review] {e}")


def _first_sentence(text: str) -> str:
    text = " ".join(str(text or "").split())
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    return (m.group(1) if m else text)[:200]


_LINK_MD = re.compile(r"\s*\[↗[^\]]*\]\([^)]*\)")
_QUOTE = re.compile(r"[\"“]([^\"“”\n]{8,300})[\"”]")


def _clean(line: str) -> str:
    line = _LINK_MD.sub("", line or "")
    line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line)
    line = line.replace("**", "").replace("__", "")
    return " ".join(line.split())


def _where(text: str, words: str) -> Optional[tuple]:
    """A quote in ``words`` found in the chapter: where Go to goes."""
    from src.ai.text_links import locate
    for m in _QUOTE.finditer(words or ""):
        quote = m.group(1)
        if len(quote.split()) < 3:
            continue
        hit = locate(text, quote)
        if hit:
            return ("passage", text[hit[0]:hit[1]], hit[0])
    return None


def _section_lines(section: Any) -> List[str]:
    out: List[str] = []
    for name in ("major_issues", "minor_issues"):
        out += list(getattr(section, name, None) or [])
    for items in (getattr(section, "extra_lists", None) or {}).values():
        out += list(items or [])
    out += list(getattr(section, "suggestions", None) or [])
    for f in getattr(section, "findings", None) or []:
        if f not in out and not str(f).startswith("(analysis error:"):
            out.append(f)
    out += [s for s in (getattr(section, "strengths", None) or []) if s not in out]
    return [str(x) for x in out if str(x or "").strip()]


def _narrative_lines(narrative: str) -> List[str]:
    out = []
    for line in (narrative or "").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        words = _clean(line)
        if words:
            out.append(words)
    return out


def from_report(grader: Any, report: Any, error: Any, run: Dict[str, Any],
                ce: Any) -> Dict[str, Any]:
    """The card of a finished (or failed, or stopped) Analyze report."""
    project = getattr(ce, "project", None)
    res = dict(run)
    res.pop("status", None)
    res["date"] = _now()
    res["_grader"] = grader
    retry = "Run it again from Review ▸ 🔍 Analyze ▾, or here."
    if report is None:
        why = _first_sentence(str(error or "it did not finish"))
        res.update(chip=run.get("chip") or "", retry=True,
                   notice=f"The report could not finish ({why.rstrip('.')}).")
        return res
    if getattr(report, "stopped", False):
        res.update(chip=run.get("chip") or "", retry=True,
                   notice="Stopped before it finished; nothing is shown here. " + retry)
        return res
    kinds = run.get("kinds") or []
    sections = [s for c in getattr(report, "chapters", []) or [] for s in c.sections
                if s.report_type in kinds]
    sections.sort(key=lambda s: kinds.index(s.report_type))
    if not sections:
        res.update(chip=run.get("chip") or "", retry=True,
                   notice=_say(f"Nothing came back for this {{chapter}}. {retry}", project))
        return res
    for s in sections:                            # the model failed: one sentence, no half
        if any(str(f).startswith("(analysis error:") for f in (s.findings or [])):
            res.update(chip=run.get("chip") or "", retry=True,
                       notice=_first_sentence(s.summary) or "The model could not finish.")
            return res
    text = ce.editor.toPlainText()
    rows: List[Dict[str, Any]] = []
    has_llm = bool(getattr(report, "has_llm", False))
    if not has_llm:
        rows.append({"words": sections[0].summary or "No model is set up.", "change": True})
    for s in sections:
        lines, listed = _section_lines(s), True
        if has_llm and not lines:                 # the model's prose: its lines, unscored
            lines, listed = _narrative_lines(s.narrative), False
            if not lines and s.summary:
                lines = [s.summary]
        for raw in lines:
            if not has_llm and raw == sections[0].summary:
                continue
            words = _clean(raw)[:400]
            rows.append({"words": words, "raw": raw, "go": _where(text, raw),
                         # Right · Not right where the Critique has them (its listed lines)
                         "section": s if listed else None})
    if has_llm:
        res["chip"] = run.get("chip") or "A model"
    else:
        res["chip"] = SCAN if len(rows) > 1 else NEEDS
    res["rows"] = rows
    res["total"] = len(rows)
    return res


def stored(ce: Any) -> List[Dict[str, Any]]:
    """Analyze reports kept in the Critique's history for this chapter that
    are current for it (the same number of words), newest first, folded."""
    project = getattr(ce, "project", None)
    chapter = getattr(ce, "chapter", None)
    if project is None or chapter is None or not getattr(project, "project_path", ""):
        return []
    from src.ai.analysis_reports import ITEMS
    from src.ui.feedback_sources import _history_data, _scope
    data = _history_data(project)                 # read directly: nothing is written
    title = _title_of(chapter)
    scope = _scope(project, chapter) or "main"
    text = ce.editor.toPlainText()
    words = len(text.split())
    out = []
    for key, (label, kinds) in ITEMS.items():
        runs = data.get(f"analysis:{key}:{scope}:{title}")
        if not isinstance(runs, list) or not runs or not isinstance(runs[-1], dict):
            continue
        run = runs[-1]
        ch = (run.get("chapters") or {}).get(title)
        if not isinstance(ch, dict) or ch.get("words") != words:
            continue                              # the text has changed since: not current
        found = dict(ch.get("reports") or {}, **(ch.get("analyses") or {}))
        rows = []
        for kind in kinds:
            rep = found.get(getattr(kind, "value", kind))
            if not isinstance(rep, dict):
                continue
            for raw in list(rep.get("major") or []) + list(rep.get("minor") or []):
                rows.append({"words": _clean(str(raw))[:400], "raw": str(raw),
                             "go": _where(text, str(raw))})
        stamp = str(run.get("timestamp", "") or "")
        try:
            date = datetime.fromisoformat(stamp).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            date = stamp
        res = _new(ANALYZE, ce, key=key, title=label, read=f"“{title}”", kinds=list(kinds),
                   date=date, stored=True, chip="A model" if run.get("has_llm") else SCAN,
                   rows=rows, total=len(rows))
        if not rows:
            res["notice"] = "The report is kept in the Critique."
        out.append(res)
    out.sort(key=lambda r: r.get("date", ""), reverse=True)
    return out


# ── ✓ Checks ▾: Style issues and Check consistency ─────────────────────

def style_issues(ce: Any) -> bool:
    """Style issues panel…: the first style issues as a card (Shift: the
    Next fixes card stepping through every one, as before)."""
    try:
        panel = _panel(ce)
        queue = getattr(getattr(ce, "companion", None), "queue", None)
        if shift_held() or panel is None or queue is None:
            ce._open_style_panel()
            return False
        _bind(panel, ce)
        rows = []
        for entry in queue._style_flags(every_kind=True):
            item = entry.item
            quote = " ".join(str(item.text or "").split())
            if len(quote) > 80:
                quote = quote[:79] + "…"
            rows.append({"words": f"{entry.label}: “{quote}” — {item.reason}",
                         "go": ("qt", item.start, item.end, item.text)})
        res = _new(STYLE, ce, read=f"“{_title_of(ce.chapter)}”", rows=rows, total=len(rows))
        if not rows:
            res["notice"] = _say("No style issues in this {chapter} with the checks that are on.",
                                 getattr(ce, "project", None))
        add(panel, res)
        reveal(ce)
        return True
    except Exception as e:                        # never escape a slot
        print(f"[review] style issues: {e}")
        return False


def consistency(ce: Any) -> bool:
    """Check consistency…: the first findings across the manuscript as a
    card (Shift: the Consistency check box, as before)."""
    try:
        panel = _panel(ce)
        mw = _main_window(ce)
        if shift_held() or panel is None or mw is None \
                or not hasattr(mw, "_consistency_chapters"):
            ce.consistency_requested.emit()
            return False
        _bind(panel, ce)
        try:
            ce.save_to_model()
        except Exception:
            pass
        from src.utils.consistency_checks import KIND_LABELS, ConsistencyChecker
        if not hasattr(mw, "_consistency_ignored"):
            mw._consistency_ignored = set()
        chapters = mw._consistency_chapters("manuscript")
        groups = ConsistencyChecker(chapters, mw._canon_names(),
                                    ignored=mw._consistency_ignored).run()
        order = list(KIND_LABELS)                 # as the box lists them
        groups = sorted(groups, key=lambda g: order.index(g.kind) if g.kind in order else 99)
        open_id = getattr(ce.chapter, "id", "")
        rows = []
        for g in groups:
            n = len(g.changes())
            occ = next((o for o in g.occurrences if o.chapter_id == open_id),
                       g.occurrences[0] if g.occurrences else None)
            rows.append({"words": f"{g.title}{'  (review)' if g.review else ''} — "
                                  f"{KIND_LABELS.get(g.kind, g.kind)}, {n} "
                                  f"change{'s' if n != 1 else ''}",
                         "go": ("range", occ.chapter_id, occ.start, occ.end, occ.text)
                         if occ is not None else None})
        project = getattr(ce, "project", None)
        res = _new(CONSISTENCY, ce, read=_say("this {manuscript}", project), rows=rows,
                   total=len(rows))
        if not rows:
            res["notice"] = _say("No consistency issues found in this {manuscript}.", project)
        add(panel, res)
        reveal(ce)
        return True
    except Exception as e:                        # never escape a slot
        print(f"[review] consistency: {e}")
        return False


def forget() -> None:
    """Tests: ids from 1 again."""
    _IDS["next"] = 1
