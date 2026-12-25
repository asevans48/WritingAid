"""The series page: status columns on the Critique's scorecard (piece F.13).

The scorecard already has a row per chapter. With the columns on, four
come first, under **Progress**: **Status** (planned, drafted, revised,
recorded or filed, published), **Length** (minutes for a Video series or a
Podcast, words otherwise), **Video or link** (the chapter's videos in the
Studio, F.10, and a link the writer typed) and **Publish date** (typed by
the writer; an article's is its package's Date, F.12). A line above the
table says what is next. The Whole manuscript row adds them up.

* **On** for every kind but a Novel; a Novel's scorecard is as before,
  with "Show status, length, video and date" offered as a link under the
  table (the legend's row). The same link hides them again.
* **Click a cell** to change it: Status and Video or link open a short
  menu, Publish date asks for the date. Length is the text's (F.3).
* Nothing is fetched from any site.

Stored by ``src/data/series_status.py``. The scorecard's own file gains
only call lines.
"""

from __future__ import annotations

import html
from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QCursor
from PyQt6.QtWidgets import QInputDialog, QLabel, QMenu, QTableWidgetItem

from src.data import series_status as ss
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

GROUP = "Progress"
STATUS, LENGTH, VIDEO, DATE = "status", "length", "video", "date"
COLUMNS = (STATUS, LENGTH, VIDEO, DATE)
TINTS = {ss.PUBLISHED: "success", ss.RECORDED: "info"}
NONE = "—"


def _say(project: Any, text: str) -> str:
    return pk.say(project, text)


def _alive(w: Any) -> bool:
    try:
        from PyQt6 import sip
        return w is not None and not sip.isdeleted(w)
    except Exception:
        return w is not None


# ── Patched in tests ───────────────────────────────────────────────────

def exec_menu(menu: QMenu) -> None:
    menu.exec(QCursor.pos())


def ask_text(parent: Any, title: str, prompt: str, text: str) -> tuple:
    return QInputDialog.getText(parent, title, prompt, text=text)


def open_url(address: str) -> None:
    from PyQt6.QtGui import QDesktopServices
    QDesktopServices.openUrl(QUrl(address))


# ── Wiring ─────────────────────────────────────────────────────────────

def install(sc: Any) -> None:
    """The "what is next" line above the table and the show / hide link at
    the end of the legend's row."""
    sc._series_n = 0
    sc.series_next = QLabel("")
    sc.series_next.setObjectName("series_next")
    sc.series_next.setTextFormat(Qt.TextFormat.RichText)
    sc.series_next.setWordWrap(True)                  # wraps in a narrow window
    sc.series_next.setStyleSheet(f"color: {PALETTE['ink_soft']};")
    sc.series_next.setVisible(False)
    sc.series_next.linkActivated.connect(lambda h: _on_next_link(sc, h))   # G.2's note
    outer = sc.layout()
    outer.insertWidget(max(0, outer.indexOf(sc.table)), sc.series_next)
    sc.series_link = QLabel("")
    sc.series_link.setObjectName("series_link")
    sc.series_link.setTextFormat(Qt.TextFormat.RichText)
    sc.series_link.setStyleSheet("font-size: 11px;")
    sc.series_link.linkActivated.connect(lambda _h: toggle(sc))
    sc.legend.layout().addWidget(sc.series_link)
    from src.ui import release_calendar_ui; release_calendar_ui.install(sc)   # G.15


def _link_text(project: Any) -> str:
    if project is not None and ss.shown(project):
        words = "Hide the status columns"
        tip = "Hide Status, Length, Video or link and Publish date (nothing is removed)."
    else:
        words = "Show status, length, video and date"
        tip = _say(project, "Show where each chapter stands (planned to published), its "
                            "length, its video or link and its publish date.")
    return words, tip


def toggle(sc: Any) -> None:
    p = sc.project
    if p is None:
        return
    ss.set_shown(p, not ss.shown(p))
    if sc.report is not None and sc.report.chapters:
        sc._render(sc.report)
    else:
        refresh_link(sc)


def refresh_link(sc: Any) -> None:
    words, tip = _link_text(sc.project)
    from src.ui import revise_look                       # N.8: readable on the card
    sc.series_link.setText(f"<a href='series' style='color:{revise_look.link(PALETTE['primary'])}'>"
                           f"{html.escape(words)}</a>")
    sc.series_link.setToolTip(tip)


def active(sc: Any) -> bool:
    return sc.project is not None and ss.shown(sc.project)


def is_series(sc: Any, col: int) -> bool:
    return 0 <= col < getattr(sc, "_series_n", 0)


# ── The columns ────────────────────────────────────────────────────────

def _chapter(sc: Any, chapter_report: Any) -> Any:
    try:
        _scope, ch = sc.project.find_chapter_with_scope(chapter_report.chapter_id)
        return ch
    except Exception:
        return None


def _parts(sc: Any) -> List[Any]:
    """The manuscript's chapters, in order."""
    try:
        ms = sc.project.get_manuscript_for(sc.report.scope)
        return list(getattr(ms, "chapters", None) or [])
    except Exception:
        return []


def _headers(project: Any) -> List[tuple]:
    video = "Link" if ss.is_article(project) else "Video or link"
    return [(STATUS, "Status", _say(project, "Where each chapter stands: planned, drafted, "
                                             "revised, ") + ss.label(project, ss.RECORDED).lower()
             + ", published. Drafted and revised follow the chapter's stage; click to change."),
            (LENGTH, "Length", "Minutes at your speaking pace." if _timed(project) else
             "Words."),
            (VIDEO, video, ("Its link, typed by you. Click to add or open it." if
                            ss.is_article(project) else
                            _say(project, "The chapter's videos in the Studio (▶) and its link "
                                          "(🔗), typed by you. Click to open or add."))),
            (DATE, "Publish date", "Typed by you." + (" It is the Article package's Date."
                                                      if ss.is_article(project) else ""))]


def _timed(project: Any) -> bool:
    from src.data import runtime
    return runtime.timed(project)


def add_columns(sc: Any) -> None:
    """Called at the end of the grid's drawing: put the four columns first
    when they are on, and the "what is next" line above the table."""
    sc._series_n = 0
    refresh_link(sc)
    if not active(sc) or sc.report is None:
        sc.series_next.setVisible(False)
        from src.ui import release_calendar_ui; release_calendar_ui.hide(sc)  # G.15
        return
    project, t = sc.project, sc.table
    heads = _headers(project)
    for c, (key, text, tip) in enumerate(heads):
        t.insertColumn(c)
        item = QTableWidgetItem(f"{GROUP}\n{text}")
        item.setData(Qt.ItemDataRole.UserRole, (GROUP, text))
        item.setData(Qt.ItemDataRole.UserRole + 1, key)
        item.setToolTip(tip)
        item.setForeground(QColor(word_ink("primary")))
        t.setHorizontalHeaderItem(c, item)
    sc._series_n = len(heads)
    sc._column_checks = [[] for _ in heads] + list(sc._column_checks)
    from src.ai.readiness import BOOK_ROW
    live = sc._live()[0]
    marks = _marks(project)
    parts = _parts(sc)
    for r, ch_report in enumerate(getattr(sc, "_rows", []) or []):
        if ch_report.chapter_id == BOOK_ROW:
            cells = _book_cells(sc, parts, live, marks)
        else:
            ch = _chapter(sc, ch_report)
            cells = (_part_cells(sc, ch_report.scope, ch, live, marks) if ch is not None
                     else [_plain("", "") for _ in heads])
        for c, item in enumerate(cells):
            t.setItem(r, c, item)
    _show_next(sc, parts)
    from src.ui import release_calendar_ui; release_calendar_ui.apply(sc)     # G.15


def _package_tip(project: Any, chapter_id: str) -> str:
    """F.15: which of the part's package documents have words ("" when the
    kind has no package of its own)."""
    ready, missing = ss.package_ready(project, chapter_id)
    if not ready and not missing:
        return ""
    from src.ai import media_package as mp
    name = mp.NAMES.get(pk.kind_of(project), "Package")
    if not missing:
        return f"\n{name}: ready ({', '.join(ready)})."
    if not ready:
        return f"\n{name}: not started (Publish ▸ Publishing)."
    return f"\n{name}: {', '.join(ready)} ready; not yet: {', '.join(missing)}."


def _marks(project: Any) -> dict:
    try:
        from src.video_studio import chapter_video
        return chapter_video.marks(project)
    except Exception:
        return {}


def _plain(text: str, tip: str, faint: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    item.setForeground(QColor(PALETTE["ink_faint" if faint else "ink"]))
    item.setToolTip(tip)
    return item


def _part_cells(sc: Any, scope: Optional[str], ch: Any, live: dict, marks: dict) -> list:
    from src.data import runtime
    from src.ui.scorecard_widget import tint
    p = sc.project
    st = ss.status(p, scope, ch)
    stored = ss.entry(p, ch.id)["status"]
    if stored:
        why = "Set by you."
    elif st == ss.PLANNED:
        why = _say(p, "No text yet. Once the chapter has text it is drafted.")
    else:
        from src.ai import chapter_stages as cst
        stage = cst.label(cst.stage_of(p, scope, ch.id))
        why = _say(p, f"From the chapter's stage ({stage}): Copyedit and Proof are revised, "
                      "the others drafted. Right-click the chapter's name to change its stage.")
    from src.ui import corrections_ui                     # G.10: ✎ and how many
    fixed, fixed_tip = corrections_ui.mark(p, ch.id)
    status = _plain(ss.label(p, st) + fixed,
                    f"{ss.label(p, st)}. {why}{_package_tip(p, ch.id)}{fixed_tip}"
                    "\nClick to change.", faint=st == ss.PLANNED)
    if st in TINTS:
        status.setBackground(tint(PALETTE[TINTS[st]]))
    cell, tip = ss.length(p, [ch], live)
    beside = ss.length_target(p, [ch], runtime.CHAPTER, live)
    length = _plain(cell, tip + (f": {beside}." if beside else "."))
    n, address = marks.get(ch.id, 0), ss.link(p, ch.id)
    bits = ([f"▶ {n}"] if n else []) + (["🔗"] if address else [])
    lines = []
    if n:
        lines.append(f"▶ {n} video{'s' if n != 1 else ''} in the Studio")
    if address:
        lines.append(f"🔗 {address}")
    video = _plain(" · ".join(bits) or NONE,
                   "\n".join(lines + ["Click to open or add."]) if lines else
                   ("No link yet. Click to add one." if ss.is_article(p) else
                    "No video or link yet. Click to add a link (▶ Add a video… is on the "
                    "chapter's right-click in Write)."), faint=not bits)
    when = ss.publish_date(p, ch.id)
    if when:
        tip = f"Publish date: {when}. Click to change."
    elif ss.is_article(p):
        tip = ("No date set: the article is dated the day you export it. Click to set the "
               "date (it is the Article package's Date).")
    else:
        tip = "No date yet. Click to type the publish date."
    date = _plain(ss.short_date(when) if when else NONE, tip, faint=not when)
    return [status, length, video, date]


def _book_cells(sc: Any, parts: list, live: dict, marks: dict) -> list:
    from src.data import runtime
    p, scope = sc.project, sc.report.scope
    counts = ss.counts(p, scope, parts)
    total = len(parts)
    many = pk.word(p, "chapter", plural=True)
    status = _plain(f"{counts[ss.PUBLISHED]} of {total}",
                    f"{counts[ss.PUBLISHED]} of {total} {many} published\n"
                    + "\n".join(f"{ss.label(p, s)}: {counts[s]}" for s in ss.STATUSES))
    cell, tip = ss.length(p, parts, live)
    beside = ss.length_target(p, parts, runtime.MANUSCRIPT, live)
    length = _plain(cell, tip + (f": {beside}." if beside else "."))
    with_video = sum(1 for ch in parts if marks.get(ch.id))
    with_link = sum(1 for ch in parts if ss.link(p, ch.id))
    bits = ([f"▶ {with_video}"] if with_video and not ss.is_article(p) else []) + \
        ([f"🔗 {with_link}"] if with_link else [])
    video = _plain(" · ".join(bits) or NONE,
                   (f"{with_video} of {total} {many} with a video in the Studio; "
                    if not ss.is_article(p) else "") + f"{with_link} of {total} with a link.")
    dated = sum(1 for ch in parts if ss.publish_date(p, ch.id))
    date = _plain(f"{dated} of {total}", f"{dated} of {total} {many} with a publish date.")
    return [status, length, video, date]


def next_line(project: Any, scope: Optional[str], parts: list) -> str:
    """"What's next: 2. “The Pier”, drafted → revised · 1 of 3 videos
    published" (rich text)."""
    total = len(parts)
    if not total:
        return ""
    counts = ss.counts(project, scope, parts)
    many = pk.word(project, "chapter", plural=total != 1)
    tail = f"{counts[ss.PUBLISHED]} of {total} {many} published"
    nxt = ss.next_part(project, scope, parts)
    if nxt is None:
        return f"<b>Every {html.escape(pk.word(project, 'chapter'))} is published.</b> " \
               f"{html.escape(tail)}"
    ch, now, to = nxt
    number = f"{ch.number}. " if getattr(ch, "number", 0) else ""
    title = html.escape(getattr(ch, "title", "") or "")
    return (f"<b>What's next:</b> {number}“{title}”, {html.escape(ss.label(project, now).lower())}"
            f" → <b>{html.escape(ss.label(project, to).lower())}</b> · {html.escape(tail)}")


def _show_next(sc: Any, parts: list) -> None:
    text = next_line(sc.project, sc.report.scope, parts)
    if text:
        from src.ui import adapted_from_ui                  # G.2: a source changed
        text += adapted_from_ui.series_note(sc.project, parts)
    sc.series_next.setText(text)
    sc.series_next.setToolTip("The first one, in order, not yet at the next status.")
    sc.series_next.setVisible(bool(text))


# ── Clicks ─────────────────────────────────────────────────────────────

def on_click(sc: Any, row: int, col: int) -> bool:
    """A click on one of the four columns: select the row, then change the
    cell. True when it was one of them. In the kind of the manuscript the
    scorecard shows (G.1)."""
    if not is_series(sc, col) or not _alive(sc):
        return False
    report = getattr(sc, "report", None)
    with pk.as_manuscript(sc.project, getattr(report, "scope", None)):
        return _on_click(sc, row, col)


def _on_click(sc: Any, row: int, col: int) -> bool:
    from src.ai.readiness import BOOK_ROW, OPENING_ROW
    item = sc.table.horizontalHeaderItem(col)
    key = item.data(Qt.ItemDataRole.UserRole + 1) if item is not None else None
    ch_report = sc._row_report(row)
    sc._select_row(row, None)
    if ch_report is None or ch_report.chapter_id in (BOOK_ROW, OPENING_ROW):
        return True
    ch = _chapter(sc, ch_report)
    if ch is None or not _alive(sc):
        return True
    if key == STATUS:
        status_menu(sc, ch_report.scope, ch)
    elif key == VIDEO:
        video_menu(sc, ch)
    elif key == DATE:
        ask_date(sc, ch)
    return True


def _changed(sc: Any, message: str = "") -> None:
    if not _alive(sc):
        return
    if sc.report is not None:
        sc._render(sc.report)
    if message:
        sc.status_label.setText(message)


def status_menu(sc: Any, scope: Optional[str], ch: Any) -> QMenu:
    p = sc.project
    now = ss.status(p, scope, ch)
    stored = ss.entry(p, ch.id)["status"]
    staged = ss.from_stage(p, scope, ch)
    menu = QMenu(sc)

    def pick(value: str) -> None:
        if ss.set_status(p, ch.id, value):
            _changed(sc, f"“{ch.title}”: {ss.label(p, ss.status(p, scope, ch)).lower()}.")

    def add(text: str, value: str, checked: bool) -> None:
        act = menu.addAction(text)
        act.setCheckable(True)
        act.setChecked(checked)
        act.triggered.connect(lambda _=False, v=value: pick(v))
    add(ss.label(p, ss.PLANNED), ss.PLANNED, stored == ss.PLANNED)
    add(f"From its stage: {ss.label(p, staged)}", "", not stored)
    add(ss.label(p, ss.RECORDED), ss.RECORDED, stored == ss.RECORDED)
    add(ss.label(p, ss.PUBLISHED), ss.PUBLISHED, stored == ss.PUBLISHED)
    menu.addSeparator()
    from src.ai import chapter_stages as cst
    from src.ui import chapter_stage_ui
    stage = cst.stage_of(p, scope, ch.id)

    def move(s: str) -> None:
        if cst.set_stage(p, scope, [ch.id], s):
            chapter_stage_ui.apply_stages(sc)
            _changed(sc)
    sub = chapter_stage_ui.stage_menu(menu, stage, move)
    sub.setTitle(f"Stage ({cst.label(stage)})")
    menu.addMenu(sub)
    from src.ui import adapted_from_ui                      # G.2: Adapted from ▸
    adapted_from_ui.add_menus(menu, p, scope, ch.id, lambda msg, _undo: _changed(sc, msg),
                              parent=sc)
    menu.setToolTipsVisible(True)
    menu.setToolTip(f"Now: {ss.label(p, now)}")
    exec_menu(menu)
    return menu


def _on_next_link(sc: Any, href: str) -> None:
    """The What's next line's Show what changed · Mark as reviewed (G.2)."""
    try:
        if not _alive(sc) or not href.startswith("adapt-"):
            return
        from src.ui import adapted_from_ui
        message = adapted_from_ui.on_link(sc, sc.project, href)
        if href.startswith("adapt-ok:"):
            _changed(sc, message)
        elif message and _alive(sc):
            sc.status_label.setText(message)
    except Exception as e:                       # never escape a slot
        print(f"[series page] {e}")


def video_menu(sc: Any, ch: Any) -> QMenu:
    p = sc.project
    menu = QMenu(sc)
    if not ss.is_article(p):
        try:
            from src.video_studio import chapter_video
            cards = chapter_video.cards(p, ch.id)
        except Exception:
            cards = []
        for card in cards:
            name = getattr(card, "name", "") or "video"
            short = name if len(name) <= 40 else name[:39] + "…"
            menu.addAction(f"▶ Open “{short}” in the Studio").triggered.connect(
                lambda _=False, cid=card.id: _open_card(sc, cid))
    address = ss.link(p, ch.id)
    target = ss.openable(address)
    if target:
        menu.addAction("🔗 Open the link").triggered.connect(
            lambda _=False: open_url(target))
    menu.addAction("Change the link…" if address else "Type the link…").triggered.connect(
        lambda _=False: ask_link(sc, ch))
    if address:
        menu.addAction("Remove the link").triggered.connect(
            lambda _=False: ss.set_link(p, ch.id, "") and _changed(sc, "Link removed."))
    exec_menu(menu)
    return menu


def _open_card(sc: Any, card_id: str) -> None:
    from src.ui.video_studio import chapter_video_ui
    if not chapter_video_ui.open_from_write(sc, sc.project, card_id) and _alive(sc):
        sc.status_label.setText("Open the project in the app's window to see its videos "
                                "in the Studio.")


def ask_link(sc: Any, ch: Any) -> None:
    p = sc.project
    text, ok = ask_text(sc, "Link", _say(p, f"Where “{ch.title}” is, once it is out (a web "
                                            "address). Leave it empty to remove it:"),
                        ss.link(p, ch.id))
    if ok and _alive(sc) and ss.set_link(p, ch.id, text):
        _changed(sc, "Link saved." if text.strip() else "Link removed.")


def ask_date(sc: Any, ch: Any) -> None:
    p = sc.project
    current = ss.publish_date(p, ch.id)
    d = ss.parse_date(current)
    text, ok = ask_text(sc, "Publish date",
                        f"When “{ch.title}” comes out, for example 1 December 2026. Leave it "
                        "empty to remove it:", ss.long_date(d) if d else current)
    if not ok or not _alive(sc):
        return
    if (text or "").strip() and ss.parse_date(text) is None:
        sc.status_label.setText(f"“{text.strip()}” isn't a date the app can read: try "
                                "1 December 2026 or 2026-12-01. Nothing was changed.")
        return
    if ss.set_date(p, ch.id, text):
        _changed(sc, "Publish date saved." if text.strip() else "Publish date removed.")
