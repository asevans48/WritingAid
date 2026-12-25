"""Prose Profile arranged as its mock, with its missing features (piece N.14).

The writer, 2 Dec: "one thing I do like is the way the prose profile is in
the stitch docs, including the prose profile and other plausible missing
features. Can we refactor the prose profile?" In both themes:

* a row of four figures: **Target** (the genre), **Measured** (the open
  chapter), **On target** ("5 of 7 measures", a count, never a grade) and
  **Voice** (the voice in use);
* at the left, **Project and scope** (the Kind, Checks, Length and Voice
  rows, moved as they are) and **Project Targets** (Tone, Style, Voice,
  **Point of view**, Genre, with suggestion chips; **Comparable
  authors**; **Do not write**; Additional Notes);
* at the right, **This chapter** (the existing panel, its figures as a
  radar and meters), **Against your voice** (the chapter beside the whole
  manuscript, measured the same way) and **Notes on this chapter** (the
  do-not-write words found in it, and the scorecard's open issues for it).

The new fields are kept by ``src/data/prose_extras.py``, written only when
used. No word of the old screen is changed; nothing is removed.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QObject, Qt
from PyQt6.QtWidgets import (
    QBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from src.data import prose_extras as px
from src.ui import theme
from src.ui.seen import word_ink
from src.ui.soon import soon

CHIPS: Dict[str, List[str]] = {          # the writer may edit these (question N.14 (d))
    "tone": ["foreboding", "melancholic", "tense", "wry", "warm", "hopeful", "eerie", "playful"],
    "style": ["minimalist", "lyrical", "cinematic", "spare", "ornate", "conversational"],
    "point_of_view": ["first person", "close third", "distant third", "omniscient",
                      "second person", "several viewpoints"],
}


def _c(token: str) -> str:
    return theme.color(token)


def _s(text: str) -> str:
    """The app's words in the open project's kind (F.15: "chapter" is an
    episode in a podcast)."""
    try:
        from src.models import project_kind as pk
        return pk.say(None, text)
    except Exception:
        return text


def _mark(widget: Any) -> Any:
    from src.ui.kind_words import app_text
    return app_text(widget)


# ── Small parts ──────────────────────────────────────────────────────────

def _chip_html(words: List[str], prefix: str, removable: bool = False) -> str:
    bits = []
    for i, w in enumerate(words):
        label = html.escape(w)
        if removable:
            bits.append(f"<span style='background:{theme.tint(_c('primary'), 0.16)};"
                        f" color:{_c('text')}'>&nbsp;{label}&nbsp;<a href='{prefix}:{i}'"
                        f" style='color:{_c('ink_soft')}; text-decoration:none'>✕</a>&nbsp;</span>")
        else:
            bits.append(f"<a href='{prefix}:{i}' style='color:{_c('ink_soft')};"
                        f" text-decoration:none'><span style='background:"
                        f"{theme.tint(_c('border'), 0.5)}'>&nbsp;+ {label}&nbsp;</span></a>")
    return "&nbsp; ".join(bits)


class ChipRow(QLabel):
    """Suggestions under a field: a click adds the word (once)."""

    def __init__(self, edit: QLineEdit, words: List[str], parent=None):
        super().__init__(parent)
        self.edit, self.words = edit, list(words)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setText(_chip_html(self.words, "add"))
        self.setToolTip("Click a word to add it to the field.")
        self.linkActivated.connect(self._add)

    def _add(self, href: str) -> None:
        try:
            word = self.words[int(href.split(":")[1])]
        except (ValueError, IndexError):
            return
        have = [x.strip() for x in self.edit.text().split(",") if x.strip()]
        if word.lower() in {h.lower() for h in have}:
            return
        self.edit.setText(", ".join(have + [word]))


class RulesBox(QWidget):
    """"Do not write": the writer's rules as chips with ✕, a field and
    + Add. ``changed`` is called after any change. A.49: **On purpose** is
    a second one, given its own words."""

    PLACEHOLDER = "A word or rule to avoid (e.g. suddenly, no weather openings)"
    TIP = ("Add this rule. Rules that are a word or a short phrase are looked for in the "
           "chapter; every rule goes to the model with the profile.")
    EMPTY = "No rules yet."

    def __init__(self, changed: Callable[[], None], parent=None, placeholder: str = "",
                 tip: str = "", empty: str = ""):
        super().__init__(parent)
        self.rules: List[str] = []
        self._empty = empty or self.EMPTY
        self._changed = changed
        self._last_removed: Optional[tuple] = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.chips = QLabel()
        self.chips.setTextFormat(Qt.TextFormat.RichText)
        self.chips.setWordWrap(True)
        self.chips.linkActivated.connect(self._remove)
        lay.addWidget(self.chips)
        row = QHBoxLayout()
        self.field = QLineEdit()
        self.field.setPlaceholderText(placeholder or self.PLACEHOLDER)
        self.field.returnPressed.connect(self._add)
        row.addWidget(self.field, 1)
        self.add_btn = QPushButton("+ Add")
        self.add_btn.setToolTip(tip or self.TIP)
        self.add_btn.clicked.connect(self._add)
        row.addWidget(self.add_btn)
        lay.addLayout(row)
        self.undo_link = QLabel("")
        self.undo_link.setTextFormat(Qt.TextFormat.RichText)
        self.undo_link.linkActivated.connect(self._undo)
        self.undo_link.setVisible(False)
        lay.addWidget(self.undo_link)
        self._show()

    def set_rules(self, rules: List[str]) -> None:
        self.rules = list(rules)
        self._last_removed = None
        self.undo_link.setVisible(False)
        self._show()

    def _show(self) -> None:
        if self.rules:
            self.chips.setText(_chip_html(self.rules, "del", removable=True))
        else:
            self.chips.setText(f"<span style='color:{_c('ink_soft')}'>"
                               f"{html.escape(self._empty)}</span>")

    def _add(self) -> None:
        text = self.field.text().strip()
        if not text or text.lower() in {r.lower() for r in self.rules}:
            self.field.clear()
            return
        self.rules.append(text)
        self.field.clear()
        self._show()
        self._changed()

    def _remove(self, href: str) -> None:
        try:
            i = int(href.split(":")[1])
            rule = self.rules.pop(i)
        except (ValueError, IndexError):
            return
        self._last_removed = (i, rule)                  # rule 15: put back with one click
        self.undo_link.setText(f"<span style='color:{_c('ink_soft')}'>Removed “"
                               f"{html.escape(rule)}”.</span> <a href='undo'>Put it back</a>")
        self.undo_link.setVisible(True)
        self._show()
        self._changed()

    def _undo(self, _href: str = "") -> None:
        if self._last_removed is None:
            return
        i, rule = self._last_removed
        self.rules.insert(min(i, len(self.rules)), rule)
        self._last_removed = None
        self.undo_link.setVisible(False)
        self._show()
        self._changed()


BOOK_AFTER_MS = 50      # the page is drawn first, then the whole book is measured (SP.10)


# ── The page ─────────────────────────────────────────────────────────────

class Page(QObject):
    """Holds the parts the screen gained; ``widget.page``."""

    def __init__(self, widget: Any):
        super().__init__(widget)
        self.w = widget
        self.snapshot = None
        self.book_rows: Dict[str, str] = {}
        self._book_job: Any = None             # the task measuring the book, while it runs
        self._book_soon = False                # it will be started in a moment
        self._book_of: Any = None              # the project ``book_rows`` and the task are of

    # figures ─────────────────────────────────────────────────────────
    def refresh_tiles(self) -> None:
        w = self.w
        genre = (w.genre_edit.text() or "").strip()
        self.t_target.figure.setText(genre or "Not set")
        self.t_target.note.setText("the genre you set" if genre else "type it under Genre")
        self.t_target.note.setVisible(True)
        snap = self.snapshot
        if snap is not None and getattr(snap, "words", 0):
            self.t_measured.figure.setText(f"{snap.words:,} words")
            self.t_measured.note.setText(snap.chapter_title or "")
            compared = [r for r in snap.rows if r.verdict]
            ok = [r for r in compared if r.verdict == "on target"]
            self.t_ontarget.figure.setText(f"{len(ok)} of {len(compared)}" if compared else "—")
            self.t_ontarget.note.setText("measures" if compared else "nothing to compare yet")
            tone = "score-ready" if compared and len(ok) == len(compared) else (
                "score-needs-work" if compared else "text")
            self.t_ontarget.figure.setStyleSheet(
                self.t_ontarget.figure.styleSheet() + f" color: {word_ink(tone)};")
        else:
            self.t_measured.figure.setText(_s("No chapter open"))
            self.t_measured.note.setText("open one in Write")
            self.t_ontarget.figure.setText("—")
            self.t_ontarget.note.setText(_s("open a chapter to measure it"))
        for t in (self.t_measured, self.t_ontarget):
            t.note.setVisible(True)
        self.t_ontarget.setToolTip("How many of the open chapter's measures sit inside the "
                                   "target for your genre. A count of measures, not a grade.")
        fam = ""
        try:
            fam = w.voice_row.family() if getattr(w.voice_row, "project", None) else ""
        except Exception:
            fam = ""
        self.t_voice.figure.setText({"spoken": "Spoken", "article": "Article"}.get(fam, "Written"))
        self.t_voice.note.setText("the voice your “in my voice” actions use")
        self.t_voice.note.setVisible(True)

    # this chapter ────────────────────────────────────────────────────
    def on_snapshot(self, snapshot: Any, chapter_text: str = "") -> None:
        from src.ui import prose_radar
        self.snapshot = snapshot
        items = prose_radar.measures(snapshot) if snapshot is not None else []
        self.radar.set_measures(items)
        self.meters.set_measures(items)
        self.meters.setVisible(False)          # the panel's table keeps every figure and source
        self.refresh_tiles()
        self._notes(chapter_text)
        self._start_book()

    def _notes(self, chapter_text: str, chapter_id: Any = None, head: str = "") -> None:
        """``chapter_id``: the part the text is of, when it is not the one
        open in Write (PC.2); ``head``: a line above the notes."""
        bits = []
        pp = self.w.get_data()
        for rule, n in px.broken(pp, chapter_text):
            bits.append(f"<li><b style='color:{word_ink('error-words')}'>Do not write</b> “"
                        f"{html.escape(rule)}”: in this chapter {n} time{'s' if n != 1 else ''}"
                        f" (Find it with Ctrl+F in Write).</li>")
        bits += self._scorecard_lines(chapter_id)
        soon(lambda: self._refit(self.notes), self.notes)
        if bits:
            self.notes.setText(head + _s("<ul style='margin-left:-14px'>" + "".join(bits[:8])
                                         + "</ul>"))
        else:
            self.notes.setText(head + _s(f"<span style='color:{_c('ink_soft')}'>Nothing to "
                                         "note: no do-not-write word in this chapter, and no "
                                         "open issue from the last readiness check.</span>"))

    def _scorecard_lines(self, chapter_id: Any = None) -> List[str]:
        """The open chapter's (or ``chapter_id``'s, PC.2) problems and
        needs-work cells from the scorecard's last check (no new check runs
        here)."""
        try:
            mw = self.w.window()
            sc = getattr(getattr(mw, "grader_widget", None), "scorecard", None)
            me = getattr(mw, "manuscript_editor", None)
            ce = getattr(me, "current_chapter_editor", None)
            report = getattr(sc, "report", None)
            if sc is None or report is None or (ce is None and chapter_id is None):
                return []
            from src.ai import readiness as rd
            cid = chapter_id or getattr(ce.chapter, "id", None)
            g = rd.grid(report)
            out = []
            for ch, cells in g.rows:
                if getattr(ch, "chapter_id", None) != cid:
                    continue
                for spec, res in zip(g.columns, cells):
                    if res is not None and res.status in ("problem", "needs_work"):
                        word = "Problem" if res.status == "problem" else "Needs work"
                        tone = "error-words" if res.status == "problem" else "warn-words"
                        out.append(f"<li><b style='color:{word_ink(tone)}'>{word}</b> "
                                   f"{html.escape(spec.label)}: {res.count} found "
                                   f"(the Critique's scorecard)</li>")
            return out
        except Exception as e:
            print(f"[prose page] scorecard: {e}")
            return []

    # against your voice ──────────────────────────────────────────────
    def _start_book(self) -> None:
        """Measure the whole manuscript the same way, in the background
        (``background.py``, SP.10) once the page is drawn; shown beside the
        chapter. It lands only while the project it is of is the one open, and
        the page is there."""
        snap = self.snapshot
        if snap is None:
            self.voice_card_body.setText(_s(
                f"<span style='color:{_c('ink_soft')}'>Open a chapter in Write to see it "
                "beside your whole manuscript.</span>"))
            return
        mw = self.w.window()
        project = getattr(mw, "current_project", None)
        if project is not self._book_of:               # another project's figures are not these
            if self._book_job is not None:
                self._book_job.stop()
            self._book_job, self._book_of, self.book_rows = None, project, {}
            from src.ai import prose_scope; prose_scope.forget()   # PC.1: the old one's figures
        if project is None or self._book_busy():
            self._show_voice()
            return
        if not self._book_soon:
            self._book_soon = True
            soon(self._measure_book, self, self.w, ms=BOOK_AFTER_MS)

    def _measure_book(self) -> None:
        """PC.1: the open subproject as a whole, every part counted (loaded
        from disk when not open; no cut), part by part (``prose_scope``)."""
        self._book_soon = False
        project = getattr(self.w.window(), "current_project", None)
        if project is None or project is not self._book_of or self._book_busy():
            return                                     # closed, or another was opened
        from src.ui import prose_levels
        self._book_job = prose_levels.whole_beside(self, project)

    def _book_busy(self) -> bool:
        """The whole is being measured (a run another one stopped is not)."""
        job = self._book_job
        if job is not None and getattr(job, "stopping", False):
            self._book_job = job = None
        return job is not None

    @staticmethod
    def _refit(label: Any) -> None:
        label.updateGeometry()
        p = label.parentWidget()
        if p is not None and p.layout() is not None:
            p.layout().invalidate()
            p.adjustSize()

    def _show_voice(self) -> None:
        snap = self.snapshot
        if snap is None or not snap.rows:
            return
        rows = []
        from src.ui import prose_levels
        head = prose_levels.whole_heading(self._book_of)         # PC.1
        for r in snap.rows:
            whole = self.book_rows.get(r.label, "…")
            rows.append(f"<tr><td style='padding:3px 10px 3px 0; color:{_c('ink_soft')}'>"
                        f"{html.escape(r.label)}</td><td style='padding:3px 10px;'>"
                        f"{html.escape(r.value)}</td><td style='padding:3px 0 3px 10px;"
                        f" color:{_c('ink_soft')}'>{html.escape(whole)}</td></tr>")
        self.voice_card_body.setText(_s(
            f"<table><tr><td></td><td style='padding:0 10px; color:{_c('ink_soft')}'>"
            f"This chapter</td><td style='padding:0 0 0 10px; color:{_c('ink_soft')}'>"
            f"{html.escape(head)}</td></tr>" + "".join(rows) + "</table>"
            f"<p style='color:{_c('ink_soft')}'>Your own voice is the book you have written: "
            "a chapter far from it is worth a look. A named author is compared only from their "
            "text in Dataset Curation's library (not yet offered here).</p>"))
        self._refit(self.voice_card_body)


def _card(title: str) -> Any:
    from src.ui.ui_kit import card
    c = card()
    head = QLabel(title)
    head.setProperty("subheading", True)
    c.layout().addWidget(head)
    c.head = head
    return c


def _index_of(layout: Any, widget: Any) -> int:
    for i in range(layout.count()):
        if layout.itemAt(i).widget() is widget:
            return i
    return -1


def build(widget: Any, header: Any, description: Any) -> Optional[Page]:
    """Arrange the Prose Profile (both themes). Called once at the end of
    ``ProseProfileWidget._init_ui``."""
    try:
        from src.ui import ui_parts
        from src.ui.revise_look import _columns, heading
        heading(header, description, crumb="Project / Prose Profile")
        page = Page(widget)
        widget.page = page
        layout = widget.content_layout
        targets = next((layout.itemAt(i).widget() for i in range(layout.count())
                        if layout.itemAt(i).widget() is not None
                        and layout.itemAt(i).widget().inherits("QGroupBox")), None)
        if targets is None:
            return page
        fl = targets.layout()
        changed = widget.content_changed.emit

        # The four figures.
        tiles = QWidget()
        row = QHBoxLayout(tiles)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        page.t_target = ui_parts.stat_tile("TARGET", "—")
        page.t_measured = ui_parts.stat_tile("MEASURED", "—")
        page.t_ontarget = ui_parts.stat_tile("ON TARGET", "—")
        page.t_voice = ui_parts.stat_tile("VOICE", "—")
        for t in (page.t_target, page.t_measured, page.t_ontarget, page.t_voice):
            t.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            row.addWidget(t, 1)

        # Project and scope: the four rows, moved as they are.
        scope = _card("Project and scope")
        page.scope_card, page.tiles = scope, tiles        # PC.2: Measuring ▾ and the breadcrumb
        for name in ("kind_row", "checks_row", "length_row", "voice_row"):
            r = getattr(widget, name, None)
            if r is not None:
                fl.removeWidget(r)
                scope.layout().addWidget(r)

        # New fields and chips inside Project Targets.
        def insert_after(anchor: Any, *items: Any) -> None:
            at = _index_of(fl, anchor)
            for k, it in enumerate(items):
                fl.insertWidget(at + 1 + k, it)

        insert_after(widget.tone_edit, ChipRow(widget.tone_edit, CHIPS["tone"]))
        insert_after(widget.style_edit, ChipRow(widget.style_edit, CHIPS["style"]))
        pov_label = QLabel("Point of view")
        pov_label.setStyleSheet("font-weight: bold;")
        widget.pov_edit = QLineEdit()
        widget.pov_edit.setPlaceholderText("Whose eyes, and how close (e.g. close third, "
                                           "Mara only; first person, past tense)")
        widget.pov_edit.textChanged.connect(changed)
        insert_after(widget.voice_edit, pov_label, widget.pov_edit,
                     ChipRow(widget.pov_edit, CHIPS["point_of_view"]))
        notes_label = next((fl.itemAt(i).widget() for i in range(fl.count())
                            if isinstance(fl.itemAt(i).widget(), QLabel)
                            and fl.itemAt(i).widget().text() == "Additional Notes"), None)
        at = _index_of(fl, notes_label) if notes_label is not None else fl.count()
        authors_label = QLabel("Comparable authors")
        authors_label.setStyleSheet("font-weight: bold;")
        widget.authors_edit = QLineEdit()
        widget.authors_edit.setPlaceholderText("Writers whose work sits beside yours (e.g. "
                                               "Raymond Chandler, Jeff VanderMeer)")
        widget.authors_edit.textChanged.connect(changed)
        rules_label = QLabel("Do not write")
        rules_label.setStyleSheet("font-weight: bold;")
        widget.rules_box = RulesBox(changed)
        from src.ui import genre_line
        widget.purpose_label, widget.purpose_box = genre_line.purpose_box(RulesBox, changed)
        for k, it in enumerate((authors_label, widget.authors_edit, rules_label,
                                widget.rules_box, widget.purpose_label, widget.purpose_box)):
            fl.insertWidget(at + k, it)
        page.genre_line = genre_line.attach(widget, insert_after)          # A.49
        for e in (widget.genre_edit,):
            e.textChanged.connect(lambda *_: page.refresh_tiles())

        # The right column.
        right_box = QWidget()
        right = QVBoxLayout(right_box)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(12)
        from src.ui.prose_radar import Meters, Radar
        page.radar, page.meters = Radar(), Meters()
        page.radar.setVisible(False)
        page.meters.setVisible(False)
        page.chapter_slot = right                       # "This chapter" goes first (attach)
        right.addWidget(page.radar)
        right.addWidget(page.meters)
        voice = _card("Against your voice")
        from src.ui.ui_kit import FitLabel
        page.voice_card_body = _mark(FitLabel(f"<span style='color:{_c('ink_soft')}'>Open a "
                                            "chapter in Write to see it beside your whole "
                                            "manuscript.</span>"))
        page.voice_card_body.setTextFormat(Qt.TextFormat.RichText)
        page.voice_card_body.setWordWrap(True)
        voice.layout().addWidget(page.voice_card_body)
        right.addWidget(voice)
        notes = _card("Notes on this chapter")
        page.notes = _mark(FitLabel(f"<span style='color:{_c('ink_soft')}'>Open a chapter in "
                                  "Write.</span>"))
        page.notes.setTextFormat(Qt.TextFormat.RichText)
        page.notes.setWordWrap(True)
        notes.layout().addWidget(page.notes)
        right.addWidget(notes)
        right.addStretch(1)

        left_box = QWidget()
        left = QVBoxLayout(left_box)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(12)
        i = _index_of(layout, targets)
        layout.removeWidget(targets)
        left.addWidget(scope)
        left.addWidget(targets)
        cols = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        cols.setSpacing(16)
        cols.addWidget(left_box, 58, Qt.AlignmentFlag.AlignTop)
        cols.addWidget(right_box, 42, Qt.AlignmentFlag.AlignTop)
        layout.insertWidget(max(0, i), tiles)
        layout.insertLayout(max(0, i) + 1, cols)
        _columns(widget, cols, [58, 42])
        from src.ui import prose_levels; prose_levels.install(widget, page)   # PC.2: Measuring ▾
        page.refresh_tiles()
        return page
    except Exception as e:                       # the screen stays as it was built
        print(f"[prose page] {e}")
        return getattr(widget, "page", None)


def attach_panel(widget: Any, panel: Any) -> bool:
    """Put the existing "This chapter" panel first in the right column, its
    radar and meters under its title."""
    page = getattr(widget, "page", None)
    if page is None or panel is None:
        return False
    widget.content_layout.removeWidget(panel)
    page.chapter_slot.insertWidget(0, panel)
    lay = panel.layout()
    at = lay.indexOf(panel.body) + 1
    page.chapter_slot.removeWidget(page.radar)
    page.chapter_slot.removeWidget(page.meters)
    lay.insertWidget(at, page.radar)
    lay.insertWidget(at + 1, page.meters)
    return True


def on_snapshot(widget: Any, snapshot: Any, chapter_text: str = "") -> None:
    page = getattr(widget, "page", None)
    if page is not None:
        try:
            page.on_snapshot(snapshot, chapter_text)
        except Exception as e:
            print(f"[prose page] snapshot: {e}")


def load(widget: Any, profile: Any) -> None:
    if getattr(widget, "pov_edit", None) is None:
        return
    for edit in (widget.pov_edit, widget.authors_edit):
        edit.blockSignals(True)
    widget.pov_edit.setText(px.get(profile, "point_of_view"))
    widget.authors_edit.setText(px.get(profile, "comparable_authors"))
    for edit in (widget.pov_edit, widget.authors_edit):
        edit.blockSignals(False)
    widget.rules_box.set_rules(px.rules(profile))
    if getattr(widget, "purpose_box", None) is not None:
        widget.purpose_box.set_rules(px.purposes(profile))
    page = getattr(widget, "page", None)
    if page is not None:
        page.refresh_tiles()
        if getattr(page, "genre_line", None) is not None:
            page.genre_line.refresh()


def store(widget: Any, profile: Any) -> None:
    if getattr(widget, "pov_edit", None) is None:
        return
    px.set_(profile, "point_of_view", widget.pov_edit.text())
    px.set_(profile, "comparable_authors", widget.authors_edit.text())
    px.set_rules(profile, widget.rules_box.rules)
    if getattr(widget, "purpose_box", None) is not None:
        px.set_purposes(profile, widget.purpose_box.rules)
