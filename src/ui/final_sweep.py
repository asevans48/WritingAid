"""The final sweep (piece 9.1): one copyedit pass over the whole book.

Decided 24 November 2026: **chapter by chapter.** The sweep opens each
chapter in turn and every change goes through that chapter's editor, so
each chapter has its own undo (rule 15: nothing here writes a chapter
file). There is no one-click change to chapters that are not open.

* **Start.** ✓ Checks ▾ ▸ 🧹 Final sweep of the book… on the Write
  ribbon's Review tab, or "Start the final sweep" on the scorecard's Whole
  manuscript row (shown when every chapter is at Copyedit or later). From
  the menu with chapters still earlier, the writer is asked first; stages
  are never moved for the writer. The book is checked (a scan; stored
  results reused) to count each chapter's copyedit findings, then the
  first chapter with any opens.
* **The walk.** While a sweep runs, the Companion's next-fix queue
  (``next_fixes.Queue``) is at the copyedit stage in every chapter of that
  manuscript, and its line reads "Final sweep: chapter 4 of 12, 31 left in
  the book". With the chapter's queue empty it offers **Next chapter with
  copyedit findings →**; at the end, what is still left, and what changed.
  "Next chapter →" on a card leaves the rest of a chapter as it is.
* **By kind across the book.** "Fix all N like this" stays per chapter (the
  editor's hover card and right-click, and a link on the card for a
  spelling or grammar finding). After it runs, the card offers **The same
  in the next chapter (5 more)**: it opens the next chapter with those
  words and shows the Fix-all list there; the writer confirms each one.
* **Counted as before (4.3).** Accept goes through ``Queue.accept`` and Fix
  all through ``fix_all``, so ``check_outcomes`` counts one accept per
  place changed; the queue passes ``toned`` as it always does.
* **A record.** Each change, chapter by chapter, is kept in
  ``<project>.final_sweep.json`` (``src/data/sweep_record.py``) and shown in
  the Critique under the Whole manuscript row ("What the last sweep
  changed"), each with Go to and Put back (through the editor too).

Decision 18: the words "chapter" and "book" shown here come from
``CHAPTER`` and ``BOOK`` below; F.1 shows the project's words through ``_w``.
"""

from __future__ import annotations

import difflib
import html
import re
from typing import Any, Dict, List, Optional
from src.ui.styles import T  # the theme's tokens (N.4)
from src.ui.seen import word_ink

CHAPTER, BOOK = "chapter", "book"          # decision 18: a Novel's words (kept for callers)


def _w(key: str, plural: bool = False, cap: bool = False) -> str:
    """The open project's word (F.1): "chapter" and "book" for a Novel."""
    from src.models.project_kind import word
    return word(None, key, plural, capital=cap)


def _say(text: str) -> str:
    from src.models.project_kind import say
    return say(None, text)


SWEEP_STAGE = "copyedit"
LATE_STAGES = ("copyedit", "proof")        # "at copyedit or later"
MENU_TEXT = "🧹 Final sweep of the book…"     # a Novel's; the menu shows the project's (F.1)
CONTEXT = 40                               # characters kept round a change

_ACTIVE: Dict[int, "Sweep"] = {}           # id(project) → the sweep under way
_UNSET = object()


def _quiet(default=None):
    """A hook called from the queue or Fix all: a fault here never breaks
    them (rule 7)."""
    def wrap(fn):
        def call(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                print(f"[final sweep] {fn.__name__}: {e}")
                return default
        call.__name__, call.__doc__ = fn.__name__, fn.__doc__
        return call
    return wrap


def _e(text: Any) -> str:
    return html.escape(str(text or ""))


class Sweep:
    """One sweep of one manuscript."""

    def __init__(self, project: Any, scope: Optional[str], chapters: List[Any],
                 left: Dict[str, int]):
        from src.data import sweep_record
        self.project, self.scope = project, scope
        self.order = [c.id for c in chapters]
        self.titles = {c.id: _title(c) for c in chapters}
        self.left = dict(left)
        self.passed: List[str] = []       # chapters the walk has moved on from
        self.current = ""
        self.kind = None                  # (editor flag, fix) of the last Fix all
        self.kind_left: List[str] = []    # chapters after it with the same words
        self.changes: List[Dict[str, Any]] = []
        self.done = False
        self.complete = False             # nothing left: shown until another chapter opens
        self.record_id = sweep_record.start(project, scope)

    def position(self, cid: str) -> int:
        return self.order.index(cid) + 1 if cid in self.order else 0

    def total_left(self) -> int:
        return sum(max(0, n) for n in self.left.values())

    def next_chapter(self) -> Optional[str]:
        """The next chapter with copyedit findings the walk hasn't moved on
        from: after the current one in the book's order, then from the top."""
        at = self.order.index(self.current) if self.current in self.order else -1
        for cid in self.order[at + 1:] + self.order[:max(at, 0)]:
            if cid != self.current and cid not in self.passed and self.left.get(cid, 0) > 0:
                return cid
        return None

    def still_left(self) -> List[str]:
        return [c for c in self.order if c in self.passed and self.left.get(c, 0) > 0]

    def line(self) -> str:
        return (f"Final sweep: {_w('chapter')} {self.position(self.current)} of {len(self.order)}, "
                f"{self.total_left()} left in the {_w('book')}")

    def add(self, change: Dict[str, Any]) -> None:
        from src.data import sweep_record
        self.changes.append(change)
        sweep_record.add_change(self.project, self.scope, self.record_id, change)

    def finish(self) -> None:
        from src.data import sweep_record
        self.done = True
        if not self.complete:
            sweep_record.end(self.project, self.scope, self.record_id)
        if _ACTIVE.get(id(self.project)) is self:
            _ACTIVE.pop(id(self.project), None)


# ── Finding things ───────────────────────────────────────────────────

def _title(chapter: Any) -> str:
    n = getattr(chapter, "number", 0) or 0
    t = getattr(chapter, "title", "") or ""
    return f"{n}. {t}" if n and t else (t or f"{_w('chapter', cap=True)} {n}")


def chapters_of(project: Any, scope: Optional[str]) -> List[Any]:
    from src.ai.readiness import _manuscript
    return list(getattr(_manuscript(project, scope), "chapters", None) or [])


def early_chapters(project: Any, scope: Optional[str]) -> List[Any]:
    """Chapters not yet at Copyedit or later."""
    from src.ai import chapter_stages as cst
    stages = cst.stages(project, scope)
    return [c for c in chapters_of(project, scope) if stages.get(c.id, "") not in LATE_STAGES]


def ready(project: Any, scope: Optional[str]) -> bool:
    """Every chapter at Copyedit or later (the sweep is offered)."""
    return bool(chapters_of(project, scope)) and not early_chapters(project, scope)


def active(project: Any) -> Optional[Sweep]:
    s = _ACTIVE.get(id(project)) if project is not None else None
    return s if s is not None and s.project is project and not s.done else None


def _for_chapter(project: Any, chapter: Any) -> Optional[Sweep]:
    s = active(project)
    return s if s is not None and getattr(chapter, "id", None) in s.order else None


def _for_queue(queue: Any) -> Optional[Sweep]:
    try:
        return _for_chapter(queue.cc.project, queue.cc.chapter)
    except Exception:
        return None


def _manuscript_editor(widget: Any) -> Any:
    w = widget
    while w is not None:
        if hasattr(w, "current_chapter_editor") and hasattr(w, "open_chapter"):
            return w
        me = getattr(w, "manuscript_editor", None)
        if me is not None:
            return me
        w = w.parentWidget() if hasattr(w, "parentWidget") else None
    return None


def _main_window(widget: Any) -> Any:
    from PyQt6.QtWidgets import QApplication
    seen = []
    try:
        seen.append(widget.window())
    except Exception:
        pass
    app = QApplication.instance()
    if app is not None:
        seen += list(app.topLevelWidgets())
    me = _manuscript_editor(widget)
    for w in seen:
        if hasattr(w, "grader_widget") and getattr(w, "manuscript_editor", None) is not None \
                and (me is None or w.manuscript_editor is me):
            return w
    return None


def _chapter_editor_of(widget: Any) -> Any:
    w = widget
    while w is not None:
        if hasattr(w, "companion") and hasattr(w, "editor"):
            return w
        w = w.parentWidget() if hasattr(w, "parentWidget") else None
    return None


def _later(fn) -> None:
    from PyQt6.QtCore import QTimer
    from src.ui.background import safe
    QTimer.singleShot(0, safe(fn, "final sweep"))


def _tell(me: Any, text: str, links: str = "") -> None:
    """On the open chapter's card, and in the status bar."""
    ce = getattr(me, "current_chapter_editor", None)
    card = getattr(getattr(getattr(ce, "companion", None), "panel", None), "queue", None)
    if card is not None:
        card.status.setText(_e(text) + links)
    mw = _main_window(me) if me is not None else None
    try:
        mw.statusBar().showMessage(text, 8000)
    except Exception:
        pass


# ── Starting ─────────────────────────────────────────────────────────

def add_to_checks_menu(chapter_editor: Any) -> None:
    """✓ Checks ▾ (on the ribbon's Review tab): the sweep's entry, after
    Check consistency (one call line in ``manuscript_editor.py``)."""
    act = chapter_editor.checks_menu.addAction(_say(MENU_TEXT))
    act.setToolTip(f"One copyedit pass over the whole {_w('book')}, {_w('chapter')} by {_w('chapter')}, in "
                   "Feedback's Next fixes. Every change is yours to accept, and each "
                   f"{_w('chapter')} keeps its own undo.")
    from src.ui.background import safe
    act.triggered.connect(safe(lambda *_: start(chapter_editor), "final sweep"))


def start(widget: Any, project: Any = None, scope: Any = _UNSET, ask: bool = True) -> bool:
    """Start (or carry on with) the sweep of ``scope``'s manuscript: count
    each chapter's copyedit findings in the background, then open the first
    chapter with any. False when it cannot start."""
    me = _manuscript_editor(widget)
    ce = getattr(me, "current_chapter_editor", None) or _chapter_editor_of(widget)
    project = project or getattr(me, "project", None) or getattr(ce, "project", None)
    if project is None:
        return False
    if scope is _UNSET:
        chapter = getattr(ce, "chapter", None)
        scope = project.find_chapter_with_scope(chapter.id)[0] if chapter is not None else \
            getattr(project, "active_subproject_id", None)
    s = active(project)
    if s is not None and s.scope == scope and me is not None:
        go_to(s, s.current or s.next_chapter() or s.order[0], me)
        return True
    chapters = chapters_of(project, scope)
    if me is None or not chapters:
        _tell(me or widget, _say("Open a chapter of the book to start the final sweep."))
        return False
    early = early_chapters(project, scope)
    if early and ask and not _sweep_anyway(me, early, len(chapters)):
        return False
    if s is not None:                                 # another manuscript's sweep
        s.finish()
    texts = {}
    if ce is not None and getattr(ce, "chapter", None) is not None:
        texts[ce.chapter.id] = ce.editor.toPlainText()
    _tell(me, f"Final sweep: checking the {_w('book')} for copyedit findings…")

    def work():
        return count_left(project, scope, texts)

    def done(left, error):
        if left is None:
            _tell(me, f"The final sweep couldn't check the {_w('book')}: {error or 'unknown error'}")
            return
        begin(me, project, scope, chapters, left)

    from src.ui.background import run_background
    run_background(work, done, owner=me, label="final sweep")
    return True


def _sweep_anyway(me: Any, early: List[Any], total: int) -> bool:
    from PyQt6.QtWidgets import QMessageBox
    names = ", ".join(_title(c) for c in early[:4]) + (" …" if len(early) > 4 else "")
    answer = QMessageBox.question(
        me, "Final sweep",
        f"{len(early)} of {total} {_w('chapter', True)} are not at Copyedit yet ({names}). The final "
        f"sweep is meant for when every {_w('chapter')} is at Copyedit or later; it never moves a "
        f"{_w('chapter')}'s stage.\n\nSweep every {_w('chapter')} for copyedit findings anyway?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel)
    return answer == QMessageBox.StandardButton.Yes


def count_left(project: Any, scope: Optional[str], texts: Dict[str, str]) -> Dict[str, int]:
    """{chapter id: copyedit findings the queue would show} (a scan; stored
    results reused, new ones stored for the scorecard)."""
    from src.ai import fix_queue, readiness as rd
    from src.data import check_outcomes
    report = rd.book_report(project, scope, texts=texts)
    toned = check_outcomes.toned_down(project)
    return {cr.chapter_id: len(fix_queue.entries(cr, SWEEP_STAGE, toned=toned))
            for cr in report.chapters}


def begin(me: Any, project: Any, scope: Optional[str], chapters: List[Any],
          left: Dict[str, int]) -> Optional[Sweep]:
    """The counts are in: the sweep starts at the first chapter with any."""
    s = Sweep(project, scope, chapters, left)
    first = s.next_chapter()
    if first is None:
        s.finish()
        _tell(me, f"Nothing left at Copyedit in the {_w('book')}: the copyedit columns are clear.")
        return s
    _ACTIVE[id(project)] = s
    go_to(s, first, me)
    return s


# ── Walking ──────────────────────────────────────────────────────────

def _open(me: Any, cid: str) -> Any:
    """Open the chapter through the normal switch (the chapter being left
    is saved as always); its chapter editor, or None."""
    mw = _main_window(me)
    if mw is not None:
        from src.ui.revision_controller import RevisionController
        RevisionController(mw).open_chapter(cid)
        pop = getattr(mw, "critique_popout", None)
        if pop is not None and getattr(pop, "is_out", False):
            try:
                pop.bring_main_forward()
            except Exception:
                pass
    else:
        me.open_chapter(cid)
    ce = me.current_chapter_editor
    return ce if ce is not None and getattr(ce.chapter, "id", None) == cid else None


def go_to(s: Sweep, cid: str, me: Any) -> Any:
    """Open ``cid`` with its queue on the card, at copyedit."""
    was = getattr(getattr(me.current_chapter_editor, "chapter", None), "id", None)
    s.current = cid
    ce = _open(me, cid)
    if ce is None:
        return None
    companion = ce.companion
    ce._show_right_panel(companion.panel)
    companion.panel.open_section("fixes")
    _later(lambda: _scroll_to_fixes(companion.panel))
    if was == cid and not companion.queue._busy:     # already open: no chapter_loaded
        companion.queue.find()
    return ce


@_quiet(None)
def _scroll_to_fixes(panel: Any) -> None:
    """The Next fixes section at the top of the side panel, in view."""
    from PyQt6.QtCore import QPoint
    section, scroll = panel.sections.get("fixes"), getattr(panel, "scroll", None)
    if section is None or scroll is None or scroll.widget() is None:
        return
    bar = scroll.verticalScrollBar()
    bar.setValue(min(bar.maximum(), section.mapTo(scroll.widget(), QPoint(0, 0)).y()))


@_quiet(None)
def chapter_loaded(queue: Any) -> None:
    """A chapter of the sweep opened (from the walk, or by hand): its queue
    lines up its copyedit findings."""
    s = _for_queue(queue)
    if s is None:
        return
    if s.complete:                            # the end was shown; the sweep is over
        s.finish()
        return
    s.current = queue.cc.chapter.id
    queue.find()


def stage(queue: Any, stage_now: str) -> str:
    return SWEEP_STAGE if _for_queue(queue) is not None else stage_now


@_quiet("")
def scope_line(queue: Any) -> str:
    s = _for_queue(queue)
    return s.line() if s is not None else ""


@_quiet(None)
def counted(queue: Any) -> None:
    """The chapter's queue changed: its count in the book follows."""
    s = _for_queue(queue)
    if s is not None and not queue.given and queue.report is not None:
        s.left[queue.cc.chapter.id] = len(queue.entries)


@_quiet("")
def card_links(queue: Any, entry: Any) -> str:
    """The card's extra links while a sweep runs."""
    s = _for_queue(queue)
    if s is None:
        return ""
    out = ""
    n = _fix_all_count(queue, entry)
    if n >= 2:
        out += f" · <a href='sweep-fixall'>Fix all {n} like this…</a>"
    out += _same_link(s)
    if s.next_chapter() is not None:
        out += f" · <a href='sweep-next'>Next {_w('chapter')} →</a>"
    return out


def _same_link(s: Sweep) -> str:
    if s.kind is None or not s.kind_left:
        return ""
    return (f" · <a href='sweep-same'>The same in the next {_w('chapter')} "
            f"({len(s.kind_left)} more)</a>")


@_quiet(False)
def show_empty(queue: Any) -> bool:
    """The chapter's queue is empty during a sweep: on to the next chapter,
    or the end. True when shown."""
    s = _for_queue(queue)
    if s is None:
        return False
    card = queue.card
    nxt = s.next_chapter()
    same = _same_link(s)
    if nxt is not None:
        card.show_empty(f"Nothing left at Copyedit in this {_w('chapter')}. {s.line()}.",
                        links=(f" <a href='sweep-next'>Next {_w('chapter')} with copyedit findings "
                               f"→</a>{same} · <a href='sweep-end'>End the sweep</a> ·"))
        return True
    record = (" <a href='sweep-record'>What the sweep changed</a>"
              if _main_window(queue.cc.ce) is not None else "")
    made = f"{len(s.changes)} change{'s' if len(s.changes) != 1 else ''} in " \
           f"{len({c['chapter_id'] for c in s.changes})} {_w('chapter')}" \
           f"{'s' if len({c['chapter_id'] for c in s.changes}) != 1 else ''}"
    left = s.still_left()
    if not left and s.left.get(s.current, 0) == 0:
        if not s.complete:
            from src.data import sweep_record
            s.complete = True
            sweep_record.end(s.project, s.scope, s.record_id)
        card.show_empty(f"The final sweep is done: nothing is left at Copyedit in the {_w('book')} "
                        f"({made}).", links=same + record + (" ·" if record else ""))
        return True
    go = ", ".join(f"<a href='sweep-go:{_e(c)}'>{_e(s.titles.get(c, c))}</a> "
                   f"({s.left.get(c, 0)})" for c in left)
    card.show_empty(f"The final sweep has been through every {_w('chapter')} ({made}).",
                    links=(f" Still to fix: {go}" if go else "") + same + record
                    + " · <a href='sweep-end'>End the sweep</a> ·")
    return True


def on_link(queue: Any, href: str) -> None:
    """A sweep link on the card."""
    try:
        _on_link(queue, href)
    except Exception as e:                        # rule 7: never out of a slot
        print(f"[final sweep] {href}: {e}")


def _on_link(queue: Any, href: str) -> None:
    s = _for_queue(queue)
    me = _manuscript_editor(queue.cc.ce)
    if href == "sweep-record":
        show_record_in_critique(queue.cc.ce, queue.cc.project, getattr(s, "scope", None)
                                if s else queue.cc.project.find_chapter_with_scope(
                                    queue.cc.chapter.id)[0])
        return
    if s is None or me is None:
        return
    if href == "sweep-next":
        if s.current not in s.passed:
            s.passed.append(s.current)
        nxt = s.next_chapter()
        if nxt is not None:
            _later(lambda: go_to(s, nxt, me))
        else:
            queue.show()
    elif href.startswith("sweep-go:"):
        cid = href.split(":", 1)[1]
        if cid in s.passed:
            s.passed.remove(cid)
        _later(lambda: go_to(s, cid, me))
    elif href == "sweep-end":
        s.finish()
        queue.find()
        _tell(me, "The final sweep is ended. What it changed is kept: Critique ▸ Whole "
                  "manuscript ▸ What the last sweep changed.")
    elif href == "sweep-same":
        _later(lambda: same_in_next(s, me))
    elif href == "sweep-fixall":
        fix_all_here(queue)


# ── Recording what changed ───────────────────────────────────────────

def _tokens(text: str) -> List[str]:
    return re.findall(r"\w+|\W", text)


def changes_between(before: str, after: str) -> List[Dict[str, Any]]:
    """Each change from ``before`` to ``after``: the words taken out and
    put in, a little text round them, and where it is in ``after``."""
    out: List[Dict[str, Any]] = []
    a_paras, b_paras = before.split("\n"), after.split("\n")
    if len(a_paras) != len(b_paras):                   # one span: prefix and suffix
        p = 0
        while p < min(len(before), len(after)) and before[p] == after[p]:
            p += 1
        q = 0
        while q < min(len(before), len(after)) - p and before[-1 - q] == after[-1 - q]:
            q += 1
        pairs = [(before, after, 0, [(p, len(before) - q, p, len(after) - q)])]
    else:
        pairs, pos = [], 0
        for a, b in zip(a_paras, b_paras):
            if a != b:
                ta, tb = _tokens(a), _tokens(b)
                ca = [0]
                for t in ta:
                    ca.append(ca[-1] + len(t))
                cb = [0]
                for t in tb:
                    cb.append(cb[-1] + len(t))
                ops = [(ca[i1], ca[i2], cb[j1], cb[j2]) for op, i1, i2, j1, j2 in
                       difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes()
                       if op != "equal"]
                pairs.append((a, b, pos, ops))
            pos += len(b) + 1
    for a, b, offset, ops in pairs:
        for i1, i2, j1, j2 in ops:
            lead = b[max(0, j1 - CONTEXT):j1]
            out.append({"old": a[i1:i2], "new": b[j1:j2], "lead": len(lead),
                        "before": a[max(0, i1 - CONTEXT):i2 + CONTEXT],
                        "after": lead + b[j1:j2] + b[j2:j2 + CONTEXT],
                        "at": offset + j1})
    return out


def _record(s: Sweep, ce: Any, before: str, how: str, check: str, label: str) -> int:
    after = ce.editor.toPlainText()
    found = changes_between(before, after)
    for c in found:
        s.add(dict(c, chapter_id=ce.chapter.id, chapter=s.titles.get(ce.chapter.id, ""),
                   check=check, label=label, how=how, put_back=""))
    return len(found)


@_quiet(None)
def accepted(queue: Any, entry: Any, before: str) -> None:
    """The card's Accept made a change during the sweep: list it."""
    s = _for_queue(queue)
    if s is None:
        return
    _record(s, queue.cc.ce, before, "accept", getattr(entry, "check", "") or "",
            getattr(entry, "label", "") or "")


@_quiet(None)
def fixed_everywhere(editor: Any, error: Any, suggestion: str, before: str) -> None:
    """Fix all ran in a chapter of the sweep: list each place, and offer the
    same in the next chapters that have those words."""
    ce = _chapter_editor_of(editor)
    s = _for_chapter(getattr(ce, "project", None), getattr(ce, "chapter", None))
    if s is None:
        return
    from src.data import check_outcomes
    from src.ui import fix_all
    word = (getattr(error, "word", "") or "").strip()
    n = _record(s, ce, before, "fix all", check_outcomes.check_for_error(error),
                f"Fix all “{word}”")
    if n == 0 and before == ce.editor.toPlainText():
        return
    rx = fix_all._pattern(error.word) if word else None
    at = s.order.index(ce.chapter.id) if ce.chapter.id in s.order else -1
    s.kind = (error, suggestion)
    s.kind_left = [c for c in s.order[at + 1:] if rx is not None and rx.search(_text_of(s, c))]
    if not s.kind_left:
        s.kind = None
    queue = ce.companion.queue
    _later(lambda: queue.find(keep_list=bool(queue.given)))


def _text_of(s: Sweep, cid: str) -> str:
    return _live_text(s.project, cid)


def _flag_at(editor: Any, start: int, end: int) -> Any:
    """The editor's own flag over ``start``–``end`` (for Fix all)."""
    from src.utils.editor_flags import FlagState
    text = editor.toPlainText()
    state = FlagState.from_highlighter(editor.writing_highlighter)
    state.update_full_text(text)
    block = editor.document().findBlock(start)
    if not block.isValid():
        return None
    flags, _keep = state.paragraph_flags(block.text(), block.blockNumber(), block.position())
    rel = start - block.position()
    for e in flags:
        if getattr(e, "start", -1) <= rel < max(getattr(e, "end", -1), rel + 1) and \
                getattr(e, "error_type", None) is not None and \
                e.error_type.value in ("spelling", "grammar"):
            return _filled(editor, block.blockNumber(), e)
    return None


def _filled(editor: Any, block_number: int, error: Any) -> Any:
    """The flag with its fixes (the editor works them out when shown)."""
    fill = getattr(editor.writing_highlighter, "_fill_suggestions", None)
    return fill(block_number, error) if callable(fill) else error


def _fix_all_count(queue: Any, entry: Any) -> int:
    item = getattr(entry, "item", None)
    if item is None or getattr(item, "kind", "") not in ("spelling", "grammar"):
        return 0
    editor = queue.cc.ce.editor
    key = (entry.key, hash(editor.toPlainText()))
    cache = queue.__dict__.setdefault("_sweep_fix_all", {})
    if key not in cache:
        from src.ui import fix_all
        try:
            e = _flag_at(editor, item.start, item.end)
            cache.clear()
            cache[key] = (fix_all.count(editor, e) if e is not None
                          and fix_all.worth_offering(editor, e) else 0, e)
        except Exception as ex:
            print(f"[final sweep] fix all: {ex}")
            cache[key] = (0, None)
    return cache[key][0]


def fix_all_here(queue: Any) -> int:
    """The card's "Fix all N like this…": the Fix-all list for the finding
    on the card (the writer ticks and confirms)."""
    if not (0 <= queue.index < len(queue.entries)):
        return 0
    entry = queue.entries[queue.index]
    if _fix_all_count(queue, entry) < 2:
        return 0
    error = next(iter(queue._sweep_fix_all.values()))[1]
    from src.ui import fix_all
    return fix_all.offer(queue.cc.ce.editor, error)


def _matching_flag(editor: Any, error: Any) -> Any:
    from src.ui import fix_all
    from src.utils.editor_flags import FlagState
    text = editor.toPlainText()
    state = FlagState.from_highlighter(editor.writing_highlighter)
    state.update_full_text(text)
    rx = fix_all._pattern(error.word)
    pos = 0
    for n, para in enumerate(text.split("\n")):
        if rx.search(para):
            flags, _keep = state.paragraph_flags(para, n, pos)
            for e in flags:
                if fix_all._same(e, error):
                    return _filled(editor, n, e)
        pos += len(para) + 1
    return None


def same_in_next(s: Sweep, me: Any) -> int:
    """"The same in the next chapter": open it and show the Fix-all list
    there. How many places were changed (0 when the writer cancelled)."""
    if s.kind is None or not s.kind_left:
        return 0
    error, suggestion = s.kind
    cid = s.kind_left.pop(0)
    if not s.kind_left:
        s.kind = None
    ce = go_to(s, cid, me)
    if ce is None:
        return 0
    flag = _matching_flag(ce.editor, error)
    word = (error.word or "").strip()
    if flag is None:
        _tell(me, f"“{word}” isn't flagged in {s.titles.get(cid, cid)}: it is right "
                  "there, or in the dictionary.")
        return 0
    if s.kind is None:                     # Fix all here may offer the next again
        s.kind = (error, suggestion)
    from src.ui import fix_all
    return fix_all.offer(ce.editor, flag, suggestion)


# ── The record, in the Critique ──────────────────────────────────────

def book_row_html(issues: Any) -> str:
    """The Whole manuscript row: the sweep's link (every chapter at
    Copyedit or later), and the last sweep's record when there is one."""
    from src.data import sweep_record
    from src.ui.ui_kit import PALETTE
    project, scope = getattr(issues, "sweep_where", (None, None))
    if project is None:
        return ""
    s = active(project)
    last = sweep_record.last(project, scope)
    bits = []
    if s is not None and s.scope == scope:
        bits.append(f"under way ({_e(s.line()[len('Final sweep: '):])}). "
                    f"<a href='{issues._link('sweep-start', None)}'>Carry on</a>")
    elif ready(project, scope):
        bits.append(f"every {_w('chapter')} is at Copyedit or later: one copyedit pass over the "
                    f"{_w('book')}, {_w('chapter')} by {_w('chapter')}, in Feedback. "
                    f"<a href='{issues._link('sweep-start', None)}'>Start the final sweep</a>")
    if last is not None:
        bits.append(f"<a href='{issues._link('sweep-record', None)}'>What the last sweep "
                    f"changed</a> ({len(last['changes'])})")
    if not bits:
        return ""
    return (f"<p style='color:{PALETTE['ink_soft']}'><b>Final sweep:</b> "
            + " · ".join(bits) + "</p>")


def _live_text(project: Any, cid: str) -> str:
    from PyQt6.QtWidgets import QApplication
    for w in QApplication.topLevelWidgets() if QApplication.instance() else []:
        me = w if hasattr(w, "current_chapter_editor") else getattr(w, "manuscript_editor", None)
        ce = getattr(me, "current_chapter_editor", None)
        if ce is not None and getattr(ce, "project", None) is project and ce.chapter.id == cid:
            return ce.editor.toPlainText()
    try:
        _scope, ch = project.find_chapter_with_scope(cid)
        return (getattr(ch, "content", "") or "") if ch is not None else ""
    except Exception:
        return ""


def change_html(c: Dict[str, Any]) -> str:
    """The place, with the words taken out struck through in red and the
    words put in green."""
    from src.ui.ui_kit import PALETTE
    lead, after = c.get("lead", 0), c.get("after", "")
    old, new = c.get("old", ""), c.get("new", "")
    out = _e(after[:lead])
    if old:
        out += (f"<span style='color:{word_ink('error-words')}; text-decoration:line-through'>"
                f"{_e(old)}</span>")
    if new:
        out += f"<span style='color:{word_ink('success')}; font-weight:bold'>{_e(new)}</span>"
    return out + _e(after[lead + len(new):])


def state_of(change: Dict[str, Any], text: str) -> str:
    """"in" (the change is in the text), "undone" (the old words are back)
    or "changed" (neither: the place was edited since)."""
    if change.get("put_back"):
        return "undone"
    if change.get("after") and change["after"] in text:
        return "in"
    if change.get("before") and change["before"] in text:
        return "undone"
    return "changed"


def show_record(issues: Any, project: Any, scope: Optional[str]) -> bool:
    """The last sweep's record in the Critique's issues panel."""
    from src.data import sweep_record
    from src.ui.ui_kit import PALETTE
    last = sweep_record.last(project, scope)
    issues._links = []
    issues.sweep_where = (project, scope)
    back = f"<a href='{issues._link('all', None)}'>back to the checks</a>"
    if last is None:
        issues.setHtml(f"<p>No final sweep yet.</p><p>{back}</p>")
        return False
    changes = last["changes"]
    when = f"started {_e(last.get('started', ''))}" + (
        f", ended {_e(last['ended'])}" if last.get("ended") else ", still under way")
    parts = [f"<div style='font-size:14px; font-weight:bold; color:{PALETTE['ink']}'>"
             f"What the last sweep changed</div>",
             f"<div style='color:{PALETTE['ink_faint']}'>{len(changes)} change"
             f"{'s' if len(changes) != 1 else ''}, {when} · {back}</div>"]
    if not changes:
        parts.append("<p>Nothing was changed.</p>")
    texts: Dict[str, str] = {}
    shown_chapter = None
    for n, c in enumerate(changes):
        cid = c.get("chapter_id", "")
        if cid != shown_chapter:
            shown_chapter = cid
            parts.append(f"<div style='margin-top:10px; font-weight:bold'>"
                         f"{_e(c.get('chapter') or cid)}</div>")
        if cid not in texts:
            texts[cid] = _live_text(project, cid)
        state = state_of(c, texts[cid])
        shown = change_html(c)
        what = _e(c.get("label") or c.get("check") or "")
        links = []
        if state == "in":
            links.append(f"<a href='{issues._link('sweep-go', (n, c, last.get('id', '')))}'>Go to</a>")
            links.append(f"<a href='{issues._link('sweep-back', (n, c, last.get('id', '')))}'>Put back</a>")
        note = {"undone": " · put back (or undone)", "changed": " · edited since"}.get(state, "")
        parts.append(f"<div style='margin-left:8px'>…{shown}…<br><span style='color:"
                     f"{PALETTE['ink_faint']}'>{what}{note}</span>"
                     + (" · " + " · ".join(links) if links else "") + "</div>")
    issues.setHtml("".join(parts))
    try:
        issues._fit()
    except Exception:
        pass
    return True


def on_issues_link(issues: Any, kind: str, item: Any) -> None:
    """A sweep link in the Critique's issues panel."""
    try:
        _on_issues_link(issues, kind, item)
    except Exception as e:                        # rule 7
        print(f"[final sweep] {kind}: {e}")


def _on_issues_link(issues: Any, kind: str, item: Any) -> None:
    project, scope = getattr(issues, "sweep_where", (None, None))
    if project is None:
        return
    mw = _main_window(issues)
    me = getattr(mw, "manuscript_editor", None)
    if kind == "sweep-start" and me is not None:
        start(me, project, scope)
    elif kind == "sweep-record":
        show_record(issues, project, scope)
    elif kind == "sweep-go" and mw is not None:
        _n, c, _id = item
        from src.ui.revision_controller import RevisionController
        RevisionController(mw).show_passage(c.get("chapter_id", ""), c.get("after", ""),
                                            c.get("at", 0))
    elif kind == "sweep-back" and me is not None:
        n, c, sweep_id = item
        put_back(me, project, scope, n, c, sweep_id)
        show_record(issues, project, scope)


def put_back(me: Any, project: Any, scope: Optional[str], index: int,
             change: Dict[str, Any], sweep_id: str = "") -> bool:
    """Put one change back, through the chapter's editor (one undo step).
    False when the place has changed since."""
    from src.data import sweep_record
    cid = change.get("chapter_id", "")
    ce = _open(me, cid)
    if ce is None:
        return False
    text = ce.editor.toPlainText()
    after = change.get("after", "")
    hits = [m.start() for m in re.finditer(re.escape(after), text)] if after else []
    if not hits:
        _tell(me, "That place has changed since the sweep; nothing was put back.")
        return False
    at = change.get("at", 0) - change.get("lead", 0)
    found = min(hits, key=lambda i: abs(i - at))
    start = found + change.get("lead", 0)
    end = start + len(change.get("new", ""))
    if not ce._replace_span(text, start, end, change.get("old", ""), "Final sweep"):
        return False
    sweep_record.mark_put_back(project, scope, sweep_id or
                               (sweep_record.last(project, scope) or {}).get("id", ""), index)
    _tell(me, "Put back. Undo (⌘Z) in the chapter changes it again.")
    return True


def show_record_in_critique(widget: Any, project: Any, scope: Optional[str]) -> bool:
    """Show the Critique with the last sweep's record under Whole manuscript."""
    mw = _main_window(widget)
    grader = getattr(mw, "grader_widget", None)
    sc = getattr(grader, "scorecard", None)
    if sc is None:
        return False
    from src.ui import screen_groups
    try:
        screen_groups.show(mw, grader)
    except Exception:
        pass
    from src.ai.readiness import BOOK_ROW
    if sc.report is not None and sc._row_of(BOOK_ROW) >= 0:
        sc._select_chapter(BOOK_ROW, None)
    return show_record(sc.issues, project, scope)
