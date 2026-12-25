"""The Companion tab beside a chapter: where you left off, margin notes,
a reader's-eye pass, and the story memory."""

from __future__ import annotations

import html
import re
from typing import Any, Callable, List, Optional, Set

from PyQt6.QtCore import QThread, Qt, QUrl, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QScrollArea, QSizePolicy, QTextBrowser,
    QToolButton, QVBoxLayout, QWidget,
)

# Background work runs through the shared helper (R.2). These names are kept
# so existing imports (and tests that wait on ``_RUNNING``) keep working.
from src.ui import background as _background  # noqa: E402
from src.ui.ui_kit import confirm_delete

_RUNNING = _background._RUNNING
BackgroundTask = _background.Task


def run_background(fn: Callable[[], Any], on_done: Callable[[Any, str], None]) -> "BackgroundTask":
    return _background.run_background(fn, on_done, label="companion")


# Moved to the shared kit (U.1); imported here so every existing
# ``from src.ui.companion_panel import CollapsibleSection`` keeps working.
from src.ui.ui_kit import PALETTE, CollapsibleSection, plain_look, section_header, text_style, wrap_items  # noqa: E402
from src.ui.theme import color as _tc, qcolor as _tq


def _divider(text: str) -> QLabel:
    return section_header(text)


def _small(text: str = "", tone: str = "ink_soft") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(text_style(tone, 10))
    from src.ui import empty_shut; return empty_shut.standing(label)   # E.4b: not something in its section


class CompanionPanel(QWidget):
    jump_requested = pyqtSignal(str)            # text to find and select
    note_action = pyqtSignal(object)            # companion.Note with an action
    note_dismissed = pyqtSignal(object)         # companion.Note
    note_fix_requested = pyqtSignal(object)     # companion.Note → Suggestions
    reader_pass_requested = pyqtSignal()
    reader_again_requested = pyqtSignal()       # P.7: Read again (a kept reading was shown)
    overdescribed_requested = pyqtSignal()      # check this chapter (with the model if any)
    expand_requested = pyqtSignal(object)       # overdescription.Flag → Expand dialog
    ask_requested = pyqtSignal(object)          # companion.Note
    style_sheet_changed = pyqtSignal()
    memory_changed = pyqtSignal()
    habit_changed = pyqtSignal()                # a writing goal was set or changed (H.1)
    notes_changed = pyqtSignal()                # notes or Reader's eye changed (D.13c: Feedback tab)

    one_way = None                              # LF.5: ``feedback_one_way``, in the Feedback tab

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project = None
        self.chapter_text = ""
        self.notes: list = []
        self.flags: list = []
        self.reader_report = None                   # the last Reader's eye report (D.13c)
        self.reader_time = ""
        self.sections: dict = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(2)

        # Which chapter this is about, and open/close all.
        top = QHBoxLayout()
        top.setContentsMargins(6, 4, 4, 0)
        self.chapter_label = QLabel("")
        self.chapter_label.setWordWrap(True)
        self.chapter_label.setStyleSheet(text_style("primary_ink", 12, bold=True))
        self.chapter_label.linkActivated.connect(self._on_stage_link)   # its stage (3.1)
        top.addWidget(self.chapter_label, 1)
        for label, tip, is_open in (("▾ all", "Open every section", True),
                                    ("▸ all", "Close every section", False)):
            btn = QToolButton()
            btn.setText(label)
            btn.setToolTip(tip)
            btn.setAutoRaise(True)
            btn.setStyleSheet(f"QToolButton {{ border: none; color: {PALETTE['ink_soft']}; font-size: 10px; padding: 1px 4px; }}"
                              f" QToolButton:hover {{ background: {PALETTE['surface_hover']}; border-radius: 3px; }}")
            btn.clicked.connect(lambda _=False, o=is_open: self.set_all_open(o))
            top.addWidget(btn)
        outer.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll = scroll
        body = QWidget()
        self.body = body                             # E.4 moves it into the Feedback tab's scroll
        layout = QVBoxLayout(body)
        layout.setContentsMargins(6, 0, 6, 6)
        layout.setSpacing(2)
        scroll.setWidget(body)
        outer.addWidget(scroll)

        layout.addWidget(_divider("THIS CHAPTER"))
        from src.ui import tests_cards; tests_cards.install(self, layout)   # C.1: Tests, above the rest

        # Where you left off
        v = self._section(layout, "Where you left off", "left_off")
        self.left_off_label = QLabel("")
        self.left_off_label.setWordWrap(True)
        self.left_off_label.setTextFormat(Qt.TextFormat.RichText)
        v.addWidget(self.left_off_label)
        from src.ui import habit_view                              # the writing habit (H.1)
        self.habit_link = habit_view.HabitLink(self.habit_changed.emit)
        v.addWidget(self.habit_link)
        from src.ui import empty_shut; empty_shut.standing(self.habit_link)   # E.4b
        self.recap_label = QLabel("")
        self.recap_label.setWordWrap(True)
        self.recap_label.setStyleSheet(text_style("accent-ink"))
        v.addWidget(self.recap_label)
        from src.ui import series_carry_ui; series_carry_ui.install(self, v)   # G.16: earlier books
        from src.ui import callbacks_ui; callbacks_ui.install(self, v)   # G.18: Said before

        # Notes
        v = self._section(layout, "Notes as you write", "notes")
        self.notes_status = _small("Notes appear here when you finish a paragraph.")
        v.addWidget(self.notes_status)
        self.notes_list = QListWidget()
        wrap_items(self.notes_list)   # LF.3
        self.notes_list.setMinimumHeight(110)
        self.notes_list.itemDoubleClicked.connect(lambda _i: self._go_to_note())
        v.addWidget(self.notes_list)
        from src.ui.ui_kit import FlowLayout, short_label
        row = FlowLayout()                     # U.3a: wraps in a narrow panel
        self.go_btn = QPushButton("Go to")
        self.go_btn.clicked.connect(self._go_to_note)
        self.fix_note_btn = QPushButton("💡 Suggest fix")
        self.fix_note_btn.setToolTip("Open Suggestions on this sentence, focused on the note")
        self.fix_note_btn.clicked.connect(self._fix_note)
        self.act_btn = QPushButton("Mark event done")
        self.act_btn.clicked.connect(self._act_on_note)
        self.dismiss_btn = QPushButton("Dismiss")
        self.dismiss_btn.clicked.connect(self._dismiss_note)
        self.ask_btn = QPushButton("💬 Ask")
        self.ask_btn.clicked.connect(self._ask_note)
        # U.3b: shorter words in a narrow panel before the row wraps
        for b, short in ((self.fix_note_btn, "💡 Fix"), (self.act_btn, "✓ Event"),
                         (self.dismiss_btn, "✕")):
            short_label(b, short)
        for b in (self.go_btn, self.fix_note_btn, self.act_btn, self.ask_btn, self.dismiss_btn):
            row.addWidget(b)
        v.addLayout(row)
        self.notes_list.currentRowChanged.connect(self._update_note_buttons)

        # Next fixes: the chapter's queue for its stage (3.2). Today's three
        # fixes, on trial below it, were retired in D.6: the model's three and
        # the scorecard's fixes now show on the card.
        v = self._section(layout, "Next fixes", "fixes")
        from src.ui import next_fixes; self.queue = next_fixes.install(self, v)

        # Overly descriptive statements
        v = self._section(layout, "Overly descriptive", "overdescribed")
        self.over_status = _small("Statements that tell instead of show — “too” and “almost” "
                                  "are clues, not proof.")
        v.addWidget(self.over_status)
        self.over_btn = QPushButton("🔍 Check this chapter")
        self.over_btn.clicked.connect(self.overdescribed_requested.emit)
        v.addWidget(self.over_btn)
        self.over_list = QListWidget()
        wrap_items(self.over_list)
        self.over_list.setMaximumHeight(140)
        self.over_list.itemDoubleClicked.connect(lambda _i: self._expand_flag())
        v.addWidget(self.over_list)
        row = QHBoxLayout()
        self.expand_btn = QPushButton("Expand…")
        self.expand_btn.setToolTip("Ways to expand it in your voice; accept one to put it in "
                                   "the chapter")
        self.expand_btn.clicked.connect(self._expand_flag)
        go = QPushButton("Go to")
        go.clicked.connect(self._go_to_flag)
        row.addWidget(self.expand_btn)
        row.addWidget(go)
        row.addStretch()
        v.addLayout(row)

        # Reader's eye
        v = self._section(layout, "Reader's eye", "reader")
        self.reader_btn = QPushButton("👁 Read this chapter as a reader")
        self.reader_btn.clicked.connect(self.reader_pass_requested.emit)
        v.addWidget(self.reader_btn)
        self.reader_view = QTextBrowser()
        self.reader_view.setOpenLinks(False)
        self.reader_view.anchorClicked.connect(self._reader_link)
        self.reader_view.setMinimumHeight(150)
        self.reader_view.setPlaceholderText(
            "Where attention dips, what a reader is wondering, and which emotional beats land.")
        v.addWidget(self.reader_view)

        layout.addWidget(_divider("WHOLE BOOK"))

        # Story memory
        v = self._section(layout, "Story memory", "memory")
        v.addWidget(_small("Decisions you've settled. Every AI tool reads these; 📌 pinned ones "
                           "are always included; “· this chapter” ones are about this chapter."))
        self.memory_list = QListWidget()
        wrap_items(self.memory_list)   # LF.3
        self.memory_list.setMinimumHeight(110)
        v.addWidget(self.memory_list)
        row = QHBoxLayout()
        self.memory_edit = QLineEdit()
        self.memory_edit.setPlaceholderText("e.g. Tobin doesn't know about the schedule")
        self.memory_edit.returnPressed.connect(self._add_memory)
        row.addWidget(self.memory_edit, 1)
        add = QPushButton("Add")
        add.clicked.connect(self._add_memory)
        row.addWidget(add)
        v.addLayout(row)
        row = FlowLayout()                       # E.4: wraps where the panel is narrow
        self.pin_btn = QPushButton("📌 Pin / unpin")
        self.pin_btn.clicked.connect(self._toggle_pin)
        self.accept_btn = QPushButton("✓ Keep suggestion")
        self.accept_btn.clicked.connect(self._accept_memory)
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.clicked.connect(self._delete_memory)
        for b in (self.pin_btn, self.accept_btn, self.delete_btn):
            row.addWidget(b)
        v.addLayout(row)

        # Personal style sheet
        v = self._section(layout, "Your style sheet", "style_sheet")
        v.addWidget(_small("Your own rules — learned from what you ignore and fix, or typed in: "
                           "“allow vethari” · “prefer grey over gray” · “avoid very” · "
                           "“keep passive voice” · or any note."))
        self.style_status = _small("", "accent_ink")
        v.addWidget(self.style_status)
        self.sheet_list = QListWidget()
        wrap_items(self.sheet_list)   # LF.3
        self.sheet_list.setMinimumHeight(90)
        self.sheet_list.setToolTip("Double-click a rule to reword it.")
        self.sheet_list.itemDoubleClicked.connect(lambda _i: self._reword_rule())   # 4.1
        v.addWidget(self.sheet_list)
        row = QHBoxLayout()
        self.sheet_edit = QLineEdit()
        self.sheet_edit.setPlaceholderText("e.g. prefer grey over gray")
        self.sheet_edit.returnPressed.connect(self._add_rule)
        row.addWidget(self.sheet_edit, 1)
        add_rule = QPushButton("Add")
        add_rule.clicked.connect(self._add_rule)
        row.addWidget(add_rule)
        v.addLayout(row)
        row = FlowLayout()
        keep = QPushButton("✓ Keep suggestion")
        keep.clicked.connect(self._accept_rule)
        delete = QPushButton("Delete")
        delete.clicked.connect(self._delete_rule)
        row.addWidget(keep)
        row.addWidget(delete)
        v.addLayout(row)
        layout.addStretch()
        self._apply_collapsed()
        self._update_note_buttons()
        from src.ui import companion_views; companion_views.install(self, outer, layout)   # D.15: three views

    # ── Sections ─────────────────────────────────────────────────────

    def _section(self, layout, title: str, key: str) -> QVBoxLayout:
        section = CollapsibleSection(title, key)
        section.toggled.connect(self._section_toggled)
        self.sections[key] = section
        layout.addWidget(section)
        return section.body_layout

    def _apply_collapsed(self, only: str = "") -> None:
        """Each section (or ``only`` the one just filled) open or shut as it
        should be, quietly: nothing is saved (E.4b)."""
        from src.ui import companion_stage_sections                      # D.7
        closed = companion_stage_sections.closed(self.project, getattr(self, "_chapter", None),
                                                 self.sections)
        way, drawn = self.one_way, []
        if way is not None:                                              # LF.5: what is asked for, seen
            closed, drawn = set(closed) - way.open_now, way.redraw(only)
        turned = [(key, s) for key, s in self.sections.items()
                  if only in ("", key) and s.is_open() != (key not in closed)]
        if turned or drawn:
            from src.ui import panel_tabs
            with panel_tabs.held(getattr(self, "scroll", None), self.sections.values()):    # E.11
                for key, section in turned:
                    section.set_open(key not in closed)
                for section, on in drawn:
                    section.setVisible(on)

    def _section_toggled(self, key: str, collapsed: bool) -> None:
        from src.data import companion_state as cs
        if self.one_way is not None:
            self.one_way.open_now.discard(key)       # LF.5: theirs from here on
        cs.set_section_collapsed(self.project, key, collapsed)

    def set_all_open(self, is_open: bool) -> None:
        for section in self.sections.values():
            if section.is_open() != is_open:
                section.header.setChecked(is_open)       # saves, like a click

    def open_section(self, key: str) -> None:
        from src.ui import companion_views; companion_views.show_for(self, key)   # D.15: its view
        section = self.sections.get(key)
        if section is not None and not section.is_open():
            section.header.setChecked(True)
        if section is not None:
            from src.ui import panel_tabs; panel_tabs.scroll_to(self.scroll, section)   # E.4

    def to_top(self, bring: bool = False) -> None:
        """The Companion's head at the top of what scrolls it (E.4: the
        Feedback tab's scroll). Without ``bring``, not if its head is in
        view already."""
        bar = self.scroll.verticalScrollBar()
        if self.scroll.isAncestorOf(self):
            if bring or bar.value() > self.y():
                from src.ui import panel_tabs; panel_tabs.scroll_to(self.scroll, self, top=True)
        else:
            bar.setValue(bar.minimum())

    def show_left_off(self) -> None:
        """Companion (Details until D.15; D.13c): "Where you left off" open and in view, at the
        top. Opened for now, not remembered: the writer's own open or
        closed choice for the section is kept as it was."""
        from src.ui import companion_views; companion_views.show_for(self, "left_off")   # D.15
        section = self.sections.get("left_off")
        if section is not None and not section.is_open():
            section.set_open(True)
        if section is not None and self.one_way is not None:      # LF.5: Next fixes is over it
            from src.ui import panel_tabs; panel_tabs.scroll_to(self.scroll, section)
        else:
            self.to_top(True)                        # E.4

    def set_chapter(self, chapter, text: str = "") -> None:
        """The chapter everything above “Whole book” is about."""
        self.chapter_text = text or ""
        self._chapter = chapter
        if chapter is None:
            self.chapter_label.setText("")
            return
        number = getattr(chapter, "number", "") or ""
        title = getattr(chapter, "title", "") or ""
        words = len(self.chapter_text.split())
        from src.models.project_kind import say         # F.1: the project's words
        name = " — ".join(p for p in (say(None, f"Chapter {number}") if number else "", title) if p)
        self.chapter_label.setText(f"📖 {html.escape(name or say(None, 'This chapter'))}"
                                   f"<span style='color:{PALETTE['ink_soft']};font-weight:normal;"
                                   f"font-size:10px'> · {words:,} words</span>"
                                   + self._stage_html(chapter))
        self._apply_collapsed()                     # D.7: sections that fit its stage

    # ── The chapter's stage (3.1) ────────────────────────────────────

    def _stage_html(self, chapter) -> str:
        from src.ui.chapter_stage_ui import header_html
        return header_html(self.project, chapter)

    def refresh_stage(self) -> None:
        chapter = getattr(self, "_chapter", None)
        if chapter is not None:
            self.set_chapter(chapter, self.chapter_text)

    def _on_stage_link(self, href: str) -> None:
        from src.ui.chapter_stage_ui import on_header_link
        on_header_link(self, self.project, getattr(self, "_chapter", None), href,
                       self.refresh_stage)

    # ── Where you left off ───────────────────────────────────────────

    def set_left_off(self, brief) -> None:
        items = "".join(f"<li>{html.escape(l)}</li>" for l in brief.lines)
        self.left_off_label.setText(f"<ul style='margin-left:-20px'>{items}</ul>" if items else
                                    _say_kind("<i>First time in this chapter — happy writing.</i>"))
        from src.ui import empty_shut; empty_shut.standing(self.left_off_label, not items)   # E.4b
        self.recap_label.setText("")
        self._apply_collapsed('left_off')                    # E.4b

    def set_recap(self, recap: str) -> None:
        self.recap_label.setText(f"<b>The scene so far:</b> {html.escape(recap)}" if recap else "")
        self._apply_collapsed('left_off')                    # E.4b

    # ── Notes ────────────────────────────────────────────────────────

    ICONS = {"pov": "👁", "tense": "⏱", "beat": "✓", "appearance": "🎨", "voice": "💬",
             "ai": "✨", "canon": "📖", "heard": "👂"}

    def set_notes(self, notes: list, status: str = "") -> None:
        self.notes = list(notes)
        self.notes_list.clear()
        for n in self.notes:
            item = QListWidgetItem(f"{self.ICONS.get(n.kind, '•')} {n.text}")
            item.setToolTip(n.excerpt)
            self.notes_list.addItem(item)
        self.notes_status.setText(status or ("No notes — all clear." if not self.notes else
                                             f"{len(self.notes)} note"
                                             f"{'s' if len(self.notes) != 1 else ''}."))
        self.sections["notes"].set_count(len(self.notes))
        self._update_note_buttons()
        self._apply_collapsed('notes')                    # E.4b
        self.notes_changed.emit()

    def _current_note(self):
        row = self.notes_list.currentRow()
        return self.notes[row] if 0 <= row < len(self.notes) else None

    def _update_note_buttons(self, *_):
        note = self._current_note()
        self.go_btn.setEnabled(note is not None)
        self.fix_note_btn.setEnabled(note is not None)
        self.ask_btn.setEnabled(note is not None)
        self.dismiss_btn.setEnabled(note is not None)
        self.act_btn.setVisible(note is not None and bool(note.action))
        from src.ui import companion_views; companion_views.fit_notes(self)   # D.15: no empty box

    def _go_to_note(self):
        note = self._current_note()
        if note is not None and note.excerpt:
            self.jump_requested.emit(note.excerpt)

    def _fix_note(self):
        note = self._current_note()
        if note is not None:
            self.note_fix_requested.emit(note)

    def _act_on_note(self):
        note = self._current_note()
        if note is not None and note.action:
            self.note_action.emit(note)
            self._remove_current()

    def _dismiss_note(self):
        note = self._current_note()
        if note is not None:
            self.note_dismissed.emit(note)
            self._remove_current()

    def _remove_current(self):
        row = self.notes_list.currentRow()
        if 0 <= row < len(self.notes):
            del self.notes[row]
            self.set_notes(self.notes)

    # ── Reader's eye ─────────────────────────────────────────────────

    def set_reader_busy(self, busy: bool) -> None:
        self.reader_btn.setEnabled(not busy)
        if busy:
            from src.ui import companion_views; companion_views.fit_reader(self, True)   # D.15
            self.reader_view.setHtml("<i>Reading…</i>")
        self._apply_collapsed('reader')                    # E.4b

    def set_reader_report(self, report, error: str = "") -> None:
        self.reader_btn.setEnabled(True)
        from src.ui import companion_views; companion_views.fit_reader(self, True)   # D.15
        from datetime import datetime
        self.reader_report = report
        self.reader_time = datetime.now().isoformat(timespec="seconds") if report else ""
        self.notes_changed.emit()
        if report is None:
            self.reader_view.setHtml(f"<p style='color:{PALETTE['error_ink']}'>{html.escape(error)}</p>")
            self._apply_collapsed("reader")
            return

        def quote(q, note):
            if not q:
                return html.escape(note)
            href = "jump:" + QUrl.toPercentEncoding(q).data().decode()
            return f"<a href='{href}'>“{html.escape(q)}”</a> — {html.escape(note)}"

        parts = []
        if getattr(report, "source", ""):           # P.7: a kept reading, and whose
            parts.append(f"<p style='color:{PALETTE['ink_soft']}'>{html.escape(report.source)}"
                         " · <a href='again:'>Read again</a></p>")
        if getattr(report, "hooks", None):
            parts.append("<b>Where a reader is hooked</b><ul>"
                         + "".join(f"<li>{quote(q, w)}</li>" for q, w in report.hooks) + "</ul>")
        if report.dips:
            parts.append("<b>Where attention dips</b><ul>"
                         + "".join(f"<li>{quote(q, w)}</li>" for q, w in report.dips) + "</ul>")
        if report.questions:
            parts.append("<b>What a reader is wondering</b><ul>"
                         + "".join(f"<li>{html.escape(q)}</li>" for q in report.questions)
                         + "</ul>")
        if report.beats:
            parts.append("<b>Emotional beats</b><ul>"
                         + "".join(f"<li>{quote(q, w)}</li>" for q, w in report.beats) + "</ul>")
        if report.overall:
            parts.append(f"<p><i>{html.escape(report.overall)}</i></p>")
        self.reader_view.setHtml("".join(parts) or "<i>Nothing to report.</i>")
        self._apply_collapsed('reader')                    # E.4b

    def _reader_link(self, url: QUrl) -> None:
        s = url.toString()
        if s.startswith("jump:"):
            self.jump_requested.emit(QUrl.fromPercentEncoding(s[5:].encode()))
        elif s.startswith("again:"):
            self.reader_again_requested.emit()

    # ── Story memory ─────────────────────────────────────────────────

    def set_project(self, project) -> None:
        self.project = project
        self._apply_collapsed()
        self.refresh_memory()
        self.refresh_style_sheet()
        self.refresh_stage()

    # ── Overly descriptive ─────────────────────────────────────────

    def set_overdescribed(self, flags, status: str = "", busy: bool = False) -> None:
        from src.ui import first_check; first_check.look_now(self)
        self.over_btn.setEnabled(not busy)
        if busy:
            self.over_status.setText(status or "Checking…")
            return
        self.flags = list(flags or [])
        self.over_list.clear()
        for f in self.flags:
            cues = ", ".join(c.phrase.strip() for c in f.cues[:2])
            mark = "✨ " if f.source in ("ai", "both") else ""
            item = QListWidgetItem(f"{mark}{_short_text(f.text, 90)}"
                                   + (f"\n   ({cues})" if cues else ""))
            item.setToolTip(f.reason or f.text)
            self.over_list.addItem(item)
        self.sections["overdescribed"].set_count(len(self.flags))
        self.expand_btn.setEnabled(bool(self.flags))
        self.over_status.setText(status or ("Nothing reads as overly descriptive." if not
                                            self.flags else ""))
        self._apply_collapsed('overdescribed')                    # E.4b

    look_waiting = None             # the chapter's first look, until it has run (SP.5)

    @property
    def flags(self) -> list:
        from src.ui import first_check; first_check.look_now(self)
        return self._flags

    @flags.setter
    def flags(self, found: list) -> None:
        self._flags = found

    def _current_flag(self):
        row = self.over_list.currentRow()
        if not (0 <= row < len(self.flags)):
            row = 0 if self.flags else -1
        return self.flags[row] if row >= 0 else None

    def _expand_flag(self) -> None:
        flag = self._current_flag()
        if flag is not None:
            self.expand_requested.emit(flag)

    def _go_to_flag(self) -> None:
        flag = self._current_flag()
        if flag is not None:
            self.jump_requested.emit(flag.text)

    def _ask_note(self):
        note = self._current_note()
        if note is not None:
            self.ask_requested.emit(note)

    # ── Style sheet ─────────────────────────────────────────────────

    def refresh_style_sheet(self, message: str = "") -> None:
        if message:
            self.style_status.setText(message)
        self.sheet_list.clear()
        rules = list(getattr(self.project, "style_sheet", None) or [])
        rules.sort(key=lambda r: r.status != "suggested")
        self._rule_ids = []
        for r in rules:
            label = ("💡 suggested: " if r.status == "suggested" else "") + r.text
            item = QListWidgetItem(label)
            if r.status == "suggested":
                item.setForeground(_tq('list-amber'))
            self.sheet_list.addItem(item)
            self._rule_ids.append(r.id)
        self._apply_collapsed('style_sheet')                    # E.4b

    def _current_rule(self):
        row = self.sheet_list.currentRow()
        ids = getattr(self, "_rule_ids", [])
        if self.project is None or not (0 <= row < len(ids)):
            return None
        return next((r for r in self.project.style_sheet if r.id == ids[row]), None)

    def _sheet_changed(self):
        self.refresh_style_sheet()
        self.style_sheet_changed.emit()

    def _add_rule(self):
        from src.ai import style_sheet as ss
        text = self.sheet_edit.text().strip()
        if text and self.project is not None:
            rule = ss.add(self.project, text)
            self.sheet_edit.clear()
            self.style_status.setText(f"Added: {rule.text}" if rule else "Already there.")
            self._sheet_changed()

    def _accept_rule(self):
        r = self._current_rule()
        if r is not None:
            r.status = "active"
            self._sheet_changed()

    def _delete_rule(self):
        from src.ai import style_sheet as ss
        r = self._current_rule()
        if r is not None and confirm_delete(self, "style-sheet rule", r.text):   # D.14
            ss.remove(self.project, r.id)
            from src.ai.intentional import rule_removed
            if rule_removed(self.project, r.id):       # 4.1: flagged again
                self.style_status.setText("Deleted; it will be flagged again.")
            self._sheet_changed()

    def _reword_rule(self):
        """Double-click: reword a rule (4.1)."""
        from PyQt6.QtWidgets import QInputDialog
        from src.ai.intentional import reword
        r = self._current_rule()
        if r is None:
            return
        text, ok = QInputDialog.getText(self, "Reword this rule", "Your style sheet says:",
                                        text=r.text)
        if ok and reword(self.project, r.id, text) is not None:
            self._sheet_changed()

    def refresh_memory(self) -> None:
        self.memory_list.clear()
        entries = list(getattr(self.project, "story_memory", None) or [])
        here = self._memory_in_chapter(entries)
        entries.sort(key=lambda e: (e.status != "suggested", e.id not in here, not e.pinned))
        self._memory_ids = []
        for e in entries:
            mark = "📌 " if e.pinned else ("💡 suggested: " if e.status == "suggested" else "")
            item = QListWidgetItem(mark + e.text + (" · this chapter" if e.id in here else ""))
            if e.status == "suggested":
                item.setForeground(_tq('list-amber'))
            self.memory_list.addItem(item)
            self._memory_ids.append(e.id)
        self._apply_collapsed('memory')                    # E.4b

    def _memory_in_chapter(self, entries) -> set:
        """Entries that share a name or two words with this chapter."""
        if not self.chapter_text.strip():
            return set()
        from src.ai.story_memory import _words
        words = _words(self.chapter_text)
        names = {w.lower() for c in getattr(self.project, "characters", None) or []
                 for w in (c.name or "").split() if len(w) > 2}
        out = set()
        for e in entries:
            shared = _words(e.text) & words
            if len(shared) >= 2 or shared & names:
                out.add(e.id)
        return out

    def _current_memory(self):
        row = self.memory_list.currentRow()
        ids = getattr(self, "_memory_ids", [])
        if not (0 <= row < len(ids)) or self.project is None:
            return None
        return next((e for e in self.project.story_memory if e.id == ids[row]), None)

    def _changed(self):
        self.refresh_memory()
        self.memory_changed.emit()

    def _add_memory(self):
        from src.ai import story_memory
        text = self.memory_edit.text().strip()
        if text and self.project is not None and story_memory.add(self.project, text):
            self.memory_edit.clear()
            self._changed()

    def _toggle_pin(self):
        e = self._current_memory()
        if e is not None:
            e.pinned = not e.pinned
            e.status = "active"
            self._changed()

    def _accept_memory(self):
        e = self._current_memory()
        if e is not None:
            e.status = "active"
            self._changed()

    def _delete_memory(self):
        from src.ai import story_memory
        e = self._current_memory()
        if e is not None and confirm_delete(self, "story memory", e.text):   # D.14
            story_memory.remove(self.project, e.id)
            self._changed()


def _short_text(text: str, n: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1] + "…"


# ── Banner + controller (wired into ChapterEditor) ───────────────────

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtWidgets import QFrame, QToolButton


def close_button(tooltip: str, color: str = PALETTE["ink_soft"], hover: str = PALETTE["surface_hover"],
                 label: str = "✕") -> QToolButton:
    """A small, always-visible ✕. A QToolButton, so the app-wide
    QPushButton style (padding, blue fill) can't squeeze the glyph out."""
    btn = QToolButton()
    btn.setText(label)
    btn.setToolTip(tooltip)
    btn.setAutoRaise(True)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(f"QToolButton {{ border: none; background: transparent; color: {color};"
                      f" font-size: 12px; font-weight: bold; padding: 0 4px; }}"
                      f"QToolButton:hover {{ background: {hover}; border-radius: 3px; }}")
    if label == "✕":
        btn.ensurePolished()                     # D.13c: never narrower than its ✕ needs
        btn.setFixedSize(max(22, btn.minimumSizeHint().width()), 22)
    else:
        btn.setFixedHeight(22)
    return btn


class CompanionBanner(QFrame):
    """One line above the chapter: where you left off."""
    open_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"CompanionBanner {{ background: {PALETTE['primary_tint']};"
                           f" border: 1px solid {PALETTE['primary_border']}; border-radius: 4px; }}")
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 3, 4, 3)
        # D.13c: shortened with "…" only when there is no room; the hover
        # text then starts with the whole line.
        from src.ui.ui_kit import ElidedLabel
        self.label = ElidedLabel("", least_chars=8, text_in_tip=True)
        self.label.setStyleSheet(text_style("primary_ink", 11))
        self.label.setWordWrap(False)
        row.addWidget(self.label, 1)
        self.details_btn = QPushButton("Details")
        self.details_btn.setToolTip("Show or hide Feedback, in the side panel")
        self.details_btn.setStyleSheet(plain_look(size=10, pad="1px 8px") + "QPushButton { min-height: 18px; }")
        self.details_btn.clicked.connect(self.open_requested.emit)
        row.addWidget(self.details_btn)
        self.close_btn = close_button("Hide this line (it comes back next time you open "
                                      "the chapter)", PALETTE["primary_ink"], PALETTE["primary_border"])
        self.close_btn.clicked.connect(self.hide)
        row.addWidget(self.close_btn)
        self.hide()

    def set_details_open(self, is_open: bool) -> None:
        self.details_btn.setText("Hide details" if is_open else "Details")

    def show_text(self, text: str, tooltip: str = "") -> None:
        self.label.setText(text)
        self.setToolTip(tooltip)
        self.label.setToolTip(tooltip or text)       # whole line first when it is cut (D.13c)
        self.setVisible(bool(text))


def _companion_ai_enabled() -> bool:
    try:
        from src.config.creativeos_config import get_creativeos_config
        return bool(get_creativeos_config().get("companion_ai", True))
    except Exception:
        return True


def _daily_goal() -> int:
    try:
        from src.config.creativeos_config import get_creativeos_config
        return int(get_creativeos_config().get("daily_word_goal", 0) or 0)
    except Exception:
        return 0


class CompanionController(QObject):
    """Runs the companion for one ChapterEditor."""

    NOTES_DELAY_MS = 4000
    MAX_PARAGRAPHS_PER_REVIEW = 4

    def __init__(self, chapter_editor):
        super().__init__(chapter_editor)
        self.ce = chapter_editor
        self.panel = CompanionPanel()
        chapter_editor.right_panel.addTab(self.panel, "Companion")
        self.banner = chapter_editor.companion_banner
        self.banner.open_requested.connect(self.open_panel)
        self.panel.jump_requested.connect(self.jump_to)
        self.panel.note_action.connect(self._on_note_action)
        self.panel.note_dismissed.connect(self._on_note_dismissed)
        self.panel.reader_pass_requested.connect(self.run_reader_pass)
        self.panel.reader_again_requested.connect(lambda: self.run_reader_pass(again=True))
        self.panel.ask_requested.connect(self.ask_about_note)
        self.panel.note_fix_requested.connect(self.suggest_note_fix)
        self.panel.overdescribed_requested.connect(self.check_overdescribed)
        self.panel.expand_requested.connect(self.expand_flag)
        self.panel.style_sheet_changed.connect(self._style_sheet_edited)
        chapter_editor.editor.style_sheet_changed.connect(self._style_sheet_learned)
        self.panel.memory_changed.connect(chapter_editor.content_changed.emit)
        from src.ui.next_fixes import Queue; self.queue = Queue(self)   # 3.2
        from src.ui.habit_tracker import HabitTracker; self.habit = HabitTracker(self)   # H.1
        self.panel.habit_changed.connect(self.refresh_left_off)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.NOTES_DELAY_MS)
        self._timer.timeout.connect(self.scan_paragraphs)
        chapter_editor.editor.textChanged.connect(self._timer.start)
        self._seen = {}               # paragraph index → hash already checked
        self._notes = {}              # paragraph text hash → [Note]
        self._words_at_open = 0
        self._voice = None
        self._profiles = None
        self._no_model = False

    @property
    def project(self):
        return getattr(self.ce, "project", None)

    @property
    def chapter(self):
        return getattr(self.ce, "chapter", None)

    def _word_count(self) -> int:
        return len(self.ce.editor.toPlainText().split())

    # ── chapter open / save ──────────────────────────────────────────

    def chapter_loaded(self) -> None:
        from src.ai import companion
        from src.data import companion_state as cs
        text = self.ce.editor.toPlainText()
        self._words_at_open = len(text.split())
        self._seen = {i: hash(p) for i, p in enumerate(text.split("\n"))}
        self._notes = {}
        self._voice = self._profiles = None
        if self.panel.one_way is not None:
            self.panel.one_way.fresh()            # LF.5: what was asked was of the other chapter
        self.panel.set_chapter(self.chapter, text)
        self.panel.set_project(self.project)
        self.panel.set_notes([], "Notes appear here when you finish a paragraph.")
        self.queue.chapter_loaded()               # the next-fix queue (3.2)
        from src.ui import heard_notes; heard_notes.chapter_loaded(self)   # marks (6.2)
        from src.ui import first_check; first_check.look_later(                # SP.5
            self.panel, self.ce.editor, lambda: self._quick_overdescribed(text))
        from src.ui import tests_cards; tests_cards.chapter_loaded(self.ce)   # C.1: kept readings
        from src.ui import review_cards; review_cards.chapter_loaded(self.ce)   # D.19: Review's cards
        if self.project is None or self.chapter is None:
            return
        before = cs.mark_opened(self.project, self.chapter.id)
        self._left_off_args = (text, before)
        self.refresh_left_off(keep_recap=False)
        self.habit.chapter_loaded(text)               # the writing habit (H.1)
        self._start_recap(text, before.get("stopped_at", ""))

    def refresh_left_off(self, keep_recap: bool = True) -> None:
        """Where you left off, with the writing habit's line once a goal is set."""
        from src.ai import companion
        from src.data import companion_state as cs
        from src.ui import habit_view
        args = getattr(self, "_left_off_args", None)
        if args is None or self.project is None or self.chapter is None:
            return
        habit = habit_view.progress()
        brief = companion.left_off(self.project, self.chapter, args[0], args[1],
                                   cs.words_today(self.project), _daily_goal(), habit=habit)
        recap = self.panel.recap_label.text()
        self.panel.set_left_off(brief)
        if keep_recap:
            self.panel.recap_label.setText(recap)         # a refresh keeps the scene so far
        self.panel.habit_link.refresh()
        from src.ui import series_carry_ui; series_carry_ui.show(self.panel, self.project, self.chapter)  # G.16
        from src.ui import callbacks_ui; callbacks_ui.show(self.panel, self.project, self.chapter, self.ce)  # G.18
        self.panel._apply_collapsed("left_off")           # E.4b
        if not keep_recap or not self.banner.isHidden():  # a line the writer closed stays closed
            self.banner.show_text(brief.headline, "\n".join(brief.lines))

    def chapter_saved(self) -> None:
        from src.data import companion_state as cs
        if self.project is None or self.chapter is None:
            return
        cursor = self.ce.editor.textCursor()
        block = cursor.block().text().strip()
        import re
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", block) if s.strip()]
        cs.record_session(self.project, self.chapter.id, self._words_at_open,
                          self._word_count(), sentences[-1] if sentences else block)
        try:
            self.habit.chapter_saved(self.ce.editor.toPlainText())     # H.1
        except Exception as e:                                         # noqa: BLE001
            print(f"[habit] {e}")

    def open_panel(self) -> None:
        """Companion (Details until D.15): show the Companion tab, or hide the panel if it's showing.
        D.13c: the whole panel, on "Where you left off", open and in view
        (a closed section showed as its one header row)."""
        from src.ui import panel_tabs
        if self.ce.side_panel_open() and panel_tabs.in_front(self.ce, self.panel):   # E.4
            self.ce._hide_right_panel()
        else:
            self.ce._show_right_panel(self.panel)
            self.panel.show_left_off()

    # ── model helpers ────────────────────────────────────────────────

    def _llm(self):
        if self._no_model or not _companion_ai_enabled():
            return None
        from src.ai import word_suggest
        llm = word_suggest.get_llm()
        if llm is None:
            self._no_model = True
        return llm

    def _start_recap(self, text: str, stopped_at: str) -> None:
        from src.ai import companion, scene_brief
        before = companion.recap_text_before(text, stopped_at)
        if len(before.split()) < scene_brief._MIN_LEAD_UP_WORDS or not _companion_ai_enabled():
            return
        cached = scene_brief.cached_moment(self.chapter, before)
        if cached:
            self.panel.set_recap(cached)
            return
        chapter = self.chapter
        names = [c.name for c in getattr(self.project, "characters", None) or []]

        def work():
            llm = self._llm()
            return scene_brief.moment_summary(llm, chapter, before, names) if llm else ""

        run_background(work, lambda recap, _e: self.panel.set_recap(recap or ""))

    # ── margin notes ─────────────────────────────────────────────────

    def scan_paragraphs(self) -> None:
        """Check paragraphs the writer has finished since the last scan."""
        from src.ai import companion
        from src.data import companion_state as cs
        if self.project is None or self.chapter is None:
            return
        text = self.ce.editor.toPlainText()
        self.panel.set_chapter(self.chapter, text)
        paragraphs = text.split("\n")
        current = self.ce.editor.textCursor().blockNumber()
        changed = [i for i, p in enumerate(paragraphs)
                   if p.strip() and i != current and self._seen.get(i) != hash(p)]
        for i in changed:
            self._seen[i] = hash(paragraphs[i])
        if not changed:
            return
        if self._voice is None:
            from src.ai.writer_voice import project_voice
            self._voice = project_voice(self.project, self.chapter, text)
        if self._profiles is None:
            from src.ai.dialogue_craft import speech_profiles
            self._profiles = speech_profiles(self.project)
        quick = companion.paragraph_notes(self.project, self.chapter, paragraphs, changed,
                                          self._voice, self._profiles)
        hidden = cs.dismissed(self.project)
        quick = [n for n in quick if n.key not in hidden]
        for i in changed:
            self._notes[hash(paragraphs[i])] = [n for n in quick if n.paragraph == i]
        self._show_notes()
        review = changed[-self.MAX_PARAGRAPHS_PER_REVIEW:]
        if not _companion_ai_enabled() or self._no_model:
            return
        project, chapter = self.project, self.chapter
        paras = {i: paragraphs[i] for i in review if len(paragraphs[i].split()) >= 12}
        if not paras:
            return
        candidates = [n for n in quick if n.paragraph in paras]
        context = companion.judge_context(project, chapter, " ".join(paras.values()))

        def work():
            llm = self._llm()
            return companion.judge_notes(llm, paras, candidates, context) if llm else None

        def done(notes, _error):
            if notes is None:
                return
            keep = [n for n in notes if n.key not in cs.dismissed(project)]
            for i, p in paras.items():
                self._notes[hash(p)] = [n for n in keep if n.paragraph == i]
            self._show_notes()

        self.panel.notes_status.setText("Checking…")
        run_background(work, done)

    def _show_notes(self) -> None:
        paragraphs = self.ce.editor.toPlainText().split("\n")
        index = {hash(p): i for i, p in enumerate(paragraphs)}
        notes = []
        for h, found in self._notes.items():
            if h in index:
                for n in found:
                    n.paragraph = index[h]
                    notes.append(n)
        from src.ui import heard_notes; notes += heard_notes.notes(self)   # marks (6.2)
        notes.sort(key=lambda n: n.paragraph)
        self.panel.set_notes(notes)
        from src.ui import panel_tabs; panel_tabs.count(self.ce, self.panel, len(notes))   # E.4: Feedback (2)

    def _on_note_dismissed(self, note) -> None:
        from src.data import companion_state as cs
        from src.ui import heard_notes
        if heard_notes.note_cleared(self, note):          # a mark: cleared, not hidden (6.2)
            return
        if self.project is not None:
            cs.dismiss(self.project, note.key)
        for found in self._notes.values():
            if note in found:
                found.remove(note)
        self._show_notes()

    def _on_note_action(self, note) -> None:
        action = note.action or {}
        if action.get("type") == "mark_beat":
            self.mark_beat_done(action.get("event_id", ""))
        for found in self._notes.values():
            if note in found:
                found.remove(note)
        self._show_notes()

    def mark_beat_done(self, event_id: str) -> None:
        for e in getattr(getattr(self.chapter, "planning", None), "events", None) or []:
            if e.id == event_id:
                e.completed = True
        try:
            data = self.ce.planner_widget.get_planning_data()
            for e in data.get("events", []):
                if e.get("id") == event_id:
                    e["completed"] = True
            self.ce.planner_widget.set_planning_data(data)
            from src.ui import planner_outline; planner_outline.push(self.ce.planner_widget)   # D.17
        except Exception as e:
            print(f"[companion] could not update the planner: {e}")
        self.ce.content_changed.emit()

    def jump_to(self, excerpt: str) -> None:
        from PyQt6.QtGui import QTextCursor, QTextDocument
        editor = self.ce.editor
        found = editor.document().find(excerpt.strip()[:80], 0)
        if found.isNull():
            return
        editor.setTextCursor(found)
        editor.ensureCursorVisible()
        editor.setFocus()

    # ── reader's eye ─────────────────────────────────────────────────

    def run_reader_pass(self, again: bool = False) -> None:
        """Reader's eye. P.7: a reading kept for the chapter's words as they
        are now (by the book's job or an earlier press) is shown, not asked
        again (rule L5), in every tier; Read again asks. A new reading is
        kept for the scorecard and the letter."""
        from src.ai import companion, reader_eye
        if self.chapter is None:
            return
        text = self.ce.editor.toPlainText()
        project, chapter = self.project, self.chapter
        self.panel.set_reader_busy(True)

        def work():
            kept = None if project is None else reader_eye.current(project, chapter.id, text)
            if kept is not None and not again:
                return reader_eye.to_report(kept, earlier=True)
            llm = self._llm()
            if llm is None:
                if kept is not None:
                    return reader_eye.to_report(kept, earlier=True)
                return companion.reader_pass_quick(project, chapter, text)
            entry = reader_eye.read_chapter(llm, project, chapter, text)
            if project is not None:
                reader_eye.keep(project, chapter.id, entry)
            return reader_eye.to_report(entry)

        run_background(work, lambda report, error: self.panel.set_reader_report(
            report, error or "Couldn't read the chapter."))

    # ── Today's three fixes, 💬 Ask from a note, style sheet ────────────

    def _voice_for(self, text: str):
        if self._voice is None and self.project is not None:
            from src.ai.writer_voice import project_voice
            self._voice = project_voice(self.project, self.chapter, text)
        return self._voice

    def _taste(self, text: str) -> str:
        """Rewrites the writer rated in Suggestions and Rephrase."""
        try:
            from src.ai.rewrite_quality import examples_prompt
            path = str(getattr(self.project, "project_path", "") or "")
            return examples_prompt(text[:2000], path)
        except Exception:
            return ""

    THREE = "The three that matter most"

    def find_three_fixes(self) -> None:
        """The three fixes that matter most, shown on the next-fix card
        (D.6; they had their own list before): the model (local, server or
        cloud) picks them with the writer's taste and voice, and the card
        writes rewrites in the writer's voice for each as it shows it;
        without one, the heaviest flags with the editor's own fixes."""
        from src.ai import companion, overdescription as od
        hl = self.ce.editor.writing_highlighter
        if hl.phase == "drafting":
            self.ce.editor._apply_phase("revising")       # asking for fixes = revising
        else:
            hl.rehighlight()
        text = self.ce.editor.toPlainText()
        flags = self.panel.flags or od.scan(text)
        candidates = companion.fix_candidates(hl, self.ce.editor.document(), self.panel.notes,
                                              flags, text)
        if not candidates:
            self.queue.show_fixes([], self.THREE)
            return
        project, chapter = self.project, self.chapter
        context = companion.judge_context(project, chapter, text[:4000]) \
            if project is not None else ""
        voice = self._voice_for(text)
        if voice is not None and hasattr(voice, "to_critique_prompt"):
            context = (context + "\n\n" + voice.to_critique_prompt()).strip()
        taste = self._taste(text)
        self.queue.card.show_busy("Picking the three fixes that matter most…")

        def work():
            llm = self._llm()
            if llm is None:
                return companion.three_fixes_quick(candidates), False
            return companion.three_fixes(llm, candidates, context, taste), True

        def done(result, error):
            if not result:
                self.queue.card.show_empty(error or "The pick didn't finish.")
                return
            fixes, used_model = result
            self.queue.show_fixes(fixes, self.THREE if used_model else
                                  self.THREE + " (quick picks, no AI: set up a model for "
                                               "suggested rewrites)")

        run_background(work, done)

    def _span_for(self, paragraph: int, excerpt: str, sentence: str = ""):
        from src.ai import companion
        return companion.locate_sentence(self.ce.editor.toPlainText(), paragraph, excerpt,
                                         sentence)

    def accept_fix(self, fix, replacement: str) -> None:
        """Kept for callers: the card's Accept, for a fix it is showing."""
        self.queue.accept(fix, replacement)

    def apply_fix(self, fix, replacement: str):
        """Put ``replacement`` in place of the fix's sentence, if it is still
        where it was. None when done; else why not ("" when the editor
        refused and said so itself). Shared by the fixes and the queue."""
        span = self._span_for(fix.paragraph, fix.excerpt, fix.sentence)
        if span is None:
            return "That sentence has changed — find the fixes again."
        text = self.ce.editor.toPlainText()
        original = text[span[0]:span[1]]
        if " ".join(original.split()) == " ".join(replacement.split()):
            return "No change — ✎ edit the sentence or pick a suggestion first."
        if not self.ce._replace_span(text, span[0], span[1], replacement, "Companion"):
            return ""
        from src.ai.rewrite_quality import log_rated_rewrite
        log_rated_rewrite(original, replacement, "good", accepted=True,
                          project_path=str(getattr(self.project, "project_path", "") or ""),
                          style="fix")
        return None

    def more_fix_options(self, fix) -> None:
        span = self._span_for(fix.paragraph, fix.excerpt, fix.sentence)
        if span is None:
            self.queue.card.status.setText("That sentence has changed — "
                                           "<a href='find'>Check again</a>")
            return
        if self.ce.suggest_for_span(span[0], span[1], focus=fix.text):
            self.queue.done_with(fix, "Fixed with Suggestions.")

    def suggest_note_fix(self, note) -> None:
        span = self._span_for(note.paragraph, note.excerpt)
        if span is None:
            self.panel.notes_status.setText("That text has changed since the note.")
            return
        if self.ce.suggest_for_span(span[0], span[1],
                                    focus=getattr(note, "focus", "") or note.text):
            self._on_note_dismissed(note)

    # ── overly descriptive ───────────────────────────────────────────

    def _quick_overdescribed(self, text: str) -> None:
        from src.ai import overdescription as od
        review = od.review_chapter(text, None)
        self.panel.set_overdescribed(
            review.flags, "Word scan (no AI)." + (" Check this chapter to have the model "
                                                  "judge them and look for subtler ones."
                                                  if _companion_ai_enabled() else "")
            if review.flags else "")

    def check_overdescribed(self) -> None:
        from src.ai import overdescription as od
        text = self.ce.editor.toPlainText()
        voice = self._voice_for(text)
        self.panel.set_overdescribed([], "Checking…", busy=True)

        def work():
            llm = self._llm()
            return od.review_chapter(text, llm, voice)

        def done(review, error):
            if review is None:
                self.panel.set_overdescribed([], error or "Couldn't check the chapter.")
                return
            note = ("Judged by the AI" + (f"; {len(review.cleared)} word-scan hits were fine."
                                         if review.cleared else ".")) if review.used_ai else \
                "Word scan (no AI) — set up a local, server or cloud model for judgement."
            if getattr(review, "note", ""):
                note = f"{note} {review.note}"
            self.panel.set_overdescribed(review.flags, note if review.flags or review.used_ai
                                         else "")

        run_background(work, done)

    def expand_flag(self, flag) -> None:
        text = self.ce.editor.toPlainText()
        hits = [m.start() for m in re.finditer(re.escape(flag.text), text)] if flag.text else []
        if not hits:
            self.panel.over_status.setText("That statement has changed — check again.")
            return
        start = min(hits, key=lambda i: abs(i - flag.start))
        if self.ce.expand_statement(start, start + len(flag.text)):
            self.panel.set_overdescribed([f for f in self.panel.flags if f is not flag],
                                         "Expanded.")

    def ask_about_note(self, note) -> None:
        text = self.ce.editor.toPlainText()
        paragraphs = text.split("\n")
        i = note.paragraph if 0 <= note.paragraph < len(paragraphs) else 0
        paragraph = paragraphs[i] if paragraphs else ""
        block = self.ce.editor.document().findBlockByNumber(i)
        at = max(0, paragraph.find(note.excerpt[:40])) if note.excerpt else 0
        self.ce.editor.open_ask_dialog(paragraph, block.position(), at,
                                       at + max(1, len(note.excerpt or "")), "note",
                                       note.excerpt or paragraph[:40], note.text)

    def _style_sheet_edited(self) -> None:
        self.ce.editor.refresh_style_sheet()
        self.ce.content_changed.emit()

    def _style_sheet_learned(self, message: str) -> None:
        self.panel.refresh_style_sheet(message)
        self.ce.content_changed.emit()


def _say_kind(text: str) -> str:
    """The open project's words (F.15); a Novel's text is unchanged."""
    from src.models.project_kind import say
    return say(None, text)
