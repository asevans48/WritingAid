"""The scorecard: the Critique tab's front page (piece 2.1).

**Path to publish** for one manuscript at a time: chapters down the side,
checks across the top grouped by stage, each cell coloured by its status and
showing a count, and one figure for the book, "ready for readers". It reads
``readiness.book_report`` (1.2b) in the background and shows scan results.

The detailed critique is unchanged and one click away: its set-up (scope,
reports, writing context) folds into one "Detailed critique" section under
the scorecard, which remembers whether it is open; Run Critique, the
results, rating, saving, loading and exporting stay where they were.
Double-clicking a chapter's row prepares a detailed critique of that
chapter.

``install_scorecard`` does the wiring, so the Critique tab's own file only
gains the lines that call it.
"""

from __future__ import annotations

import textwrap
from typing import Any, Dict, List, Optional, Set

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QProgressBar, QSizePolicy,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from src.models.project_kind import say as _say_kind
from src.ui import revise_look  # N.8: Revise in Nocturne
from src.ui import scorecard_visit
from src.ui.soon import soon
from src.ui.kind_words import app_text  # F.15: long labels in the kind's words
from src.ui.ui_kit import (
    PALETTE, STAGE_COLOURS, CollapsibleSection, FlowLayout, empty_state, plain, primary_button,
    relayout, size_class, stack_when_narrow,
)
from src.ui.seen import word_ink

HONEST_LINE = ("This covers the mechanics an edit would fix. It cannot tell you whether the "
               "story works, or whether an agent or publisher will take it: that turns on "
               "taste, comparable books and the market.")
SETUP_TITLE = "Detailed critique: scope, reports and writing context"
SETUP_KEY = "critique/setup_open"

STATUS_COLOURS = {
    "ready": PALETTE["success"],
    "needs_work": PALETTE["warning"],
    "problem": PALETTE["error"],
    "needs_model": PALETTE["border_strong"],
    "could_not_check": PALETTE["border_strong"],
    "info": PALETTE["info"],
}
LEGEND = (("ready", "Ready"), ("needs_work", "Needs work"), ("problem", "Problem"),
          ("needs_model", "Needs a model (not counted)"),
          ("could_not_check", "Could not check (not counted)"))
_WORST = ("problem", "needs_work", "could_not_check", "needs_model", "ready", "info")


def tint(colour: str, amount: float = 0.72) -> QColor:
    """``colour`` mixed with white (cell backgrounds stay readable)."""
    c = QColor(colour)
    return QColor(round(c.red() + (255 - c.red()) * amount),
                  round(c.green() + (255 - c.green()) * amount),
                  round(c.blue() + (255 - c.blue()) * amount))


class ScorecardWidget(QWidget):
    chapter_chosen = pyqtSignal(object, str)      # scope, chapter id (double-click)
    chapter_selected = pyqtSignal(object, str)    # scope, chapter id (click)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Any = None
        self.report = None                         # the BookReport shown
        self._reports: Dict[str, Any] = {}         # scope key → BookReport
        self._task = None
        self._live_source = None                   # the manuscript editor
        self._expanded: Set[str] = set()           # stages flipped from their default
        self._narrow = False
        self._stale = True
        self._selected: Optional[str] = None       # chapter id whose issues are shown
        self._selected_checks: Optional[List[str]] = None   # None: every check
        self._column_checks: List[List[str]] = []  # check names under each column
        self._drawn = None                         # what the grid was drawn from (SP.7)
        self._marked = None                        # the row marked as chosen; None: none is yet
        self._row_heights: List[int] = []          # each row's as the grid was drawn (SP.7)
        self._fitting_kept = False                 # they are used: the grid was not drawn again
        self._measured: Optional[Dict[int, List[int]]] = None   # column width → row heights, while filling (SP.10)
        self._followed: Optional[str] = None       # the chapter last followed from Write
        self.llm_factory = None                    # () → the analysis model, or None (2.3)
        self.model_size = None                     # () → (prompt size, where), unbuilt (L.3)
        self.model_where = None                    # () → (where, name), unbuilt (L.6)
        self.llm_maker = None                      # () → a builder of the model, made on the GUI thread (8.1b)
        self.jobs = None                           # the app's job runner (8.1b; job_queue), or None
        self._model_run = False
        self._visit_asked = False                  # a check is wanted for this visit (scorecard_visit)
        from PyQt6.QtCore import QTimer
        self._bg_timer = QTimer(self)              # judge changed chapters while writing (2.3)
        self._bg_timer.setInterval(5 * 60 * 1000)
        self._bg_timer.timeout.connect(self._background_tick)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)

        top = QHBoxLayout()
        title = QLabel("Path to publish")
        title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {PALETTE['ink']};")
        top.addWidget(title)
        self.manuscript_combo = QComboBox()
        self.manuscript_combo.setToolTip("The main manuscript or a subproject: each has its own "
                                         "scorecard and its own figure.")
        self.manuscript_combo.currentIndexChanged.connect(self._on_manuscript)
        # U.3a: a long manuscript or novella name is cut short, not the window widened
        self.manuscript_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.manuscript_combo.setMinimumContentsLength(14)
        top.addWidget(self.manuscript_combo)
        top.addStretch()
        # Judging with the model is the writer's choice (2.3): a link beside the
        # button, shown when a model is set up and the book isn't fully judged.
        self.model_link = QLabel("<a href='model'>Check the book with the model…</a>")
        self.model_link.setTextFormat(Qt.TextFormat.RichText)
        app_text(self.model_link)                  # F.15: the kind's words
        self.model_link.setWordWrap(True)          # U.3a: wraps in a narrow window
        self.model_link.setToolTip("Have the model judge every flag, chapter by chapter, in the "
                                   "background. You'll see an estimate first.")
        self.model_link.linkActivated.connect(self._on_note_link)
        self.model_link.setVisible(False)
        top.addWidget(self.model_link)
        self.check_btn = plain(primary_button("Check readiness"), size=13, pad="6px 14px", bold=True)
        self.check_btn.setDefault(False)          # Run Critique is the main one (writer, D.8)
        self.check_btn.setToolTip(_say("Check every chapter of this manuscript. Chapters you "
                                       "haven't changed since the last check are not checked "
                                       "again."))
        self.check_btn.clicked.connect(self._on_check_clicked)
        top.addWidget(self.check_btn)
        outer.addLayout(top)

        # Progress while the model judges the book (2.3): hidden otherwise.
        self.progress_row = QWidget()
        prow = QHBoxLayout(self.progress_row)
        prow.setContentsMargins(0, 0, 0, 0)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        prow.addWidget(self.progress_bar, 2)
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet(f"color: {PALETTE['ink_soft']};")
        self.progress_label.setWordWrap(True)      # a paused job's reason wraps (8.1b)
        prow.addWidget(self.progress_label, 3)
        # 8.1b: Cancel ends a paused or waiting job (every chapter judged is kept).
        self.job_cancel = QLabel("<a href='cancel'>Cancel</a>")
        self.job_cancel.setTextFormat(Qt.TextFormat.RichText)
        self.job_cancel.setToolTip("Cancel: end this book check. Every chapter judged so far is "
                                   "kept; starting the check again carries on from there.")
        self.job_cancel.linkActivated.connect(lambda _h: self.jobs and self.jobs.cancel())
        self.job_cancel.setVisible(False)
        prow.addWidget(self.job_cancel)
        self.progress_row.setVisible(False)
        outer.addWidget(self.progress_row)

        figure_row = QHBoxLayout()
        self.figure_label = QLabel("—")            # the verdict (a finish line, not a score)
        self.figure_label.setTextFormat(Qt.TextFormat.RichText)
        self.figure_label.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {PALETTE['ink']};")
        figure_row.addWidget(self.figure_label)
        words = QVBoxLayout()
        words.setSpacing(0)
        self.figure_caption = QLabel("")           # what stands between the book and the line
        self.figure_caption.setWordWrap(True)
        self.figure_caption.setStyleSheet(f"font-weight: bold; color: {PALETTE['ink_soft']};")
        words.addWidget(self.figure_caption)
        honest = app_text(QLabel(HONEST_LINE))     # F.15: the kind's words
        honest.setWordWrap(True)
        honest.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
        words.addWidget(honest)
        figure_row.addLayout(words, 1)
        self.trend_label = QLabel("")             # change since the last check, and a trend (2.4)
        self.trend_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 12px;")
        figure_row.addWidget(self.trend_label)
        outer.addLayout(figure_row)
        # U.3b: in a narrow window the words go under the verdict, not beside it
        stack_when_narrow(figure_row, self, lambda: self.figure_label.sizeHint().width() + 360)

        self.note_label = QLabel("")
        self.note_label.setTextFormat(Qt.TextFormat.RichText)
        self.note_label.linkActivated.connect(self._on_note_link)
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
        outer.addWidget(self.note_label)

        self.ribbon = QLabel("")
        self.ribbon.setTextFormat(Qt.TextFormat.RichText)
        self.ribbon.setWordWrap(True)
        self.ribbon.linkActivated.connect(self._toggle_stage)
        outer.addWidget(self.ribbon)

        self.table = QTableWidget()
        revise_look.score_header(self.table)                 # N.8: Nocturne's header and chips
        revise_look.chip_cells(self.table)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        # The chosen chapter is marked on its name, so its cells keep their colours.
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        hh = self.table.horizontalHeader()
        # Column widths are set by _fit_columns (measured from the bold
        # header text, then stretched into the room there is).
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        hh.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        bold = hh.font()
        bold.setBold(True)
        hh.setFont(bold)                   # the header is sized with the font it draws
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft
                                                        | Qt.AlignmentFlag.AlignVCenter)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        # Each click is handled once Qt has finished with it: opening a
        # chapter or redrawing the table inside the table's own mouse
        # handling can crash the app (a crash seen on double-click).
        from src.ui.kept import kept
        later = lambda fn: (lambda *a: soon(lambda: fn(*a), self))
        self.table.cellDoubleClicked.connect(later(self._fix_cell))       # to the fix (2.2)
        self.table.verticalHeader().sectionDoubleClicked.connect(kept(self, later(self._choose_row)))
        self.table.cellClicked.connect(later(self._on_cell))
        self.table.verticalHeader().sectionClicked.connect(
            kept(self, later(lambda row: self._select_row(row, None))))
        self.table.setToolTip("Click a chapter to see what the checks found, or a cell for "
                              "one check. Double-click a cell to fix it in the chapter; "
                              "double-click a chapter's name for its detailed critique.")
        outer.addWidget(self.table)

        self.empty = empty_state("")
        outer.addWidget(self.empty)

        legend = FlowLayout(spacing=10)           # U.3a: wraps in a narrow window
        for status, text in LEGEND:
            swatch = QLabel(f"<span style='color:{STATUS_COLOURS[status]}'>"
                            f"{revise_look.legend_mark()}</span> {text}")
            swatch.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
            legend.addWidget(swatch)
        self.legend = QWidget()
        self.legend.setLayout(legend)
        outer.addWidget(self.legend)
        from src.ui import series_columns; series_columns.install(self)        # F.13

        from src.ui.readiness_issues import ChapterIssues
        self.issues = ChapterIssues()
        self.issues.sheet_change_requested.connect(self._change_style_sheet)
        self.issues.letter_requested.connect(self._letter)
        self.issues.intended_requested.connect(self._set_intended)
        self.issues.brief_requested.connect(self._save_brief)
        self.issues.chapter_requested.connect(self._show_chapter_row)
        from src.ui import chapter_stage_ui; chapter_stage_ui.install_on_scorecard(self)   # 3.1
        from src.ui import outline_section; outline_section.install(self)   # 7.1
        self.issues.restore_requested.connect(self._bring_back)                  # 4.3
        self.issues.show_all_requested.connect(
            lambda: self._select_chapter(self._selected, None))
        outer.addWidget(self.issues)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-style: italic;")
        outer.addWidget(self.status_label)
        revise_look.cards(self)                              # N.8: the parts in cards (Nocturne)
        self._show_empty("Open a project to see its path to publish.")

    # ── Project and manuscripts ──────────────────────────────────

    def set_project(self, project: Any) -> None:
        """A project was opened, or its manuscripts changed."""
        if project is not self.project:
            self._reports.clear()
        self.project = project
        self._stale = True
        wanted = self.manuscript_combo.currentData()
        self.manuscript_combo.blockSignals(True)
        self.manuscript_combo.clear()
        if project is not None:
            from src.data.publishing_goal import manuscripts
            try:
                for scope, name, _ms in manuscripts(project):
                    self.manuscript_combo.addItem(name, scope or "")
            except Exception as e:
                print(f"[scorecard] {e}")
        i = self.manuscript_combo.findData(wanted if wanted is not None else "")
        self.manuscript_combo.setCurrentIndex(max(0, i))
        self.manuscript_combo.blockSignals(False)
        self.manuscript_combo.setVisible(self.manuscript_combo.count() > 1)
        if project is None:
            self._show_empty("Open a project to see its path to publish.")
        elif self.isVisible():
            scorecard_visit.ask(self)              # one check for the visit (SP.10, 5)
        else:
            self._render(self._reports.get(self._scope_key()))

    def set_live_source(self, manuscript_editor: Any) -> None:
        """Where the open chapter's live text comes from."""
        self._live_source = manuscript_editor

    def scope(self) -> Optional[str]:
        return self.manuscript_combo.currentData() or None

    def _scope_key(self) -> str:
        return self.scope() or "main"

    def _on_manuscript(self, _i: int) -> None:
        report = self._reports.get(self._scope_key())
        self._render(report)
        if self.jobs is not None:
            self.show_job()
        if report is None and self.project is not None:
            self.refresh()

    def showEvent(self, event):
        """Re-check whenever the tab is shown: the writing may have changed.
        Unchanged chapters come from the cache, so this is quick."""
        super().showEvent(event)
        if self.project is not None:
            self._follow_writing()
        if self.project is not None and self._task is None:
            scorecard_visit.ask(self)

    def _follow_writing(self) -> None:
        """Start on the manuscript and chapter open in Write, when that
        changed since the last look; otherwise keep the writer's pick."""
        ce = getattr(self._live_source, "current_chapter_editor", None)
        cid = getattr(getattr(ce, "chapter", None), "id", None)
        if not cid or cid == self._followed:
            return
        self._followed = cid
        scope = None
        try:
            scope, _ = self.project.find_chapter_with_scope(cid)
        except Exception:
            scope = getattr(self.project, "active_subproject_id", None)
        i = self.manuscript_combo.findData(scope or "")
        if i >= 0 and i != self.manuscript_combo.currentIndex():
            self.manuscript_combo.blockSignals(True)
            self.manuscript_combo.setCurrentIndex(i)
            self.manuscript_combo.blockSignals(False)
            self._render(self._reports.get(self._scope_key()))
        self._selected, self._selected_checks = cid, None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        narrow = size_class(self) == "narrow"
        if narrow != self._narrow:
            self._narrow = narrow
            self._expanded.clear()
            if self.report is not None:
                self._render(self.report)
        elif self.report is not None and self.table.columnCount():
            self._fit_columns()
            self._fit_height()

    # ── Checking ─────────────────────────────────────────────────

    def live_inputs(self):
        """({chapter id: live text}, the editor's flag settings or None), read
        on the GUI thread for a check in the background."""
        from src.utils.editor_flags import FlagState
        texts, hl = self._live()
        base = None
        if hl is not None:
            try:
                base = FlagState.from_highlighter(hl)     # ignored words, LanguageTool results
            except Exception as e:
                print(f"[scorecard] editor settings unavailable: {e}")
        return texts, base

    def _live(self):
        """({chapter id: live text}, the open editor's highlighter or None),
        read on the GUI thread."""
        ce = getattr(self._live_source, "current_chapter_editor", None)
        try:
            return ({ce.chapter.id: ce.editor.toPlainText()},
                    ce.editor.writing_highlighter)
        except Exception:
            return {}, None

    def _on_check_clicked(self) -> None:
        job = self._job()
        if job is not None and job.get("state") in ("running", "queued"):
            self.jobs.pause()                         # 8.1b: Pause keeps every chapter judged
            return
        if job is not None and job.get("state") in ("paused", "waiting"):
            self.jobs.resume()
            return
        if self._model_run and self._task is not None:
            self._task.stop()                         # Stop: finished chapters are kept
            self.status_label.setText(_say("Stopped. Chapters already judged are kept."))
            self._end_model_run()
            return
        self.refresh(force=False)

    def _on_note_link(self, href: str) -> None:
        from src.ui import spelling_note
        if href == "model":
            self.start_model_check()
        elif spelling_note.on_link(self, href):                       # P.5
            pass

    def start_model_check(self) -> None:
        """Estimate, ask, then judge the book with the model (2.3)."""
        from src.ai import readiness as rd
        from src.ui import scorecard_model_run as smr
        if self.project is None:
            return
        texts, _hl = self._live()
        todo, total = rd.model_work(self.project, self.scope(), texts)
        if self.model_size is None:
            start, keep = smr.confirm(self, todo, total)
        else:                                      # L.3: the words follow the model's size
            try:
                sized = self.model_size()
            except Exception:
                sized = (None, "")
            line = ""
            if self.model_where is not None:       # L.6: what an online model is sent
                try:
                    line, sized = smr.send_line(self.project, self.scope(), texts, todo, total,
                                                sized, self.model_where())
                except Exception as e:
                    print(f"[book check] {e}")
            start, keep = (smr.confirm(self, todo, total, sized, line) if line
                           else smr.confirm(self, todo, total, sized))
        smr.set_background(keep)
        self._sync_background()
        if start and self.jobs is not None and self._start_job():
            from src.data import job_store
            if smr.tests_on():                     # L.5: then read it for the Tests tab
                self.jobs.start(self.scope(), model=self._model_name(),
                                kind=job_store.KIND_TESTS)
            if smr.reader_on():                    # P.7: then with a reader's eye
                self.jobs.start(self.scope(), model=self._model_name(),
                                kind=job_store.KIND_READER)
            return                                 # 8.1b: a job, kept across a restart
        if start:
            self.refresh(judge=True)

    # ── The job (8.1b) ───────────────────────────────────────────

    def _job(self):
        """This manuscript's job (unfinished, or finished and not looked
        at), or None (also with no runner)."""
        if self.jobs is None or self.project is None:
            return None
        try:
            return self.jobs.job_for(self.scope())
        except Exception:
            return None

    def _model_name(self) -> str:
        if self.model_where is not None:
            try:
                return self.model_where()[1] or ""
            except Exception:
                return ""
        return ""

    def _start_job(self, quiet: bool = False) -> bool:
        name = self._model_name()
        if self._task is not None and self._model_run:
            self._task.stop()                      # a 2.3 run in hand gives way to the job
            self._task = None
            self._end_model_run()
        return bool(self.jobs.start(self.scope(), quiet=quiet, model=name))

    def show_job(self) -> None:
        """Show the runner's state for this manuscript in the existing row:
        the button reads Pause or Resume, the row the progress or the
        reason, Cancel while paused or waiting."""
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        job = self._job()
        state = (job or {}).get("state")
        if job is None or state not in ("running", "queued", "paused", "waiting"):
            self.job_cancel.setVisible(False)
            if not self._model_run:
                self.progress_row.setVisible(False)
                self.check_btn.setText("Check readiness")
                self.check_btn.setEnabled(True)
            return
        runner = self.jobs
        done, total = runner.figures(job)
        running = job.get("id") == runner.running_id()
        self.progress_row.setVisible(True)
        self.model_link.setVisible(False)
        self.check_btn.setEnabled(True)
        self.progress_bar.setRange(0, max(total, 1))
        self.progress_bar.setValue(min(done, total))
        at = f"{min(done + 1, total) if total else done + 1} of {total}"
        from src.data import job_store
        from src.ui.job_queue import KINDS        # L.5, P.7: a kind's name leads
        lead = ("" if job.get("kind", job_store.KIND_BOOK) == job_store.KIND_BOOK
                else f"{KINDS.get(job.get('kind'), '')} · ")
        if running:
            self.check_btn.setText("Pause")
            self.check_btn.setToolTip("Pause: stop after the request in hand. Every chapter "
                                      "judged is kept; Resume carries on from the next.")
            self.job_cancel.setVisible(False)
            if self.progress_bar.format().startswith("Starting") or not done:
                self.progress_bar.setFormat(_say(f"{lead}Chapter {at}"))
            note = runner.model_note(job["id"])
            if note:
                self.status_label.setText(note)
            return
        if state in ("queued", "running"):
            self.check_btn.setText("Pause")
            self.job_cancel.setVisible(False)
            self.progress_bar.setFormat(_say(f"{lead}Chapter {at}"))
            if runner.soon():
                self.progress_label.setText("Carries on by itself in a moment, once the "
                                            "project has opened.")
            else:
                self.progress_label.setText(_say(f"Waits for the {self._job_name()} check."))
            return
        self.check_btn.setText("Resume")
        self.check_btn.setToolTip("Resume: carry on from the next chapter not yet judged.")
        self.job_cancel.setVisible(True)
        self.progress_bar.setFormat(_say(f"Paused at chapter {at}") if state == "paused"
                                    else _say(f"Waiting at chapter {at}"))
        why = job.get("why") or ""
        err = job.get("error") or ""
        if state == "waiting":
            from src.ui import job_queue
            text = (f"⚠ {why}" + (f" (“{err}”)" if err else "") + f". {done} chapters are "
                    f"kept. Trying again every {job_queue.RETRY_MS // 60000} minutes; "
                    "Resume tries now.")
        else:
            text = why + (f" (“{err}”)" if err and why != err else "") + "."
        self.progress_label.setText(_say(text.replace("..", ".")))

    def _job_name(self) -> str:
        jobs = [j for j in (self.jobs.jobs() if self.jobs else [])
                if j.get("id") == self.jobs.running_id()]
        try:
            return self.project.scope_label(jobs[0].get("scope")) if jobs else "other"
        except Exception:
            return "other"

    def job_finished(self, report) -> None:
        """A job ended by itself: show its report, then look again (cached,
        quick) so every chapter is shown against its words as they are now."""
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        if report is not None and not getattr(report, "no_model", False):
            self._reports[(report.scope or "main")] = report
            if (report.scope or "main") == self._scope_key():
                self.status_label.setText("Judged by the model." if report.tier == "model"
                                          else "")
                from src.ui import scorecard_model_run as smr
                try:
                    smr.show_corrections_in_editor(self)
                except Exception as e:
                    print(f"[scorecard] {e}")
        elif report is not None:
            self.status_label.setText("No model is set up (or AI is off), so this was a scan.")
        self.show_job()
        if self.project is not None and self._task is None:
            self.refresh()

    def _sync_background(self) -> None:
        from src.ui import scorecard_model_run as smr
        if smr.background_on() and self.llm_factory is not None:
            self._bg_timer.start()
        else:
            self._bg_timer.stop()

    def _background_tick(self) -> None:
        """Every few minutes, when chosen: judge chapters changed since."""
        from src.ai import readiness as rd
        from src.ui import scorecard_model_run as smr
        if (self.project is None or self._task is not None or self.llm_factory is None
                or not smr.background_on() or not smr.ai_available()):
            return
        if self.jobs is not None and self.jobs.has_open():
            return                                 # the open job judges those chapters (8.1b)
        texts, _hl = self._live()
        if rd.model_work(self.project, self.scope(), texts)[0]:
            if self.jobs is not None and self._start_job(quiet=True):
                return
            self.refresh(judge=True, quiet=True)

    def _end_model_run(self) -> None:
        self._model_run = False
        self.progress_row.setVisible(False)
        self.model_link.setVisible(False)          # the next render decides
        self.check_btn.setText("Check readiness")
        self.check_btn.setEnabled(True)
        if self.jobs is not None:
            self.show_job()                        # 8.1b: a job's state stays shown

    def refresh(self, force: bool = False, judge: bool = False, quiet: bool = False) -> None:
        """Check the chosen manuscript in the background (cached chapters
        are not checked again). ``judge``: with the model (2.3)."""
        self._visit_asked = False                  # this is the check that was asked for
        if self.project is None:
            return
        if not judge and self.jobs is not None and self.jobs.is_running(self.scope()):
            # 8.1b: the job is checking this manuscript; its results fill the
            # grid as they come. A second check alongside could store a scan
            # over a chapter the job has just judged.
            self.show_job()
            return
        stopped = None
        if self._task is not None:
            stopped = None if self._model_run else self._task
            self._task.stop()
        from src.ui.background import run_background
        project, scope = self.project, self.scope()
        texts, base = self.live_inputs()
        self._stale = False
        factory = self.llm_factory if judge else None
        self._model_run = bool(judge)
        if judge:
            from src.ai import readiness as _rd
            try:
                self._run_todo = _rd.model_work(project, scope, texts)[0]
            except Exception:
                self._run_todo = 0
            self.progress_bar.setRange(0, 0)           # busy until the first chapter starts
            self.progress_bar.setFormat("Starting the model…")
            self.progress_label.setText("")
            self.progress_row.setVisible(True)
            self.model_link.setVisible(False)
            self.check_btn.setText("Stop")
            self.check_btn.setEnabled(True)
            self.status_label.setText("Judging in the background…" if quiet else
                                      "Starting the model…")
        else:
            self.check_btn.setEnabled(False)
            self.status_label.setText("Checking…")

        def work(task):
            from src.ai import readiness as rd
            scorecard_visit.after(stopped)         # what it finished is stored, and found
            scanner = rd.Scanner(project, base)
            llm = None
            if factory is not None:
                try:
                    llm = factory()
                except Exception as e:
                    print(f"[scorecard] model unavailable: {e}")
                if llm is None:
                    task.report("No model is set up, so this is a scan.")
            verb = "Judging" if llm is not None else "Checking"

            timing = {"last": None, "slow": 0, "slow_time": 0.0}

            def progress(done, total, title):
                import time as _t
                now = _t.monotonic()
                if timing["last"] is not None:
                    took = now - timing["last"]
                    if took > 1.0:                    # the model worked on it (not cached)
                        timing["slow"] += 1
                        timing["slow_time"] += took
                timing["last"] = now
                if title:
                    task.report(f"{verb} {title}… ({done + 1} of {total})")
                if llm is not None:
                    task.send(("progress", done, total, title, timing["slow"],
                               timing["slow_time"]))
            report = rd.book_report(project, scope, texts=texts, scanner=scanner,
                                    use_cache=not force, progress=progress,
                                    stop=lambda: task.stopping, llm=llm,
                                    partial=task.send if llm is not None else None)
            report.no_model = factory is not None and llm is None
            return report

        self._task = run_background(work, self._done, on_progress=self.status_label.setText,
                                    on_data=self._partial, owner=self, label="scorecard")

    def _partial(self, report) -> None:
        """A chapter finished: show the grid so far, keeping the writer's place.
        (Progress updates come through here too.)"""
        if isinstance(report, tuple) and report and report[0] == "progress":
            if (self.jobs is not None and not self._model_run
                    and not self.jobs.is_running(self.scope())):
                return                             # 8.1b: another manuscript's job
            self._show_progress(*report[1:7])
            return
        if report is not None and (report.scope or "main") == self._scope_key():
            self._render(report)

    def _show_progress(self, done: int, total: int, title: str, slow: int,
                       slow_time: float) -> None:
        """"Chapter 3 of 40 · about 12 minutes left", and the chapter being judged.
        The time left counts only chapters the model works on (cached ones
        are instant)."""
        self.progress_row.setVisible(True)
        self.progress_bar.setRange(0, max(total, 1))
        self.progress_bar.setValue(min(done, total))
        left = ""
        remaining = max(0, getattr(self, "_run_todo", total) - slow)
        if slow and remaining and done < total:
            seconds = slow_time / slow * remaining
            left = (" · under a minute left" if seconds < 60 else
                    f" · about {round(seconds / 60)} minute{'s' if round(seconds / 60) != 1 else ''} left"
                    if seconds < 5400 else f" · about {seconds / 3600:.1f} hours left")
        elif done < total and not slow:
            left = " · working out the time left…"
        shown = min(done + 1, total) if done < total else total
        self.progress_bar.setFormat(_say(f"Chapter {shown} of {total}{left}"))
        self.progress_label.setText(f"Judging “{title}”…" if title and done < total
                                    else _say("Finishing the whole-book checks…"))

    def _done(self, report, error: str) -> None:
        self._task = None
        was_model = self._model_run
        self._end_model_run()
        if error or report is None:
            self.status_label.setText(f"Couldn't check: {error or 'no result'}")
            return
        self.status_label.setText(
            "No model is set up (or AI is off), so this was a scan." if getattr(report, "no_model", False)
            else "Judged by the model." if was_model and report.tier == "model" else "")
        self._reports[(report.scope or "main")] = report
        if (report.scope or "main") == self._scope_key():
            self._render(report)
        if was_model:
            from src.ui import scorecard_model_run as smr
            smr.show_corrections_in_editor(self)

    # ── Drawing ──────────────────────────────────────────────────

    def _show_empty(self, text: str) -> None:
        self.report = None
        self._drawn, self._marked = None, None                          # SP.7
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.table.setVisible(False)
        self.legend.setVisible(False)
        revise_look.follow(self)                                        # N.8
        self.issues.setVisible(False)
        self.ribbon.setText("")
        self.figure_label.setText("—")
        self.figure_label.setToolTip("")
        self.figure_caption.setText("")
        self.trend_label.setText("")
        self.note_label.setText("")
        self.empty.setText(text)
        self.empty.setVisible(True)
        self.series_next.setVisible(False)                                    # F.13
        from src.ui import release_calendar_ui; release_calendar_ui.hide(self)  # G.15

    def _render(self, report) -> None:
        from src.models import project_kind as pk          # G.1: the report's manuscript's kind
        with pk.as_manuscript(self.project, self.scope() if report is None else report.scope):
            self._render_report(report)

    def _render_report(self, report) -> None:
        if report is None:
            if self.project is not None:
                self._show_empty(_say("Click “Check readiness” to check this manuscript."))
            return
        if not report.chapters:
            name = report.name or _say("This manuscript")
            self._show_empty(f"{name}" + _say(" has no chapters yet. Write a chapter, then "
                                               "check readiness here."))
            return
        self.report = report
        self.empty.setVisible(False)
        self.table.setVisible(True)
        self.legend.setVisible(True)
        revise_look.follow(self)                                        # N.8
        self.issues.setVisible(True)
        self._show_verdict(report)
        self._show_trend(report)
        self.note_label.setText(self._note(report))
        self._fill_grid(report)
        self._restore_selection()

    SPARK = "▁▂▃▄▅▆▇█"

    VERDICT_COLOURS = {"ready": "success", "nearly": "warning", "revise": "error",
                       "unchecked": "ink_faint"}

    def _show_verdict(self, report) -> None:
        """Ready to send / Nearly there / Needs a revision pass, coloured, with
        what stands in the way. The old percentage is in the tooltip."""
        from src.ai.readiness import verdict
        v = verdict(report)
        colour = PALETTE[self.VERDICT_COLOURS.get(v.level, "ink")]
        self.figure_label.setText(f"<span style='color:{colour}'>●</span> {v.title}")
        revise_look.verdict(self.figure_label, colour)                # N.8b
        self.figure_caption.setText(_say(v.detail))               # the kind's words (F.15)
        pct = f"{round(report.readiness * 100)}%" if report.cells else "—"
        self.figure_label.setToolTip(
            "Major issues come first: spelling and grammar left, character disconnects, "
            "plot jumps and continuity. Then the other factors (pacing, dialogue, the "
            "opening pages, consistency). Style is optional polish and never blocks, as "
            "published books have polish left too.\n\n"
            f"Ready for readers: {pct} of the checks that count are ready "
            "(needs work counts half).")

    def _show_trend(self, report) -> None:
        """"▼ 3 major issues since 21 Nov" and a small trend of the last 30
        checks (fewer is better)."""
        from datetime import date
        from src.ai.readiness import majors_change
        hist = [e for e in (report.history or []) if "majors" in e][-30:]
        text, tip = "", ""
        change = majors_change(report)
        if change is not None:
            delta, day = change
            try:
                d = date.fromisoformat(day)
                when = f"{d.day} {d.strftime('%b')}"
            except Exception:
                when = day
            n = abs(delta)
            noun = f"major issue{'s' if n != 1 else ''}"
            if delta < 0:
                text, colour = f"▼ {n} {noun} since {when}", word_ink("success")
            elif delta > 0:
                text, colour = f"▲ {n} {noun} since {when}", word_ink("error")
            else:
                text, colour = f"＝ no change since {when}", PALETTE["ink_soft"]
            text = f"<span style='color:{colour}'>{text}</span>"
        if len(hist) >= 2:
            vals = [e["majors"] for e in hist]
            lo, hi = min(vals), max(vals)
            spark = "".join(self.SPARK[0 if hi == lo else
                                       round((v - lo) / (hi - lo) * (len(self.SPARK) - 1))]
                            for v in vals)
            text = (text + "&nbsp;&nbsp;" if text else "") + \
                f"<span style='color:{word_ink('primary')}; letter-spacing:1px'>{spark}</span>"
            tip = "\n".join(f"{e['date']}: {e['majors']} major issue"
                            f"{'s' if e['majors'] != 1 else ''}" for e in hist)
        self.trend_label.setText(text)
        self.trend_label.setToolTip(("Major issues, one count a day (the latest check of each "
                                     "day); lower is better:\n" + tip) if tip else
                                    "Check on another day to see the change.")

    def _note(self, report) -> str:
        from src.ai import readiness as rd
        bits = [{"scan": "A scan: no model judged these results.",
                 "mixed": "Partly judged by a model: chapters changed since are a scan.",
                 }.get(report.tier, "Judged by a model (one reader's view): what it cleared doesn't count.")]
        if (report.info or {}).get("genre_note"):
            bits.append(report.info["genre_note"])      # said once (P.3); first, so it shows
        left = {n: why for n, why in report.left_out.items() if why != "information only"}
        if left:
            names = [f"{rd.REGISTRY[n].label} ({why})" if n in rd.REGISTRY else n
                     for n, why in left.items()]
            bits.append("Not counted yet: " + "; ".join(names) + ".")
        from src.ui import kind_checks_ui                              # F.2: checks off
        if kind_checks_ui.off_note(self.project):
            bits.append(kind_checks_ui.off_note(self.project))
        if not report.cells:
            bits.append("Nothing counts toward the verdict yet.")
        if not report.complete:
            bits.append("The check stopped part way; click Check readiness to finish.")
        if not report.saved:
            bits.append("These results weren't saved: the readiness file is from a newer "
                        "version of the app, or couldn't be written.")
        import html as _html
        from src.ui import scorecard_model_run as smr
        job = self._job()
        self.model_link.setVisible(self.llm_factory is not None and smr.ai_available()
                                   and report.tier != "model" and not self._model_run
                                   and not (job and job.get("state") in ("running", "queued",
                                                                         "paused", "waiting")))
        from src.ui import spelling_note                               # P.5, said once
        sp = spelling_note.note_html((report.info or {}).get("spelling_note"))
        return _say(_html.escape(" ".join(bits))) + (" " + sp if sp else "")   # F.15

    def _collapsed(self, stage: str) -> bool:
        """Stages are open on a wide window and closed on a narrow one; a
        click on a stage in the ribbon flips it."""
        return self._narrow != (stage in self._expanded)

    def _toggle_stage(self, stage: str) -> None:
        self._expanded ^= {stage}
        if self.report is not None:
            self._fill_grid(self.report)

    def _ribbon_html(self, stages_with_checks: List[str]) -> str:
        from src.ai.readiness import STAGE_LABELS, STAGES
        alt = revise_look.ribbon_html(STAGES, STAGE_LABELS, stages_with_checks, self._collapsed,
                                      STAGE_COLOURS, "(click a stage to show or hide its checks)")
        if alt is not None:
            return alt
        parts = []
        for stage in STAGES:
            colour = word_ink(STAGE_COLOURS.get(stage, PALETTE["ink"]))
            label = STAGE_LABELS[stage]
            if stage in stages_with_checks:
                mark = " ▸" if self._collapsed(stage) else ""
                parts.append(f"<a href='{stage}' style='color:{colour}; font-weight:bold; "
                             f"text-decoration:none'>{label}{mark}</a>")
            else:
                parts.append(f"<span style='color:{PALETTE['ink_soft']}' "
                             f"title='No checks for this stage yet'>{label}</span>")
        hint = (f"<span style='color:{PALETTE['ink_soft']}; font-size:11px'>"
                "&nbsp;&nbsp;(click a stage to show or hide its checks)</span>")
        return " › ".join(parts) + hint

    def _fill_grid(self, report) -> None:
        from src.ai import readiness as rd
        g = rd.grid(report)
        groups = g.stages()
        self.ribbon.setText(self._ribbon_html([s for s, _ in groups]))
        # Columns: each check, or one per collapsed stage.
        columns: List[tuple] = []            # ("check", spec) | ("stage", stage, [specs])
        for stage, specs in groups:
            if self._collapsed(stage):
                columns.append(("stage", stage, specs))
            else:
                columns.extend(("check", spec) for spec in specs)
        self._column_checks = [[col[1].name] if col[0] == "check" else [s.name for s in col[2]]
                               for col in columns]
        from src.ui import check_outcomes_ui
        self.issues.toned = check_outcomes_ui.toned_lines(self.project)       # 4.3
        toned = set(self.issues.toned)
        # SP.7: the words and colours of every heading and row, then the grid
        # itself only when one of them or a cell's own figures changed.
        from src.ui import scorecard_stamp
        say = scorecard_stamp.sayer(_say)
        heads = [self._head(col, report, toned, say) for col in columns]
        sides = [self._side(ch, say) for ch, _cells in g.rows]
        self._rows = [ch for ch, _cells in g.rows]
        stamp = scorecard_stamp.of(self, g, columns, heads, sides, toned, say)
        again = stamp is None or stamp != self._drawn
        if again:
            self._drawn = None                                          # until it is all there
            self._draw_grid(g, columns, heads, sides, toned)
            self._drawn = stamp
            self._mark_row(self._row_of(self._selected))                 # kept when a stage folds
        from src.ui import series_columns; series_columns.add_columns(self)    # F.13
        revise_look.share(self, g)                                              # N.8
        self._fit_columns()
        room = self.table.viewport().width()
        self._fitting_kept, self._measured = not again, {}
        try:
            self._fit_height()                          # a resize it makes comes back to it
        finally:
            self._fitting_kept, self._measured = False, None
        if again:
            self._row_heights = [self.table.rowHeight(r) for r in range(self.table.rowCount())]
        elif self.table.viewport().width() != room:     # a scroll bar was in the way until now
            self._fit_columns()

    def _head(self, col, report, toned, say) -> tuple:
        """A column's heading: its words, (stage, label) for ``_fit_columns``,
        its tooltip and its colour."""
        from src.ai import readiness as rd
        from src.ui import check_outcomes_ui
        if col[0] == "check":
            spec = col[1]
            from src.data.runtime import header_unit      # F.15: "Episode length (min)"
            shown = say(spec.label) + header_unit(self.project, spec.name)
            group = rd.STAGE_LABELS.get(spec.stage, spec.stage)
            tip = [spec.description]
            if spec.threshold is not None:
                tip.append(spec.threshold.describe())
            if spec.name in report.left_out:
                tip.append(f"Not in the figure: {report.left_out[spec.name]}.")
            tip.append(check_outcomes_ui.header_tip(self.project, spec.name))   # 4.3
            return (f"{group}\n{shown}", (group, shown), "\n\n".join(t for t in tip if t),
                    PALETTE["ink_faint"] if spec.name in toned
                    else word_ink(STAGE_COLOURS.get(spec.stage, PALETTE["ink"])))
        stage, specs = col[1], col[2]
        return (f"{rd.STAGE_LABELS.get(stage, stage)} ▸\n"
                f"{len(specs)} check{'s' if len(specs) != 1 else ''}", None,
                "Click the stage in the ribbon above to see each check.",
                word_ink(STAGE_COLOURS.get(stage, PALETTE["ink"])))

    @staticmethod
    def _side(ch, say) -> tuple:
        """A row's name with its stage (3.1), its tooltip, and whether it is
        the whole manuscript's."""
        from src.ai import readiness as rd
        from src.ui import chapter_stage_ui
        name = f"{ch.number}. {ch.title}" if ch.number else ch.title
        whole = ch.chapter_id == rd.BOOK_ROW
        if whole:                                # "Whole manuscript" is the app's name (F.1)
            name = say(name)
            tip = say(f"Checks of the whole manuscript ({ch.words:,} words). "
                      "Click to see what they found, chapter by chapter.")
        else:
            tip = (f"{name}\n{ch.words:,} words"
                   + say((" · the opening chapter" if ch.is_opening else "")
                         + "\nDouble-click for this chapter's detailed critique."))
        return chapter_stage_ui.row_name(name, ch), tip, whole

    def _draw_grid(self, g, columns, heads, sides, toned) -> None:
        from src.ui import check_outcomes_ui
        self._marked = None                                             # no name is marked yet
        self.table.clear()
        self.table.setColumnCount(len(columns))
        self.table.setRowCount(len(g.rows))
        for c, (words, data, tip, colour) in enumerate(heads):
            item = QTableWidgetItem(words)
            if data is not None:
                item.setData(Qt.ItemDataRole.UserRole, data)
            item.setToolTip(tip)
            item.setForeground(QColor(colour))
            self.table.setHorizontalHeaderItem(c, item)
        self._name_rows(sides)
        for r, (_ch, cells) in enumerate(g.rows):
            by_name = {spec.name: res for spec, res in zip(g.columns, cells)}
            for c, col in enumerate(columns):
                if col[0] == "check":
                    item = self._cell(col[1], by_name.get(col[1].name))
                    if col[1].name in toned:
                        check_outcomes_ui.fade(item)                          # 4.3
                        revise_look.mark_toned(item)                          # N.8
                else:
                    item = self._stage_cell(col[1], [(s, by_name.get(s.name)) for s in col[2]])
                self.table.setItem(r, c, item)

    def _name_rows(self, sides) -> None:
        """Every row's name, told to the table once: it measures all the rows
        again each time it is told of one (SP.10)."""
        model = self.table.model()
        blocked = model.blockSignals(True)
        try:
            for r, (words, tip, whole) in enumerate(sides):
                head = QTableWidgetItem(words)
                if whole:
                    font = head.font()
                    font.setItalic(True)
                    head.setFont(font)
                head.setToolTip(tip)
                self.table.setVerticalHeaderItem(r, head)
        finally:
            model.blockSignals(blocked)
        if sides:
            model.headerDataChanged.emit(Qt.Orientation.Vertical, 0, len(sides) - 1)

    def _fit_columns(self) -> None:
        """All columns the same width: at least wide enough for each check's
        name wrapped at about 16 letters (measured in the header's bold
        font, with its margins), stretched into the room there is up to
        about twice that. Names are then wrapped to the width they got, so
        they sit on one line whenever there's room, and the header is as
        tall as its longest name."""
        t = self.table
        hh = t.horizontalHeader()
        n = t.columnCount()
        if not n:
            return
        fm = hh.fontMetrics()
        pad = fm.horizontalAdvance("MM") + 2 * hh.style().pixelMetric(
            hh.style().PixelMetric.PM_HeaderMargin)
        heads = []
        least = fm.horizontalAdvance("0000") + pad
        for c in range(n):
            item = t.horizontalHeaderItem(c)
            parts = item.data(Qt.ItemDataRole.UserRole) if item else None
            if not parts:                                  # a folded stage: fixed lines
                parts = (None, item.text() if item else "")
            heads.append((item, parts))
            stage, label = parts
            lines = ([stage] if stage else []) + (textwrap.wrap(label, 16) if stage
                                                  else label.split("\n"))
            least = max(least, max(fm.horizontalAdvance(x) for x in lines) + pad)
        room = t.viewport().width() or (t.width() - t.verticalHeader().width())
        width = max(least, min(room // n, int(least * 2.2)))
        most = 1
        for c, (item, (stage, label)) in enumerate(heads):
            hh.resizeSection(c, width)
            if stage:
                lines = [stage] + _wrap_to(label, fm, width - pad)
                item.setText("\n".join(lines))
            else:
                lines = label.split("\n")
            most = max(most, len(lines))
        hh.setFixedHeight(fm.lineSpacing() * most + fm.height() // 2 + 6)

    def _cell(self, spec, result) -> QTableWidgetItem:
        from src.ai.readiness import Status
        if result is None:
            item = QTableWidgetItem("")
            item.setToolTip("Not checked")
            return item
        if result.status == Status.INFO and getattr(spec, "display", "") == "marks":   # P.7
            from src.ai import reader_eye
            item = QTableWidgetItem(reader_eye.marks(*reader_eye.counts(result)))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(PALETTE["ink_soft"]))
            item.setToolTip(_say(_info_tip(spec, result)))
            return item
        if result.status == Status.INFO:            # information: its figure, no colour
            item = QTableWidgetItem(f"{result.measure:,.0f}" if result.measure is not None else "·")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(PALETTE["ink_soft"]))
            item.setToolTip(_say(_info_tip(spec, result)))
            return item
        text = "?" if result.status == Status.COULD_NOT_CHECK else str(result.count)
        if result.status == Status.NEEDS_MODEL and not result.found:
            text = "–"                                    # not read yet: nobody has looked
        if getattr(spec, "display", "count") == "measure" and result.measure is not None \
                and result.status != Status.COULD_NOT_CHECK:
            text = f"{result.measure:g}"                  # a score, not a count
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setBackground(tint(STATUS_COLOURS.get(result.status, PALETTE["border"])))
        item.setForeground(QColor(PALETTE["ink"]))
        revise_look.mark(item, result.status)                     # N.8: its chip (Nocturne)
        if result.status in (Status.NEEDS_MODEL, Status.COULD_NOT_CHECK):
            font = item.font()
            font.setItalic(True)
            item.setFont(font)
            item.setForeground(QColor(PALETTE["ink_faint"]))
        tip = [f"{spec.label}: {Status.LABELS.get(result.status, result.status)}",
               f"{result.count} found" if result.status != Status.COULD_NOT_CHECK else ""]
        if result.measure is not None and result.status != Status.COULD_NOT_CHECK:
            tip.append(f"{result.measure:g} per 1,000 words")
        if result.message:
            tip.append(result.message)
        item.setToolTip("\n".join(t for t in tip if t))
        return item

    def _stage_cell(self, stage, pairs) -> QTableWidgetItem:
        from src.ai.readiness import STAGE_LABELS, Status
        statuses = [res.status for _s, res in pairs if res is not None]
        worst = next((s for s in _WORST if s in statuses), "")
        counted = [res.count for spec, res in pairs
                   if res is not None and res.status in Status.VERDICTS]
        scanned = [res.count for _s, res in pairs
                   if res is not None and res.status == Status.NEEDS_MODEL]
        text = str(sum(counted)) if counted else (str(sum(scanned)) if scanned
                                                  else ("?" if statuses else ""))
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if worst:
            item.setBackground(tint(STATUS_COLOURS.get(worst, PALETTE["border"])))
            revise_look.mark(item, worst)                         # N.8
        item.setForeground(QColor(PALETTE["ink"] if counted else PALETTE["ink_faint"]))
        if not counted:
            font = item.font()
            font.setItalic(True)
            item.setFont(font)
        lines = [f"{STAGE_LABELS.get(stage, stage)}: worst is "
                 f"{Status.LABELS.get(worst, 'not checked').lower()}"]
        lines += [f"• {spec.label}: {Status.LABELS.get(res.status, res.status)} ({res.count})"
                  for spec, res in pairs if res is not None]
        item.setToolTip("\n".join(lines))
        return item

    def _fit_height(self) -> None:
        """Exactly tall enough for every chapter, up to about twelve rows
        and never more than about a third of the window, so the rest of the
        Critique stays in reach; then it scrolls with the chapter names and
        check names in view. Measured from the rows, so it grows with text
        scaling. A grid that was not drawn again is fitted with the heights
        its rows were drawn with, so that it stays as tall: they are a little
        less once the names are marked (SP.7). While the grid is being filled
        this comes back to itself three or four times, each time the table is
        made another size; the rows are measured again only for another
        column width (SP.10)."""
        t = self.table
        width = t.columnWidth(0)
        if self._fitting_kept:
            heights = self._row_heights
        elif self._measured is not None and width in self._measured:
            heights = self._measured[width]
        else:
            t.resizeRowsToContents()
            heights = [t.rowHeight(r) for r in range(t.rowCount())]
            if self._measured is not None:
                self._measured = {width: heights}
        row_h = max(heights[0] if heights else 0, t.fontMetrics().height() + 6)
        window = self.window().height() if self.window() is not None else 900
        fit = max(3, int(window * 0.34) // row_h - 2)
        shown = min(t.rowCount(), 12, fit)
        rows = sum(heights[:shown]) or t.fontMetrics().height() + 10
        header = max(t.horizontalHeader().sizeHint().height(), t.horizontalHeader().minimumHeight())
        wide = t.horizontalHeader().length() > t.viewport().width()
        bar = t.horizontalScrollBar().sizeHint().height() if wide else 0
        height = header + rows + bar + 2 * t.frameWidth() + 2
        if t.minimumHeight() != height or t.maximumHeight() != height:
            t.setMinimumHeight(height)
            t.setMaximumHeight(height)
            relayout(self)                    # only when it changed (resizes come back here)

    # ── Choosing a chapter, and what it found ────────────────────

    def _row_of(self, chapter_id: Optional[str]) -> int:
        if self.report is None or not chapter_id:
            return -1
        return next((r for r, ch in enumerate(getattr(self, "_rows", None) or self.report.chapters)
                     if ch.chapter_id == chapter_id), -1)

    def _row_report(self, row: int):
        rows = getattr(self, "_rows", None) or (self.report.chapters if self.report else [])
        return rows[row] if 0 <= row < len(rows) else None

    def _on_cell(self, row: int, col: int) -> None:
        from src.ui import series_columns                                     # F.13
        if series_columns.on_click(self, row, col):
            return
        checks = self._column_checks[col] if 0 <= col < len(self._column_checks) else None
        self._select_row(row, checks)

    def _select_row(self, row: int, checks: Optional[List[str]]) -> None:
        from src.ai.readiness import BOOK_ROW
        ch = self._row_report(row)
        if ch is None:
            return
        self._select_chapter(ch.chapter_id, checks)
        if ch.chapter_id != BOOK_ROW:
            self.chapter_selected.emit(ch.scope, ch.chapter_id)

    def _select_chapter(self, chapter_id: Optional[str], checks: Optional[List[str]]) -> None:
        self._selected, self._selected_checks = chapter_id, checks
        self._restore_selection()

    def _restore_selection(self) -> None:
        """Highlight the chosen chapter's row and list what it found."""
        row = self._row_of(self._selected)
        self._mark_row(row)
        if row < 0:
            self.issues.show_message(_say("Click a chapter to see what the checks found in it, "
                                          "or a cell to see one check."))
            return
        if self.table.item(row, 0) is not None:
            self.table.scrollToItem(self.table.item(row, 0))
        from src.ai.readiness import BOOK_ROW
        titles = {ch.chapter_id: (f"{ch.number}. {ch.title}" if ch.number else ch.title)
                  for ch in self.report.chapters}
        if self._selected == BOOK_ROW:
            self._load_style_sheet()
            self.issues.sweep_where = (self.project, self.report.scope)     # 9.1
            from src.ai import editor_pass, editorial_letter
            self.issues.letter = editorial_letter.stored(self.project, self.report.scope)
            self.issues.editor_plan = editor_pass.plan(self.report, self.issues.letter)
        self.issues.show_chapter(self._row_report(row), self._selected_checks,
                                 None if self._selected == BOOK_ROW
                                 else self._chapter_text(self._selected), titles)

    def apply_stages(self) -> None:
        """The chapters' stages changed: show them (3.1)."""
        from src.ui import chapter_stage_ui; chapter_stage_ui.apply_stages(self)

    def _titles(self) -> Dict[str, str]:
        return {ch.chapter_id: ch.title for ch in self.report.chapters} if self.report else {}

    def _show_chapter_row(self, chapter_id: str) -> None:
        """A chapter named in the letter: show its row and what was found."""
        if self._row_of(chapter_id) >= 0:
            self._selected, self._selected_checks = chapter_id, None
            self._restore_selection()

    def _set_intended(self, item, check: str, on: bool) -> None:
        """The writer answers a query: it's intended (or takes that back).
        It stops counting, and goes into the editor's brief."""
        from src.ai import editor_pass
        from src.ai import readiness as rd
        if self.project is None or self.report is None:
            return
        spec = rd.REGISTRY.get(check)
        cid = item.chapter_id or (self._selected if self._selected != rd.BOOK_ROW else "")
        editor_pass.set_intended(self.project, item, spec.label if spec else check,
                                 self._titles().get(cid, ""), on)
        # The stored results are kept; only what counts changes.
        for row in list(self.report.chapters) + [self.report]:
            results = (list(row.results.values()) if hasattr(row, "results")
                       else list(row.book_results.values()) + list(row.opening_results.values()))
            for r in results:
                for i in r.items:
                    if i.key == item.key and i.dismissed != on and i.verdict != "cleared":
                        i.dismissed = on
                        r.count = max(0, r.count + (-1 if on else 1))
        self._restore_selection()
        self.status_label.setText(
            "Marked as intended; it goes in your style sheet and the editor's brief. Check "
            "readiness to update the grid." if on
            else "Taken back. Check readiness to update the grid.")
        self._style_sheet_touched("Marked intended in the Critique" if on else
                                  "Taken back in the Critique")

    def _bring_back(self, check: str) -> None:
        """4.3: a toned-down check is shown as before (its counts kept)."""
        from src.data import check_outcomes
        if self.project is None or not check_outcomes.bring_back(self.project, check):
            return
        if self.report is not None:
            self._fill_grid(self.report)
            self._restore_selection()
        self.status_label.setText(f"{check_outcomes.label_of(check)} is back as it was; "
                                  "its counts are kept.")

    def _style_sheet_touched(self, message: str) -> None:
        """4.1: a style sheet line was added or removed; the open editor
        redraws, the Companion's list follows, the project is marked changed."""
        from src.ui.intentional_menu import announce
        source = getattr(self, "_live_source", None)
        ce = getattr(source, "current_chapter_editor", None)
        if ce is not None:
            announce(ce.editor, message)
        elif hasattr(source, "content_changed"):
            source.content_changed.emit()

    def _save_brief(self) -> None:
        """Save the editor's brief (Markdown) where the writer chooses."""
        import os
        from PyQt6.QtWidgets import QFileDialog
        from src.ai import editor_pass
        if self.project is None or self.report is None:
            return
        folder = os.path.dirname(getattr(self.project, "project_path", "") or "") or \
            os.path.expanduser("~")
        name = "".join(c for c in (self.report.name or "manuscript") if c.isalnum() or c in " -_")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the editor's brief",
            os.path.join(folder, f"{name.strip() or 'manuscript'} - editor's brief.md"),
            "Markdown (*.md);;Text (*.txt)")
        if not path:
            return
        try:
            text = editor_pass.brief(self.project, self.report.scope, self.report)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            self.status_label.setText(f"Editor's brief saved: {path}")
        except Exception as e:
            self.status_label.setText(f"Couldn't save the brief: {e}")

    def _letter(self, action: str) -> None:
        """Show the editorial letter, or write it (in the background, 8.2)."""
        from src.ai import editorial_letter
        from src.ui import scorecard_model_run as smr
        from src.ui.background import run_background
        if self.project is None or self.report is None:
            return
        if action == "show" and self.issues.letter:
            self.issues.show_letter(self._titles())
            return
        if getattr(self, "_letter_task", None) is not None:
            return
        project, scope, report = self.project, self.report.scope, self.report
        factory = self.llm_factory if smr.ai_available() else None
        if factory is not None and self.model_where is not None and not self._letter_asked():
            return                                 # L.6: not sent online

        def work(task):
            llm = factory() if factory is not None else None
            task.report("Writing the editorial letter…")
            return editorial_letter.write(llm, project, scope, report)

        def done(letter, error):
            self._letter_task = None
            if error or not letter:
                self.status_label.setText(f"Couldn't write the letter: {error or 'no result'}")
                return
            self.status_label.setText("")
            self.issues.letter = dict(letter, stale=False)
            self.issues.show_letter(self._titles())

        self.status_label.setText("Writing the editorial letter…")
        self._letter_task = run_background(work, done, on_progress=self.status_label.setText,
                                           owner=self, label="editorial letter")

    def _letter_asked(self) -> bool:
        """L.6: on an online model the letter says what it sends and asks
        once (not for a project kept on the writer's own machines, which
        never sends it online). True to go ahead."""
        from src.ai import own_machines as om
        from src.ui import scorecard_model_run as smr
        try:
            where, name = self.model_where()
        except Exception:
            return True
        if where != om.ONLINE or om.kept(self.project):
            return True
        try:
            chapters = len(self._titles())
        except Exception:
            chapters = 0
        return smr.confirm_letter(self, smr.letter_line(self.project, name, chapters))

    def _load_style_sheet(self):
        """The book's style sheet, shown from the Whole manuscript row."""
        try:
            from src.ai import story_ledger
            ledger = story_ledger.for_project(self.project, self.report.scope)
            self.issues.style_sheet = ledger.all_facts()
            self.issues.style_sheet_removed = ledger.removed_facts()
            return ledger
        except Exception:
            self.issues.style_sheet, self.issues.style_sheet_removed = [], []
            return None

    def _change_style_sheet(self, action: str, fact) -> None:
        """The writer rewords, removes or puts back a fact."""
        ledger = self._load_style_sheet()
        if ledger is None:
            return
        cid, quote = fact.get("chapter_id", ""), fact.get("quote", "")
        if action == "edit":
            from PyQt6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getText(
                self, "Reword this fact",
                f"Established by “{quote[:80]}”.\nWho or what, a colon, then the fact:",
                text=f"{fact.get('subject', '')}: {fact.get('fact', '')}")
            subject, _, what = text.partition(":")
            if not ok or not ledger.edit(cid, quote, subject, what):
                return
        elif action == "remove":
            ledger.remove(cid, quote)
        elif action == "restore":
            ledger.restore(cid, quote)
        self._load_style_sheet()
        self.issues.show_style_sheet()
        self.status_label.setText(_say("Style sheet changed. Chapters read against that fact "
                                       "will be read again by the next check with the model."))

    def _mark_row(self, row: int) -> None:
        """The chosen chapter's name in bold on a tint; the others plain.
        Only the two that change are touched, or all of them once after the
        grid is drawn, told to the table together: it measures every row for
        each (SP.7)."""
        t = self.table
        if row == self._marked:
            return
        if self._marked is None:
            model = t.model()
            blocked = model.blockSignals(True)
            try:
                for r in range(t.rowCount()):
                    head = t.verticalHeaderItem(r)
                    if head is not None:
                        self._mark(head, r == row)
            finally:
                model.blockSignals(blocked)
            if t.rowCount():
                model.headerDataChanged.emit(Qt.Orientation.Vertical, 0, t.rowCount() - 1)
        else:
            for r in (self._marked, row):
                head = t.verticalHeaderItem(r) if r >= 0 else None
                if head is not None:
                    self._mark(head, r == row)
        self._marked = row

    @staticmethod
    def _mark(head, chosen: bool) -> None:
        font = head.font()
        font.setBold(chosen)
        head.setFont(font)
        head.setBackground(QColor(PALETTE["primary_tint"]) if chosen else QColor(0, 0, 0, 0))
        head.setForeground(QColor(PALETTE["primary_ink"] if chosen else PALETTE["ink"]))

    def selected_row(self) -> int:
        return self._row_of(self._selected)

    def _chapter_text(self, chapter_id: str) -> Optional[str]:
        texts, _hl = self._live()
        if chapter_id in texts:
            return texts[chapter_id]
        try:
            _scope, ch = self.project.find_chapter_with_scope(chapter_id)
            return ch.content if ch is not None else None
        except Exception:
            return None

    def _fix_cell(self, row: int, col: int) -> None:
        """Double-click: open the chapter with this cell's findings in the
        Companion, the first selected in the text."""
        from src.ui import series_columns                                     # F.13
        if series_columns.is_series(self, col):
            return
        ch = self._row_report(row)
        checks = self._column_checks[col] if 0 <= col < len(self._column_checks) else []
        if ch is None or not checks or not self.issues.request_companion(ch, checks):
            self._select_row(row, checks or None)        # nothing to fix: show the details

    def _choose_row(self, row: int) -> None:
        from src.ai.readiness import BOOK_ROW
        ch = self._row_report(row)
        if ch is not None and ch.chapter_id != BOOK_ROW:
            self.chapter_chosen.emit(ch.scope, ch.chapter_id)


def _info_tip(spec, result) -> str:
    """The tooltip of a cell that is information only, before the kind's words."""
    if getattr(spec, "display", "") == "marks":                         # P.7
        return (f"{spec.label}: ▲ hooked · ▼ may stop. Information, not "
                f"counted.\n{result.message}".strip())
    return f"{spec.label}: information, not counted.\n{result.message}".strip()


def _wrap_to(text: str, fm, width: int) -> List[str]:
    """``text`` broken into lines no wider than ``width`` pixels (a word
    longer than that gets a line of its own)."""
    lines: List[str] = []
    for word in text.split():
        if lines and fm.horizontalAdvance(lines[-1] + " " + word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines or [""]


# ── Wiring into the Critique tab ─────────────────────────────────────────

def _settings():
    from src.ui.ui_kit import _settings as kit_settings
    return kit_settings()


def install_scorecard(grader, layout, setup_groups) -> ScorecardWidget:
    """Put the scorecard at the top of the Critique tab, fold its set-up
    groups into one "Detailed critique" section (closed unless the writer
    left it open), and wire a chapter's row to the detailed critique.
    Every control keeps its object, its signals and its behaviour."""
    first = min(layout.indexOf(g) for g in setup_groups)
    for g in setup_groups:
        layout.removeWidget(g)
    setup = CollapsibleSection(SETUP_TITLE, SETUP_KEY)
    for g in setup_groups:
        setup.body_layout.addWidget(g)
    revise_look.setup_columns(setup, setup_groups)                         # N.8
    try:
        is_open = str(_settings().value(SETUP_KEY, "false")).lower() == "true"
    except Exception:
        is_open = False
    setup.set_open(is_open)
    setup.toggled.connect(lambda _k, collapsed: _remember_setup(not collapsed))
    scorecard = ScorecardWidget()

    def critique_model():       # Book check & long reads, else the Critique's model (L.1)
        from src.ai.task_model import book_llm
        return book_llm(grader._analysis_model_spec())
    scorecard.llm_factory = critique_model

    def critique_maker():       # 8.1b: the Critique's choice read here, the model built on the job's thread
        from src.ai.task_model import book_llm
        spec = grader._analysis_model_spec()
        return lambda: book_llm(spec)
    scorecard.llm_maker = critique_maker

    def model_size():           # the estimate's words follow the model's prompt size (L.3)
        from src.ai.model_profile import book_size
        return book_size(grader._analysis_model_spec())
    scorecard.model_size = model_size

    def model_where():          # L.6: online or at home, and its name, unbuilt
        from src.ai.own_machines import book_model
        return book_model(grader._analysis_model_spec())
    scorecard.model_where = model_where
    scorecard._sync_background()
    layout.insertWidget(first, scorecard)
    layout.insertWidget(first + 1, setup)
    grader.critique_setup = setup

    def point_at(scope, chapter_id, open_setup):
        """Set the detailed critique to this chapter: "Current chapter" when
        it is the one open in Write, else "Selected chapters" with it ticked.
        The writer can still pick as before."""
        try:
            live = getattr(getattr(scorecard._live_source, "current_chapter_editor", None),
                           "chapter", None)
            if getattr(live, "id", None) == chapter_id and not open_setup:
                grader.scope_single_radio.setChecked(True)
            else:
                grader.scope_multi_radio.setChecked(True)
                if getattr(grader.project, "subprojects", None):
                    i = grader.manuscript_combo.findData(scope or "")
                    if i >= 0:
                        grader.manuscript_combo.setCurrentIndex(i)
                grader._populate_chapter_list()
                picker = grader.chapter_picker
                for i in range(picker.count()):
                    item = picker.item(i)
                    item.setSelected(item.data(Qt.ItemDataRole.UserRole + 1) == chapter_id)
            if open_setup:
                setup.set_open(True, quiet=False)
                grader.critique_btn.setFocus()
                grader.status_label.setText(_say("Chapter chosen: pick the reports, then Run "
                                                 "Critique."))
                grader.status_label.setVisible(True)
        except Exception as e:                   # never break the tab
            print(f"[scorecard] could not set the chapter: {e}")

    def open_chapter(scope, chapter_id):
        point_at(scope, chapter_id, True)
    scorecard.chapter_selected.connect(lambda scope, cid: point_at(scope, cid, False))
    scorecard.issues.expand_requested.connect(grader.expand_statement_requested.emit)
    scorecard.chapter_chosen.connect(open_chapter)
    return scorecard


def _remember_setup(is_open: bool) -> None:
    try:
        _settings().setValue(SETUP_KEY, "true" if is_open else "false")
    except Exception:
        pass


def _say(text: str) -> str:
    """The open project's words (F.1); a Novel's text is unchanged."""
    return _say_kind(None, text)
