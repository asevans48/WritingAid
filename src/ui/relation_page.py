"""How two characters see each other, from a character's page (piece C.10):
Story ▸ Characters, **🤝 How they see ▸** at the foot of the page, after
🔎 Who knows what ▸.

The menu lists each other character who shares a chapter with this one
("Jonah · 6 chapters together"). Choosing one draws the card on the page,
under the button:

* always, with no model (T1): the chapters both appear in, each one's lines
  there that name the other, and every kept Who knows what reading (C.9) in
  which one assumes something about the other;
* from the kept readings (``relations.across``, never a request): how each
  sees the other, chapter by chapter (trust, warmth, tension, each with
  its quote and Go to), the turning points, and where a chapter goes
  against the writer's notes on either, as the model's notes with
  Right · Not right;
* a link that reads the chapters still unread as a job (8.1b's runner,
  ``job_store.KIND_RELATION``) on the Book check & long reads model, with
  the number of chapters and a rough time; an online model is asked only
  after a box that says what will be sent (L.6). While it runs, the card
  says which chapter it is on and, once one is timed, about how long is
  left.

Hidden in a true story. Choosing a name stores nothing; only the job keeps
readings (in the readiness file). Nothing changes the text (T10).
"""

from __future__ import annotations

import weakref
from html import escape
from typing import Any, Dict, List, Optional

from src.ai import character_tests as ct

BUTTON = "🤝 How they see ▸"
TIP = ("How they see each other: choose another character who shares a chapter with this "
       "one. Shows the chapters they share, the lines where each names the other and what "
       "each assumes about the other; with a model, how each sees the other chapter by "
       "chapter (trust, warmth, tension), the turning points and anything against your "
       "notes. Reads the whole book, so it is here and not on the Tests tab.")
READ = "rel:read"
SHOWN = 12                                         # partners listed in the menu
ROWS = 12                                          # chapters given a row of their own


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


def _window(page: Any) -> Any:
    try:
        return page.window()
    except Exception:
        return None


def _runner(page: Any) -> Any:
    return getattr(_window(page), "job_queue", None)


def _live_texts(page: Any) -> Dict[str, str]:
    """The open chapter's words as typed (read on the GUI thread)."""
    me = getattr(_window(page), "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None) if me is not None else None
    try:
        return {ce.chapter.id: ce.editor.toPlainText()}
    except Exception:
        return {}


# ── The button and its menu ───────────────────────────────────────────

def attach_page(page: Any, layout: Any) -> Any:
    """The call line on a character's page, after 🔎 Who knows what ▸."""
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QLabel, QMenu, QPushButton
        from src.ui import ui_kit
        project = getattr(page, "_project", None)
        btn = QPushButton(BUTTON)
        btn.setToolTip(TIP)
        btn.setAccessibleName("How they see each other")
        menu = QMenu(btn)
        ref = weakref.ref(page)
        menu.aboutToShow.connect(lambda: fill(ref(), menu))
        btn.setMenu(menu)
        layout.addWidget(btn)
        card = ui_kit.card()
        label = QLabel()
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setOpenExternalLinks(False)
        label.setStyleSheet(f"color: {ui_kit.COLORS['ink']}; font-size: 12px;")
        label.linkActivated.connect(lambda url: _safe(on_link, ref(), url))
        card.layout().addWidget(label)
        card.setVisible(False)
        layout.addWidget(card)
        shown = ct.offered(project)
        btn.setVisible(shown)
        page.relation_btn, page.relation_menu = btn, menu
        page.relation_card, page.relation_label = card, label
        page.relation_other = ""
        page.relation_timing = {}
        return btn
    except Exception as e:
        print(f"[relations] {e}")
        return None


def _safe(fn, *args) -> None:
    try:
        fn(*args)
    except Exception as e:                        # never escape a slot
        print(f"[relations] {e}")


def fill(page: Any, menu: Any) -> None:
    """The menu, made when it opens."""
    try:
        menu.clear()
        if page is None:
            return
        from src.ai import relations
        project = getattr(page, "_project", None)
        name = getattr(getattr(page, "character", None), "name", "") or ""
        found = relations.partners(project, name, _live_texts(page))
        if not found:
            act = menu.addAction(_say(project, "No one shares a chapter with them yet"))
            act.setEnabled(False)
            return
        for other, n in found[:SHOWN]:
            words = relations.chapter_words(project, n)
            act = menu.addAction(f"{other} · {n} {words} together")
            act.triggered.connect(lambda _=False, o=other: _safe(show, page, o))
    except Exception as e:
        print(f"[relations] {e}")


# ── The card ──────────────────────────────────────────────────────────

def _link(chapter_id: str, passage: str, label: str) -> str:
    from src.ai.text_links import make_link
    url = make_link(chapter_id, passage or "", "x").split("](", 1)[1][:-1]
    return f"<a href='{escape(url, quote=True)}'>{escape(label)}</a>"


def _quiet(text: str) -> str:
    from src.ui.ui_kit import COLORS
    return f"<span style='color:{COLORS['ink_faint']};'>{text}</span>"


def _short(text: str, n: int = 70) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def _num(t: Any) -> str:
    return str(t.index + 1)


def _ranges(chapters: List[Any]) -> str:
    """Chapter numbers as linked ranges, per manuscript: 1, 3–5, 9."""
    runs: List[List[Any]] = []
    for t in chapters:
        if runs and runs[-1][-1].scope == t.scope and t.index == runs[-1][-1].index + 1:
            runs[-1].append(t)
        else:
            runs.append([t])
    out = []
    for r in runs:
        first = _link(r[0].chapter_id, r[0].first, _num(r[0]))
        out.append(first if len(r) == 1 else
                   f"{first}–{_link(r[-1].chapter_id, r[-1].first, _num(r[-1]))}")
    return ", ".join(out)


def _truth(x: Dict[str, Any]) -> str:
    return {"FALSE": " (a false belief: the reader knows otherwise)",
            "OPEN": " (the story hasn't settled this yet)", "TRUE": ""}.get(
        str(x.get("truth", "")).upper(), "")


def _scores(p: Any) -> str:
    bits = []
    for m in ("trust", "warmth", "tension"):
        v = getattr(p, m)
        bits.append(f"{m} {v if v is not None else '–'}")
    return " · ".join(bits)


def _strip(points: List[Any], measure: str) -> str:
    vals = [str(getattr(p, measure)) if getattr(p, measure) is not None else "–" for p in points]
    return " → ".join(vals)


def plain_html(project: Any, a: str, b: str, chapters: List[Any]) -> str:
    """What the text shows (every tier; never empty)."""
    if not chapters:
        return (f"<p>{escape(_say(project, f'{a} and {b} are not named in the same chapter yet.'))}"
                "</p>")
    parts = []
    books = []
    for t in chapters:
        if t.book not in books:
            books.append(t.book)
    for book in books:
        mine = [t for t in chapters if t.book == book]
        head = f"<b>{escape(book)}</b>: " if len(books) > 1 else ""
        n = len(mine)
        parts.append(f"<p>{head}{escape(_say(project, 'Together in'))} {n} "
                     f"{escape(_chapters(project, n))} ({_ranges(mine)})</p>")
    rows = []
    for t in chapters[:ROWS]:
        bits = [f"{escape(a)} names {escape(b)} in {t.lines_a} line{'s' if t.lines_a != 1 else ''}"
                + (f" ({_link(t.chapter_id, t.said_a, '“' + _short(t.said_a, 40) + '”')})"
                   if t.said_a else ""),
                f"{escape(b)} names {escape(a)} in {t.lines_b} line{'s' if t.lines_b != 1 else ''}"
                + (f" ({_link(t.chapter_id, t.said_b, '“' + _short(t.said_b, 40) + '”')})"
                   if t.said_b else "")]
        row = f"{_link(t.chapter_id, t.first, _num(t) + '. ' + (t.title or ''))}: " \
              + " · ".join(bits)
        for x in t.assumes:
            go = (" " + _link(t.chapter_id, x["quote"], "Go to")) if x.get("quote") and \
                x.get("current") else ""
            when = "" if x.get("current") else " (read before your changes)"
            row += (f"<br>&nbsp;&nbsp;{escape(x['who'])} assumes, about {escape(x['about'])}: "
                    f"{escape(x['belief'])}{escape(_truth(x))}{go} "
                    + _quiet(f"· Who knows what, {escape(x.get('model') or 'a model')}{when}"))
        rows.append(row)
    if len(chapters) > ROWS:
        more = len(chapters) - ROWS
        rows.append(_quiet(escape(_say(project, f"… and {more} more {_chapters(project, more)}"
                                                f" (in the list above)."))))
    parts.append("<p>" + "<br>".join(rows) + "</p>")
    return "".join(parts)


def _chapters(project: Any, n: int) -> str:
    from src.ai import relations
    return relations.chapter_words(project, n)


def model_html(project: Any, ac: Any) -> str:
    """From the kept readings: the two lines, the turning points, the notes
    against the writer's notes ("" when nothing is kept)."""
    from src.ui.ui_kit import COLORS
    if not ac.readings:
        return ""
    parts = []
    who = ", ".join(ac.models) or "a model"
    n, total = len(ac.readings), len(ac.chapters)
    parts.append(f"<p><b>As {escape(who)} reads it</b> "
                 + _quiet(escape(_say(project, f"(one model reader's view, from {n} of {total} "
                                               f"{_chapters(project, total)} read)")))
                 + "</p>")
    for me in (ac.a, ac.b):
        other = ac.b if me == ac.a else ac.a
        pts = ac.lines.get(me) or []
        if not pts:
            continue
        parts.append(f"<p><b>How {escape(me)} sees {escape(other)}</b><br>"
                     + _quiet(f"trust {_strip(pts, 'trust')} &nbsp; warmth "
                              f"{_strip(pts, 'warmth')} &nbsp; tension {_strip(pts, 'tension')}"))
        for p in pts:
            q = (f" “{_link(p.chapter_id, p.quote, _short(p.quote, 50))}”" if p.quote else "")
            short = f" — {escape(p.short)}" if p.short else ""
            parts.append(f"<br>{escape(_num(p))}. {_scores(p)}{q}{short}")
        parts.append("</p>")
    if ac.turns:
        rows = []
        for t in ac.turns:
            what = "; ".join(([t["what"]] if t.get("what") else []) + t.get("moves", []))
            q = (f" “{_link(t['chapter_id'], t['quote'], _short(t['quote'], 50))}”"
                 if t.get("quote") else "")
            rows.append(f"{escape(str(t['index'] + 1))}. {escape(t.get('title') or '')}: "
                        f"{escape(what)}{q}")
        parts.append("<p><b>Where it turns</b><br>" + "<br>".join(rows) + "</p>")
    else:
        parts.append("<p><b>Where it turns</b>: no turning point in the chapters read.</p>")
    if ac.against:
        rows = []
        for i, x in enumerate(ac.against):
            q = (f" “{_link(x['chapter_id'], x['quote'], _short(x['quote'], 50))}”"
                 if x.get("quote") else "")
            rows.append(f"<span style='color:{COLORS['ink']};'>{escape(str(x['index'] + 1))}. "
                        f"{escape(x['name'])}: {escape(x['what'])}{q}</span> "
                        + _quiet(f"· {escape(x.get('short') or 'the model')}'s note · ")
                        + f"<a href='rel:right:{i}'>Right</a> · "
                          f"<a href='rel:wrong:{i}'>Not right</a>")
        parts.append("<p><b>Against your notes</b><br>" + "<br>".join(rows) + "</p>")
    notes = []
    if ac.stale:
        k = len(ac.stale)
        notes.append(_say(project, f"{k} {_chapters(project, k)} changed since they were read."))
    if ac.cut:
        notes.append(_say(project, f"{ac.cut} {_chapters(project, ac.cut)} too long for the "
                                   f"model: it read the parts that name them."))
    if notes:
        parts.append("<p>" + _quiet(escape(" ".join(notes))) + "</p>")
    return "".join(parts)


def _model() -> tuple:
    """(where, name) of the Book check & long reads model, unbuilt."""
    try:
        from src.ai import own_machines as om
        return om.book_model()
    except Exception:
        return "", ""


def _job(page: Any, pair: List[str]) -> Optional[Dict[str, Any]]:
    runner = _runner(page)
    if runner is None:
        return None
    from src.data import job_store
    open_ = [j for j in runner.jobs() if j.get("kind") == job_store.KIND_RELATION
             and sorted(j.get("pair") or []) == sorted(pair) and j.get("state") in job_store.OPEN]
    running = runner.running_id()
    open_.sort(key=lambda j: 0 if j.get("id") == running else 1)
    return open_[0] if open_ else None


def action_html(page: Any, project: Any, ac: Any) -> str:
    """The last line: the job running, the offer, or what is needed."""
    from src.ai import relations
    from src.ai import own_machines as om
    pair = relations.pair_of(ac.a, ac.b)
    job = _job(page, pair)
    if job is not None:
        runner = _runner(page)
        done, total = runner.figures(job) if runner is not None else (0, 0)
        state = job.get("state")
        if state == "running" and job.get("id") == runner.running_id():
            each = (page.relation_timing or {}).get(job.get("id"), 0.0)
            left = relations.left(done, total, each)
            return _quiet(escape(_say(project, f"Reading… chapter {min(done + 1, total)} of "
                                               f"{total}") + (f" · {left}" if left else "")
                                 + ". The status bar has Pause."))
        if state == "waiting":
            return _quiet("Waiting for the model server; it carries on when it answers.")
        if state == "paused":
            return _quiet("Paused. Resume it from the status bar's line.") + \
                f" <a href='{READ}'>Carry on</a>"
        return _quiet("Waiting its turn behind another long read.")
    todo = ac.todo
    if not ac.chapters:
        return ""
    if not ct.offered(project):
        return ""
    where, name = _model()
    if not where:
        return _quiet(escape(relations.PLAIN_LINE if not ac.readings else
                             "Add a model to read the rest."))
    if todo == 0:
        return _quiet(escape(_say(project, "Every chapter they share is read as it is now.")))
    short = ct.short_name(name) or name
    if where == om.ONLINE and om.kept(project):
        home, _spec = om.home_name()
        if not home:
            return _quiet(escape(om.kept_words(name)))
        short = ct.short_name(home) or home
        where = om.HOME
    est = relations.estimate(project, todo, where, short)
    verb = "Read how they see each other" if not ac.readings else "Read the rest"
    lead = _quiet(escape(relations.NEEDS_SERVER) + " ") if where != om.HOME else \
        ("" if ac.readings else _quiet("What the text shows. "))
    return (f"{lead}<a href='{READ}'>{escape(verb)}</a> "
            + _quiet(escape(f"({est}; one request a {relations.chapter_word(project)}, "
                            f"as a job: you can keep writing)")))


def html(page: Any, project: Any, a: str, b: str, texts: Optional[Dict[str, str]] = None
         ) -> str:
    from src.ai import relations
    ac = relations.across(project, a, b, texts)
    page.relation_across = ac
    head = (f"<p><b>How {escape(a)} and {escape(b)} see each other</b> "
            + _quiet(escape(_say(project, "· across the book"))) + "</p>")
    plain = plain_html(project, a, b, ac.chapters)
    model = model_html(project, ac)
    foot = action_html(page, project, ac)
    return head + plain + model + (f"<p>{foot}</p>" if foot else "")


def show(page: Any, other: str) -> None:
    """Draw the card for this character and ``other``."""
    if page is None:
        return
    page.relation_other = other
    draw(page)
    _follow(page)


def draw(page: Any) -> None:
    try:
        other = getattr(page, "relation_other", "")
        if not other:
            return
        project = getattr(page, "_project", None)
        name = getattr(getattr(page, "character", None), "name", "") or ""
        page.relation_label.setText(html(page, project, name, other, _live_texts(page)))
        page.relation_card.setVisible(True)
        try:
            from src.ui.ui_kit import relayout
            relayout(page.relation_card)
        except Exception:
            pass
    except Exception as e:
        print(f"[relations] {e}")


def _follow(page: Any) -> None:
    """Redraw while the pair's job runs (once per page)."""
    runner = _runner(page)
    if runner is None or getattr(page, "relation_following", None) is runner:
        return
    ref = weakref.ref(page)

    def changed():
        p = ref()
        if p is None:
            return
        try:
            from PyQt6 import sip
            if sip.isdeleted(p) or sip.isdeleted(p.relation_label):
                return
        except Exception:
            return
        if p.relation_card.isVisible():
            draw(p)

    def data(value):
        p = ref()
        if p is None or not (isinstance(value, tuple) and len(value) >= 6
                             and value[0] == "progress"):
            return
        _kind, done, _total, _title, slow, slow_time = value[:6]
        jid = runner.running_id()
        if jid and slow:
            p.relation_timing[jid] = slow_time / slow   # the chapters timed so far

    try:
        runner.changed.connect(changed)
        runner.data.connect(data)
    except Exception:                             # not the app's runner: nothing to follow
        return
    page.relation_following = runner

    def let_go(*_a):
        try:
            runner.changed.disconnect(changed)
            runner.data.disconnect(data)
        except Exception:
            pass
    try:
        from src.ui.kept import kept            # round 299: never a bare inner function here
        page.destroyed.connect(kept(page, let_go))
    except Exception:
        pass


# ── Links ─────────────────────────────────────────────────────────────

def on_link(page: Any, url: str) -> None:
    if page is None:
        return
    if url == READ:
        start(page)
        return
    if url.startswith("rel:right:") or url.startswith("rel:wrong:"):
        answer(page, int(url.rsplit(":", 1)[1]), url.startswith("rel:right:"))
        return
    from src.ai.text_links import parse_link
    parsed = parse_link(url)
    if not parsed:
        return
    from src.ui.analysis_menu import main_window_of
    mw = main_window_of(page)
    if mw is None:
        return
    from src.ui.revision_controller import RevisionController
    RevisionController(mw).show_passage(parsed[0], parsed[1], 0)


def answer(page: Any, i: int, right: bool) -> bool:
    """Right · Not right on a note against the writer's notes (M.2, counted
    under its model)."""
    from src.ai import relations
    ac = getattr(page, "relation_across", None)
    items = getattr(ac, "against", None) or []
    if not 0 <= i < len(items):
        return False
    done = ct.answer(getattr(page, "_project", None), relations.note_result(items[i]), right)
    try:
        win = _window(page)
        win.statusBar().showMessage("Noted: right." if right else "Noted: not right.", 4000)
    except Exception:
        pass
    return done


def _confirm_online(page: Any, project: Any, name: str, todo: int, words: int) -> bool:
    """L.6: an online model is asked only after this box."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from src.ai import own_machines as om
    if QApplication.instance() is None:
        return False
    which = f"{todo} {_chapters(project, todo)}"
    line = _say(project, f"This sends {which} (about {om.round_words(words)} words) to {name}, "
                         f"in {todo} request{'s' if todo != 1 else ''}.")
    box = QMessageBox(_window(page))
    box.setWindowTitle("How they see each other")
    box.setText(line)
    box.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
    return box.exec() == QMessageBox.StandardButton.Ok


def start(page: Any, confirm: Any = None) -> bool:
    """Queue the pair's read, one job a manuscript with chapters to read.
    ``confirm(name, todo, words)``: the online box (tests pass their own)."""
    from src.ai import relations
    from src.ai import own_machines as om
    from src.data import job_store
    project = getattr(page, "_project", None)
    name = getattr(getattr(page, "character", None), "name", "") or ""
    other = getattr(page, "relation_other", "")
    runner = _runner(page)
    if runner is None or project is None or not other or not ct.offered(project):
        return False
    pair = relations.pair_of(name, other)
    texts = _live_texts(page)
    job = _job(page, pair)
    if job is not None and job.get("state") in ("paused", "waiting"):
        runner.resume(job["id"])
        draw(page)
        return True
    where, model = _model()
    todo_by = [(s, relations.work(project, s, pair, texts)[0])
               for s in relations.scopes(project, name, other, texts)]
    todo_by = [(s, n) for s, n in todo_by if n]
    if not todo_by:
        draw(page)
        return False
    if where == om.ONLINE and not om.kept(project):
        todo = sum(n for _s, n in todo_by)
        words = sum(t.words for t in relations.together(project, name, other, texts)
                    if t.chapter_id not in page.relation_across.readings) \
            if getattr(page, "relation_across", None) is not None else 0
        ask = confirm or (lambda n, t, w: _confirm_online(page, project, n, t, w))
        if not ask(model, todo, words):
            return False
    started = False
    for scope, _n in todo_by:
        started = runner.start(scope, model=model, kind=job_store.KIND_RELATION,
                               pair=pair) or started
    _follow(page)
    draw(page)
    return started
