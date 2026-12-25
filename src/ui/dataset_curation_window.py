"""CreativeOS Dataset Curation: build, clean and export the training and
validation sets (was the Model Training Studio's step 1).

Model training moved to a tool of its own (the writer, 12 Dec 2026,
decision 38). What stays here is everything about the data:

* **Sources:** the rephrase database (default
  ``~/.creativeos/rephrase_history.db``) and its source types; **Add
  data** from local writing, a Writer project, or the corpus library,
  whose sources take a local folder or file, a URL, a Hugging Face
  dataset, a DVC-tracked path, a git repository or an S3 / GCS object
  (``src.data.dataset_sources``).
* **Curation:** presets and recipes, genre and tone scope, the corpus
  filter, every Fix-data tool (quality check, row scrubber, variability
  prune, genre scope, prompt fit, rebuild), the corpus browser, pacing
  and rephrase pairs, deletion of rows and corpora.
* **Readiness:** how many examples each task has against what it needs.
* **Export:** the training set as JSONL (instruction, chat or DPO), and
  with **Hold out a validation set** a second file beside it, split so
  that copies of a row never straddle the two (as training did).

Trained models are listed, tried and deleted in the Local Models Hub.
``src.ui.training_tool_window`` still imports, as a name for this module.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QPushButton, QFileDialog, QMessageBox, QStackedWidget,
    QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QProgressBar,
    QPlainTextEdit, QCheckBox, QListWidget, QListWidgetItem, QDialog,
    QDialogButtonBox, QGroupBox, QAbstractItemView, QScrollArea,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
)

from src.data.rephrase_database import (
    RephraseDatabase, DEFAULT_DB_PATH,
    SOURCE_REPHRASE, SOURCE_CHAT_WRITING, SOURCE_CHAT_GENERAL,
    SOURCE_CORPUS, SOURCE_AGENT,
    SOURCE_WORLDBUILDING, SOURCE_CHARACTER, SOURCE_PLOT, SOURCE_CRITIQUE,
)
from src.ui.ui_kit import PALETTE, TINTS, compact_button, make_main, make_remove, plain, stay_plain  # D.8
from src.ui.fold_log import fold_log  # D.8: the library's log folds on a short screen
from src.ui.ui_kit import (  # U.3b
    fit_to_screen, flow_row, scroll_dialog, short_label, wrap_details)
from src.ui import seen, theme
from src.ui.seen import word_ink

#: The tool's name (the launcher's tile and the window's title).
TITLE = "Dataset Curation"


class _CorpusDashboardWidget(QWidget):
    """Step-1 at-a-glance dashboard.

    Renders the user's current corpus state — row counts, source
    breakdown, quality signals, junk-row estimate — without
    exporting JSONL. Updates instantly after upload / download /
    clean. Includes inline shortcuts to:

      * 🔍 Detailed quality check (full :class:`_CorpusQualityDialog`)
      * 🧹 Clean junk rows (existing retroactive cleaner)
      * ⟳ Refresh

    The widget is intentionally compact: 4 lines of stats + one
    action row. The full quality dialog stays the place for deep
    analysis; this is the "what does my corpus look like RIGHT
    NOW" surface that lives next to the corpus-actions buttons on
    Step 1.

    Stats come from :func:`corpus_quality.compute_db_stats`, which
    queries the DB directly — fast even on 100K-row corpora.
    """

    refresh_requested = pyqtSignal()  # for "🧹 Clean" → refresh-after

    def __init__(self, db_path: Path, parent_window=None):
        super().__init__(parent_window)
        self.db_path = db_path
        self._parent_window = parent_window
        self._build_ui()
        # Initial render uses an "unloaded" placeholder; the
        # caller calls refresh() once Step 1 is fully built.
        self._render_placeholder()

    def _build_ui(self):
        from PyQt6.QtWidgets import QFrame, QGridLayout
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # Frame styled as an inset panel.
        self._panel = QFrame()
        self._panel.setStyleSheet(
            f"QFrame {{ background: {PALETTE['surface_soft']}; "
            f"border: 1px solid {PALETTE['border']}; border-radius: 6px; }}")
        layout = QVBoxLayout(self._panel)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        # Header row.
        header = QHBoxLayout()
        title = QLabel("<b>📊 Corpus Dashboard</b>")
        header.addWidget(title)
        header.addStretch()
        self._refresh_btn = QPushButton("⟳ Refresh")
        self._refresh_btn.setStyleSheet(
            "QPushButton { padding: 2px 8px; font-size: 11px; "
            f"background: transparent; border: 1px solid {PALETTE['border_strong']}; "
            "border-radius: 3px; }")
        self._refresh_btn.setToolTip(
            "Re-scan the training DB. Cheap; safe to click anytime.")
        self._refresh_btn.clicked.connect(self.refresh)
        header.addWidget(self._refresh_btn)
        layout.addLayout(header)

        # Live stats — grid of label-value pairs.
        self._stats_grid = QGridLayout()
        self._stats_grid.setHorizontalSpacing(20)
        self._stats_grid.setVerticalSpacing(2)
        layout.addLayout(self._stats_grid)

        # Source breakdown bar.
        self._source_label = QLabel("")
        self._source_label.setStyleSheet(
            f"color: {PALETTE['ink_soft']}; font-size: 11px; padding-top: 4px;")
        self._source_label.setWordWrap(True)
        layout.addWidget(self._source_label)

        # Junk-row hint — colored to match severity.
        self._junk_hint = QLabel("")
        self._junk_hint.setWordWrap(True)
        self._junk_hint.setVisible(False)
        layout.addWidget(self._junk_hint)

        # Short-source disclosure — informational, not a warning.
        # Hidden by default; rendered when there are short-source
        # rows in the DB so users understand they're expected for
        # certain corpus types.
        self._short_source_hint = QLabel("")
        self._short_source_hint.setWordWrap(True)
        self._short_source_hint.setVisible(False)
        layout.addWidget(self._short_source_hint)

        # Action row — quick shortcuts that share existing dialogs.
        actions = QHBoxLayout()
        self._check_btn = QPushButton("🔍 Detailed quality check")
        self._check_btn.setToolTip(
            "Open the full quality dialog with intent-aware verdict, "
            "sample passages, and (when LLM is configured) AI "
            "opinion. Same dialog that fires when you click Start "
            "Training.")
        self._check_btn.clicked.connect(self._on_check_clicked)
        actions.addWidget(self._check_btn)

        self._clean_btn = QPushButton("🧹 Clean junk rows")
        self._clean_btn.setToolTip(
            "Run the corpus cleaner over the DB — drops boilerplate, "
            "tool-call JSON, page numbers, refusal templates. Backs "
            "up deleted rows. Refreshes the dashboard when done.")
        self._clean_btn.clicked.connect(self._on_clean_clicked)
        actions.addWidget(self._clean_btn)

        actions.addStretch()
        layout.addLayout(actions)

        outer.addWidget(self._panel)

    # ── Public API ────────────────────────────────────────

    def refresh(self):
        """Re-query the DB and re-render. Cheap (single SQLite scan
        plus a 5K-row sample for the junk-rate estimate)."""
        from src.ai.corpus_quality import compute_db_stats
        try:
            stats = compute_db_stats(self.db_path)
        except Exception as e:
            self._render_error(f"Could not read DB: {e}")
            return
        if stats.total_rows == 0:
            self._render_empty()
            return
        self._render_stats(stats)

    # ── Renderers ─────────────────────────────────────────

    def _clear_grid(self):
        while self._stats_grid.count():
            item = self._stats_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _render_placeholder(self):
        self._clear_grid()
        self._stats_grid.addWidget(
            QLabel(f"<i style='color:{word_ink('ink_disabled')}'>"
                   "Click ⟳ Refresh to scan your DB</i>"),
            0, 0, 1, 4)
        self._source_label.setText("")
        self._junk_hint.setVisible(False)
        self._short_source_hint.setVisible(False)

    def _render_empty(self):
        self._clear_grid()
        self._stats_grid.addWidget(
            QLabel(f"<i style='color:{PALETTE['ink_soft']}'>"
                   "Training DB is empty. Upload your writing, "
                   "import a project, or pick corpora from the "
                   "Library.</i>"),
            0, 0, 1, 4)
        self._source_label.setText("")
        self._junk_hint.setVisible(False)
        self._short_source_hint.setVisible(False)

    def _render_error(self, msg: str):
        self._clear_grid()
        self._stats_grid.addWidget(
            QLabel(f"<span style='color:{word_ink('error_ink')}'>"
                   f"{msg}</span>"),
            0, 0, 1, 4)
        self._source_label.setText("")
        self._junk_hint.setVisible(False)
        self._short_source_hint.setVisible(False)

    def _render_stats(self, stats):
        self._clear_grid()

        # The dashboard now shows ONLY the metrics that drive a
        # decision: row count (do I have enough data?), median
        # output length (is this the right length for my intent?),
        # voice-tagged % (will the model learn voice?). DB size and
        # other diagnostics moved to the footer hint below — useful
        # but not load-bearing.
        voice_pct = (stats.n_voice_tagged / stats.total_rows * 100.0
                     if stats.total_rows else 0)
        size_str = (f"{stats.db_size_kb / 1024:.1f} MB"
                    if stats.db_size_kb >= 1024
                    else f"{stats.db_size_kb} KB")

        self._stats_grid.addWidget(
            QLabel(f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
                   "Rows</span>"), 0, 0)
        self._stats_grid.addWidget(
            QLabel(f"<b style='font-size:16px;'>"
                   f"{stats.total_rows:,}</b>"
                   f" <span style='color:{word_ink('ink_disabled')};font-size:11px;'>"
                   f"in {size_str}</span>"),
            1, 0)

        self._stats_grid.addWidget(
            QLabel(f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
                   "Median output</span>"), 0, 1)
        self._stats_grid.addWidget(
            QLabel(f"<b style='font-size:16px;'>"
                   f"{stats.median_output_chars}</b>"
                   f" <span style='color:{word_ink('ink_disabled')};font-size:11px;'>"
                   f"chars</span>"),
            1, 1)

        self._stats_grid.addWidget(
            QLabel(f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
                   "Voice-tagged</span>"), 0, 2)
        self._stats_grid.addWidget(
            QLabel(f"<b style='font-size:16px;'>{voice_pct:.0f}%</b>"
                   f" <span style='color:{word_ink('ink_disabled')};font-size:11px;'>"
                   f"({stats.n_voice_tagged:,} rows)</span>"),
            1, 2)

        # Source breakdown.
        if stats.by_source:
            parts = []
            for st, n in sorted(stats.by_source.items(),
                                 key=lambda kv: -kv[1]):
                pct = n / stats.total_rows * 100.0
                parts.append(f"<b>{st}</b>: "
                             f"{n:,} <span style='color:{word_ink('ink_disabled')};'>"
                             f"({pct:.0f}%)</span>")
            self._source_label.setText(
                "Source breakdown: " + " · ".join(parts))
        else:
            self._source_label.setText("")

        # Junk-row hint with severity coloring.
        if stats.n_likely_junk > 0:
            if stats.junk_pct >= 5:
                color, bg = word_ink('error_ink'), PALETTE['error_tint']
                tone = ("⚠ Significant junk in your DB. "
                        "Run the cleaner before training.")
            elif stats.junk_pct >= 1:
                color, bg = word_ink('warning_ink'), PALETTE['warning_tint']
                tone = ("Some boilerplate / metadata-only rows "
                        "detected. Consider cleaning.")
            else:
                color, bg = word_ink('success_ink'), PALETTE['success_tint']
                tone = ("Mostly clean — a small fraction looks "
                        "like junk.")
            self._junk_hint.setText(
                f"<span style='color:{color}'>"
                f"~{stats.n_likely_junk:,} likely-junk rows "
                f"({stats.junk_pct:.1f}% of total) — {tone}"
                f"</span>")
            self._junk_hint.setStyleSheet(
                f"background: {bg}; "
                f"border-radius: 3px; padding: 4px 8px; "
                f"font-size: 11px; margin-top: 2px;")
            self._junk_hint.setVisible(True)
        else:
            self._junk_hint.setVisible(False)

        # Short-source disclosure. Many ingestion paths legitimately
        # produce short source_text — Wikipedia movie plots use
        # title→plot pairs, sentence-level splits use a one-sentence
        # opener. Surface the count + an explanation so users don't
        # mistake it for a bug.
        if stats.n_short_source > 0:
            short_pct = stats.n_short_source / stats.total_rows * 100.0
            corpus_rows = stats.by_source.get("corpus", 0)
            short_pct_of_corpus = (
                stats.n_short_source / corpus_rows * 100.0
                if corpus_rows else 0)
            self._short_source_hint.setText(
                f"<span style='color:{PALETTE['ink']};'>"
                f"<b>ℹ {stats.n_short_source:,}</b> corpus rows have "
                f"a short source ({short_pct_of_corpus:.0f}% of "
                f"corpus) — typical for title→plot datasets and "
                f"opener-sentence splits. The trainer wraps these "
                f"in the right prompt template at training time."
                f"</span>")
            self._short_source_hint.setStyleSheet(
                f"background: {PALETTE['info_tint']}; "
                f"border-left: 3px solid {PALETTE['info']}; "
                "border-radius: 3px; padding: 4px 8px; "
                "font-size: 11px; margin-top: 2px;")
            self._short_source_hint.setVisible(True)
        else:
            self._short_source_hint.setVisible(False)

    # ── Action handlers (delegate to parent window) ───────

    def _on_check_clicked(self):
        if self._parent_window is not None and hasattr(
                self._parent_window, "_open_corpus_quality_check"):
            self._parent_window._open_corpus_quality_check()

    def _on_clean_clicked(self):
        if self._parent_window is not None and hasattr(
                self._parent_window, "_open_clean_corpus_dialog"):
            self._parent_window._open_clean_corpus_dialog()
        # Refresh after the cleaner closes — it deletes rows so the
        # dashboard's stats are stale.
        self.refresh()


class _CorpusQualityWorker(QThread):
    """Run the LLM-based quality assessment off the UI thread.

    The deterministic stats + verdict are computed synchronously
    (cheap — one pass over the JSONL); the LLM verdict can take
    10-30s on a slow API or local model, so it runs in a worker
    and the dialog appends the result when ready.
    """
    finished_ok = pyqtSignal(object)  # Verdict
    failed = pyqtSignal(str)

    def __init__(self, *,
                 stats,
                 intent: str,
                 llm_generate,
                 parent=None):
        super().__init__(parent)
        self.stats = stats
        self.intent = intent
        self.llm_generate = llm_generate

    def run(self):  # noqa: D401 — Qt slot
        try:
            from src.ai.corpus_quality import llm_verdict
            v = llm_verdict(
                self.stats,
                intent=self.intent,
                llm_generate=self.llm_generate)
            self.finished_ok.emit(v)
        except Exception as e:
            self.failed.emit(str(e))


class _CorpusQualityDialog(QDialog):
    """Pre-training corpus quality gate.

    Shown right after the dataset is exported and BEFORE the
    trainer kicks off. Renders stats, sample passages, and a
    deterministic verdict immediately; can also fetch an LLM
    opinion in the background (if a configured LLM is available).

    Returns one of:
      * ``QDialog.Accepted`` — user clicked Continue, training proceeds.
      * ``QDialog.Rejected`` — user clicked Cancel.

    Side effects:
      * Clean Now button opens the existing 🧹 retroactive cleaner.
        The dialog stays open; once the cleaner finishes, the user
        can re-run the quality scan via the Re-scan button.
    """

    # Custom return code so callers can route back to the cleaner
    # flow without re-prompting. Qt's standard accept/reject are
    # binary; we add a third "user wants to clean first" path.
    CLEAN_REQUESTED = 1000

    def __init__(self, *,
                 jsonl_path: Path,
                 intent: str,
                 selected_genres,
                 selected_tones,
                 llm_generate=None,
                 parent=None):
        super().__init__(parent)
        self.jsonl_path = jsonl_path
        self.intent = intent
        self.selected_genres = list(selected_genres or [])
        self.selected_tones = list(selected_tones or [])
        self.llm_generate = llm_generate
        self._llm_worker: Optional[_CorpusQualityWorker] = None

        self.setWindowTitle("Pre-training corpus quality check")
        self.setMinimumSize(720, 640)
        self._build_ui()
        scroll_dialog(self, 720, 640)          # fits a small screen (U.3b)
        self._run_scan()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        title = QLabel("<b>Pre-training corpus quality check</b>")
        title_font = title.font()
        title_font.setPointSize(13)
        title.setFont(title_font)
        layout.addWidget(title)
        intro = QLabel(
            "What's about to be trained on. Address any concerns "
            "before spending GPU time — or hit 'Continue Anyway' if "
            "you know what you're doing.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']};")
        layout.addWidget(intro)

        # Tabs: overview (verdict + samples for the SELECTED corpus
        # mix) vs. By genre / By corpus (whole-DB breakdowns the
        # user can use to spot lopsided distributions). The
        # breakdowns lazy-load on first tab click — they iterate
        # the full DB so we avoid the cost when the user doesn't
        # open the tab.
        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self._loaded_genre_tab = False
        self._loaded_corpus_tab = False
        layout.addWidget(self.tabs, 1)

        # ── Tab 1: Overview ──
        overview = QWidget()
        ov_layout = QVBoxLayout(overview)
        ov_layout.setSpacing(8)

        self.stats_label = QLabel("Scanning…")
        self.stats_label.setWordWrap(True)
        self.stats_label.setStyleSheet(
            f"background: {PALETTE['surface_muted']}; border-radius: 4px; "
            "padding: 10px; font-family: monospace; font-size: 11px;")
        self.stats_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        ov_layout.addWidget(self.stats_label)

        self.det_label = QLabel("")
        self.det_label.setWordWrap(True)
        ov_layout.addWidget(self.det_label)

        self.llm_label = QLabel("")
        self.llm_label.setWordWrap(True)
        ov_layout.addWidget(self.llm_label)

        self.llm_btn = QPushButton("🤖 Get AI opinion")
        self.llm_btn.setToolTip(
            "Ask the configured LLM to review the corpus and give "
            "an honest assessment. Falls back gracefully if no LLM "
            "is configured.")
        self.llm_btn.clicked.connect(self._on_request_llm_opinion)
        ov_layout.addWidget(self.llm_btn)

        ov_layout.addWidget(QLabel("<b>Sample passages</b>"))
        self.samples_view = QPlainTextEdit()
        self.samples_view.setReadOnly(True)
        self.samples_view.setStyleSheet(
            "font-family: monospace; font-size: 10px; "
            f"background: {PALETTE['surface_soft']}; color: {PALETTE['ink']};")
        self.samples_view.setMaximumHeight(180)
        ov_layout.addWidget(self.samples_view)
        ov_layout.addStretch()
        self.tabs.addTab(overview, "Overview")

        # ── Tab 2: By genre ──
        self.genre_tab = self._build_breakdown_tab(
            placeholder="Click to compute per-genre metrics for "
                        "the whole DB. Iterates every row so it "
                        "may take a few seconds on a big corpus.",
            columns=["Genre", "Rows", "Median output (chars)",
                     "Voice-tagged"])
        self.tabs.addTab(self.genre_tab["widget"], "By genre")

        # ── Tab 3: By corpus ──
        self.corpus_tab = self._build_breakdown_tab(
            placeholder="Click to compute per-corpus metrics. "
                        "Identifies each ingested catalog corpus, "
                        "upload, or project import and reports row "
                        "count, median output length, and "
                        "short-source % (a leading indicator of a "
                        "bad ingest).",
            columns=["Corpus", "Kind", "Rows",
                     "Median output (chars)", "Short source %"])
        self.tabs.addTab(self.corpus_tab["widget"], "By corpus")

        # Action row.
        actions = QHBoxLayout()
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self.cancel_btn)

        self.clean_btn = QPushButton("🧹 Clean corpora first")
        self.clean_btn.setToolTip(
            "Run the corpus cleaner over your DB (drops boilerplate, "
            "tool-call JSON, page numbers, etc.). After cleaning, "
            "this dialog re-opens with fresh stats.")
        self.clean_btn.clicked.connect(self._on_clean_first)
        actions.addWidget(self.clean_btn)

        self.rescan_btn = QPushButton("⟳ Re-scan")
        self.rescan_btn.setToolTip(
            "Re-run the deterministic stats — useful after you've "
            "cleaned the corpus or changed something else "
            "external to this dialog.")
        self.rescan_btn.clicked.connect(self._run_scan)
        actions.addWidget(self.rescan_btn)

        actions.addStretch()

        self.continue_btn = QPushButton("▶ Continue Anyway")
        self.continue_btn.clicked.connect(self.accept)
        actions.addWidget(self.continue_btn)
        layout.addLayout(actions)

    def _build_breakdown_tab(self, *, placeholder: str,
                             columns: List[str]) -> Dict[str, Any]:
        """Build a "By genre" / "By corpus" tab — placeholder + table.

        Returns a dict with the wrapper widget, the inner table, and
        the placeholder label so the load callback can swap them.
        """
        wrap = QWidget()
        wrap_layout = QVBoxLayout(wrap)

        ph = QLabel(placeholder)
        ph.setWordWrap(True)
        ph.setStyleSheet(
            f"color:{PALETTE['ink']};background:{PALETTE['surface_muted']};border-radius:6px;"
            "padding:12px;")
        wrap_layout.addWidget(ph)

        table = QTableWidget(0, len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive)
        table.setSortingEnabled(True)
        table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setVisible(False)
        wrap_layout.addWidget(table, 1)

        return {"widget": wrap, "table": table, "placeholder": ph}

    def _on_tab_changed(self, idx: int):
        # Lazy-load per-genre / per-corpus metrics on first view.
        # ``compute_stats`` / quality scan run on the JSONL we
        # already exported; the breakdown helpers iterate the full
        # SQLite DB and take a second or two on a big corpus, so we
        # only pay that cost when the user opens the tab.
        text = self.tabs.tabText(idx)
        if text == "By genre" and not self._loaded_genre_tab:
            self._load_genre_tab()
            self._loaded_genre_tab = True
        elif text == "By corpus" and not self._loaded_corpus_tab:
            self._load_corpus_tab()
            self._loaded_corpus_tab = True

    def _resolve_db_path(self) -> Optional[Path]:
        """Find the parent window's DB path.

        The dialog is opened from TrainingToolWindow which exposes
        ``db_path``; we walk up the parent chain to find it. Returns
        None if unreachable (defensive — shouldn't happen in normal
        flow but the dialog can in theory be opened headless).
        """
        p = self.parent()
        while p is not None:
            if hasattr(p, "db_path"):
                return p.db_path
            p = p.parent() if hasattr(p, "parent") else None
        return None

    def _load_genre_tab(self):
        from PyQt6.QtWidgets import QApplication
        db_path = self._resolve_db_path()
        if db_path is None:
            self.genre_tab["placeholder"].setText(
                "Could not locate training DB.")
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            db = RephraseDatabase(db_path)
            metrics = db.per_genre_metrics()
        except Exception as e:
            self.genre_tab["placeholder"].setText(
                f"Failed: {e}")
            return
        finally:
            QApplication.restoreOverrideCursor()

        table = self.genre_tab["table"]
        table.setRowCount(len(metrics))
        # Sorting is enabled — we set numeric items via setData so
        # column sorts are correct rather than lexicographic.
        from PyQt6.QtCore import Qt as _Qt
        table.setSortingEnabled(False)
        for i, m in enumerate(metrics):
            table.setItem(i, 0, QTableWidgetItem(m["genre"]))
            it = QTableWidgetItem()
            it.setData(_Qt.ItemDataRole.DisplayRole, m["rows"])
            table.setItem(i, 1, it)
            it = QTableWidgetItem()
            it.setData(_Qt.ItemDataRole.DisplayRole,
                       m["median_output_chars"])
            table.setItem(i, 2, it)
            it = QTableWidgetItem()
            it.setData(_Qt.ItemDataRole.DisplayRole, m["voice_tagged"])
            table.setItem(i, 3, it)
        table.setSortingEnabled(True)
        # Sort by row count descending — the most-populated genres
        # are the most actionable.
        table.sortItems(1, _Qt.SortOrder.DescendingOrder)
        self.genre_tab["placeholder"].setVisible(False)
        table.setVisible(True)

    def _load_corpus_tab(self):
        from PyQt6.QtWidgets import QApplication
        db_path = self._resolve_db_path()
        if db_path is None:
            self.corpus_tab["placeholder"].setText(
                "Could not locate training DB.")
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            db = RephraseDatabase(db_path)
            metrics = db.per_corpus_metrics()
        except Exception as e:
            self.corpus_tab["placeholder"].setText(
                f"Failed: {e}")
            return
        finally:
            QApplication.restoreOverrideCursor()

        table = self.corpus_tab["table"]
        table.setRowCount(len(metrics))
        from PyQt6.QtCore import Qt as _Qt
        table.setSortingEnabled(False)
        for i, m in enumerate(metrics):
            table.setItem(i, 0, QTableWidgetItem(m["label"]))
            table.setItem(i, 1, QTableWidgetItem(m["kind"]))
            it = QTableWidgetItem()
            it.setData(_Qt.ItemDataRole.DisplayRole, m["rows"])
            table.setItem(i, 2, it)
            it = QTableWidgetItem()
            it.setData(_Qt.ItemDataRole.DisplayRole,
                       m["median_output_chars"])
            table.setItem(i, 3, it)
            it = QTableWidgetItem()
            # Format short-source as an int 0-100 so the column
            # sorts numerically, with the % suffix in the display.
            it.setData(_Qt.ItemDataRole.DisplayRole,
                       round(m["short_source_pct"], 1))
            table.setItem(i, 4, it)
        table.setSortingEnabled(True)
        table.sortItems(2, _Qt.SortOrder.DescendingOrder)
        self.corpus_tab["placeholder"].setVisible(False)
        table.setVisible(True)

    # ── Behaviour ────────────────────────────────────────

    def _run_scan(self):
        """Compute stats + render. Cheap — runs synchronously."""
        from src.ai.corpus_quality import (
            compute_stats, deterministic_verdict, sample_passages,
        )
        try:
            stats = compute_stats(
                self.jsonl_path,
                selected_genres=self.selected_genres,
                selected_tones=self.selected_tones,
                n_samples=5)
        except Exception as e:
            self.stats_label.setText(
                f"<span style='color:{word_ink('error_ink')}'>Could not scan: {e}</span>")
            return
        self._stats = stats
        self.stats_label.setText(self._render_stats(stats))
        verdict = deterministic_verdict(stats, intent=self.intent)
        self._render_verdict(verdict, target=self.det_label,
                              label="Deterministic verdict")
        # Auto-set Continue button styling based on severity.
        if verdict.severity == "fail":
            plain(self.continue_btn, 13, "6px 14px")
            self.cancel_btn.setDefault(True)
        elif verdict.severity == "warn":
            plain(self.continue_btn, 13, "6px 14px")
        else:
            make_main(self.continue_btn, pad="6px 14px", bold=True)
            self.continue_btn.setDefault(True)

        # Render samples.
        samples = sample_passages(stats, n=5)
        if not samples:
            self.samples_view.setPlainText(
                "(no samples — corpus is empty)")
        else:
            # Render with clear, framed sections so users don't
            # mistake the prompt template ("Continue this passage…")
            # for actual corpus content. The instruction text is
            # what the trainer wraps around your data; the model's
            # target is the assistant block.
            blocks = []
            for i, s in enumerate(samples):
                blocks.append(
                    f"╔═══ Sample {i+1} of {len(samples)} ═══\n"
                    f"║ ↓ what the trainer SHOWS the model "
                    f"(prompt template + your text)\n"
                    f"╠══════════════════════════════════\n"
                    f"{s['user'][:300]}\n"
                    f"╠══ ↓ what the model LEARNS to produce "
                    f"(your prose)\n╠══════════════════════════════════\n"
                    f"{s['assistant'][:400]}\n"
                    f"╚══════════════════════════════════")
            self.samples_view.setPlainText("\n\n".join(blocks))

    def _render_stats(self, stats) -> str:
        sources = ", ".join(
            f"{k}={v}" for k, v in sorted(stats.by_source.items()))
        lines = [
            f"Rows:                {stats.n_rows}",
            f"Source breakdown:    {sources or '(none)'}",
            f"Median user chars:   {stats.median_user_len}",
            f"Median output chars: {stats.median_output_len}  "
            f"(p10={stats.p10_output_len}, p90={stats.p90_output_len})",
            f"Vocab diversity:     {stats.type_token_ratio:.3f}  "
            f"(type-token ratio)",
            f"Unique openers:      "
            f"{stats.pct_unique_openers:.1f}%  "
            f"({stats.n_unique_openers}/"
            f"{stats.n_unique_openers + stats.n_duplicate_openers})",
            f"Voice-tagged rows:   {stats.n_voice_tagged}",
        ]
        if stats.pct_too_short:
            lines.append(
                f"Too-short outputs:   {stats.pct_too_short:.1f}%")
        if stats.pct_too_long:
            lines.append(
                f"Too-long outputs:    {stats.pct_too_long:.1f}%")
        if stats.pct_matching_genres is not None:
            lines.append(
                f"Genre tag match:     "
                f"{stats.pct_matching_genres:.0f}%")
        if stats.pct_matching_tones is not None:
            lines.append(
                f"Tone tag match:      "
                f"{stats.pct_matching_tones:.0f}%")
        return "\n".join(lines)

    def _render_verdict(self, verdict, *, target, label: str):
        # The verdict's own colour (Verdict.color), by the theme's name for it (LF.20).
        colour = theme.color({"pass": "kind-wordy", "warn": "warning_ink", "fail": "error-text-strong"}.get(
            verdict.severity, "ink_faint"))
        body = (f"<div style='border-left: 4px solid {colour}; "
                f"padding: 8px 12px; background: {PALETTE['surface_soft']}; "
                f"margin-top: 6px;'>"
                f"<div style='font-weight: bold; color: {colour};'>"
                f"{verdict.emoji} {label}: {verdict.severity.upper()}"
                f"</div>"
                f"<div style='margin: 6px 0;'>{verdict.summary}</div>")
        if verdict.reasons:
            body += "<div><b>Reasons:</b><ul style='margin: 4px 0;'>"
            for r in verdict.reasons:
                body += f"<li>{r}</li>"
            body += "</ul></div>"
        if verdict.suggestions:
            body += "<div><b>Suggestions:</b><ul style='margin: 4px 0;'>"
            for s in verdict.suggestions:
                body += f"<li>{s}</li>"
            body += "</ul></div>"
        body += "</div>"
        target.setText(body)

    def _on_request_llm_opinion(self):
        if self.llm_generate is None:
            self.llm_label.setText(
                f"<i style='color:{PALETTE['ink_soft']};'>No LLM configured — "
                "deterministic verdict only.</i>")
            return
        if self._llm_worker is not None and self._llm_worker.isRunning():
            return
        self.llm_btn.setEnabled(False)
        self.llm_label.setText(
            f"<i style='color:{PALETTE['ink_soft']};'>Asking the configured LLM "
            "for an honest review…</i>")
        self._llm_worker = _CorpusQualityWorker(
            stats=self._stats,
            intent=self.intent,
            llm_generate=self.llm_generate,
            parent=self)
        self._llm_worker.finished_ok.connect(self._on_llm_done)
        self._llm_worker.failed.connect(self._on_llm_failed)
        self._llm_worker.start()

    def _on_llm_done(self, verdict):
        self.llm_btn.setEnabled(True)
        self.llm_btn.setText("🤖 Re-ask AI")
        self._render_verdict(verdict, target=self.llm_label,
                              label="LLM verdict")

    def _on_llm_failed(self, msg: str):
        self.llm_btn.setEnabled(True)
        self.llm_label.setText(
            f"<span style='color:{word_ink('warning_ink')};'>LLM verdict failed: "
            f"{msg}</span>")

    def _on_clean_first(self):
        """User wants to clean before training. Close the dialog
        with the custom CLEAN_REQUESTED code so the caller knows
        to open the cleaner instead of just cancelling."""
        self.done(self.CLEAN_REQUESTED)


class _TileButton(QWidget):
    """Clickable tile widget — a QFrame styled like a card with a
    bold title row and a gray subtitle row.

    QPushButton doesn't render HTML in its label, so we can't use it
    when we want a two-tone (bold-title + gray-subtitle) tile. Custom
    widget = QFrame + two QLabels + mousePressEvent.
    """
    clicked = pyqtSignal(str)  # carries the tile's key

    def __init__(self, key: str, emoji: str,
                 title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self._key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "_TileButton {"
            f" border: 1px solid {PALETTE['border_strong']}; border-radius: 8px;"
            f" background-color: {PALETTE['surface']};"
            "}"
            "_TileButton:hover {"
            f" background-color: {PALETTE['surface_muted']};"
            f" border: 1px solid {PALETTE['primary']};"
            "}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(2)
        title_lbl = QLabel(f"{emoji}  {title}")
        title_lbl.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{PALETTE['ink']};"
            "background:transparent;border:0;")
        sub_lbl = QLabel(subtitle)
        sub_lbl.setStyleSheet(
            f"font-size:11px;color:{PALETTE['ink_soft']};"
            "background:transparent;border:0;")
        sub_lbl.setWordWrap(True)
        lay.addWidget(title_lbl)
        lay.addWidget(sub_lbl)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._key)
        super().mousePressEvent(event)


class _ChoiceTileDialog(QDialog):
    """Generic "pick one of these actions" dialog.

    Replaces a row of N buttons with one entry-point button that
    opens this dialog and shows N tiles — each tile is a bold
    title + one-line gray subtitle + clickable card. Picking a
    tile closes the dialog and stores its key; the caller reads
    :meth:`chosen_key` and routes to the matching handler.

    Used by the Step 1 simplification to fold:
      * Upload Local / Import Project / Open Library → "Add Data"
      * Check / Clean / Scrub / Prune / Rebuild     → "Fix Data"

    Tiles are passed as ``(key, emoji, title, subtitle)`` tuples
    so adding a fourth source or a sixth fix tool is a one-line
    change at the call site rather than a new dialog class.
    """

    def __init__(self, *, window_title: str, intro: str,
                 tiles, parent=None):
        super().__init__(parent)
        self.setWindowTitle(window_title)
        self.setMinimumSize(560, 120 + len(tiles) * 70)
        self._chosen_key: str = ""
        self._build_ui(intro, tiles)

    def _build_ui(self, intro, tiles):
        layout = QVBoxLayout(self)

        if intro:
            head = QLabel(intro)
            head.setWordWrap(True)
            head.setStyleSheet(f"color:{PALETTE['ink_soft']};padding-bottom:6px;")
            layout.addWidget(head)

        for key, emoji, title, subtitle in tiles:
            tile = _TileButton(key, emoji, title, subtitle, parent=self)
            tile.clicked.connect(self._pick)
            layout.addWidget(tile)

        layout.addStretch()
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()
        cancel_btn = stay_plain(QPushButton("Cancel"))  # S.1: Enter's, drawn plain
        cancel_btn.clicked.connect(self.reject)
        cancel_row.addWidget(cancel_btn)
        layout.addLayout(cancel_row)

    def _pick(self, key: str):
        self._chosen_key = key
        self.accept()

    def chosen_key(self) -> str:
        return self._chosen_key


class _GenreScopeWidget(QWidget):
    """Inherited-with-refine genre scope picker.

    Used by both the Fix Data picker and the Audit dialog so the
    UX is consistent across them. Layout:

      * **Summary line** at top — "Scope: Horror + Gothic (auto-
        included)". Reflects the *current* scope, including any
        refinements the user has made.
      * **✏ Refine…** toggle button — reveals/hides a checkbox
        grid below. Hidden by default so the most common case
        (just use Step 1's picks) is one click away.
      * **Checkbox grid** (collapsible) — pre-checked from the
        initial scope. Ticking/unticking updates the summary
        immediately.

    The widget owns the current scope state; callers query via
    :meth:`current_scope`. ``initial_scope`` is the list inherited
    from Step 1 (or empty for "all genres"); used both as the
    starting state of the checkbox grid AND as the wording cue
    for the summary ("Scope from the main page" vs "Refined scope").
    """
    scope_changed = pyqtSignal()  # emitted on any tick change

    def __init__(self, initial_scope=None, parent=None):
        super().__init__(parent)
        self._scope = list(initial_scope or [])
        self._inherited = list(initial_scope or [])
        self._expanded = False
        self._genre_checkboxes: dict = {}
        self._build_ui()

    def _build_ui(self):
        from PyQt6.QtWidgets import QFrame, QGridLayout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Summary line — always visible.
        self._summary_label = QLabel(self._format_summary())
        self._summary_label.setWordWrap(True)
        self._summary_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;"
            f"padding:8px 10px;color:{PALETTE['ink']};font-size:11px;")
        layout.addWidget(self._summary_label)

        # Refine toggle row.
        refine_row = QHBoxLayout()
        refine_row.setContentsMargins(0, 0, 0, 0)
        self._refine_btn = QPushButton("✏ Refine scope…")
        self._refine_btn.setStyleSheet(
            "QPushButton { padding: 4px 10px; border-radius: 4px;"
            f" background: transparent; color: {word_ink('info')};"
            f" border: 1px solid {PALETTE['border_strong']}; font-size: 11px; }}"
            f"QPushButton:hover {{ background: {PALETTE['primary_tint']}; }}")
        self._refine_btn.clicked.connect(self._toggle_grid)
        refine_row.addWidget(self._refine_btn)
        refine_row.addStretch()
        layout.addLayout(refine_row)

        # Hidden-by-default genre grid.
        self._grid_frame = QFrame()
        self._grid_frame.setStyleSheet(
            f"QFrame {{ background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};"
            " border-radius:6px; padding:8px; }")
        grid_lay = QVBoxLayout(self._grid_frame)
        grid_lay.setContentsMargins(8, 6, 8, 6)
        grid_hint = QLabel(
            f"<span style='color:{PALETTE['ink_soft']};font-size:10px;'>"
            "Pre-checked from your main-page picks. Tick to add a "
            "genre, untick to remove. Sibling genres still auto-"
            "include in the result (western pulls in frontier, "
            "horror pulls in gothic, etc.)."
            "</span>")
        grid_hint.setWordWrap(True)
        grid_lay.addWidget(grid_hint)
        try:
            from src.data.genres import GENRES, display_name
            grid = QGridLayout()
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(2)
            for i, key in enumerate(sorted(GENRES.keys())):
                cb = QCheckBox(display_name(key))
                cb.setStyleSheet("font-size:11px;")
                cb.setChecked(key in self._scope)
                cb.toggled.connect(
                    lambda checked, k=key: self._on_tick(k, checked))
                self._genre_checkboxes[key] = cb
                grid.addWidget(cb, i // 4, i % 4)
            grid_lay.addLayout(grid)
        except Exception as e:
            grid_lay.addWidget(QLabel(f"(genre list unavailable: {e})"))

        # Commit row inside the grid frame: Reset (only meaningful
        # when the user has changed something away from the inherited
        # scope) + Apply (always present; collapses the grid and
        # flashes a brief "Applied" confirmation in the summary).
        commit_row = QHBoxLayout()
        commit_row.setContentsMargins(0, 4, 0, 0)
        self._reset_btn = QPushButton("↺ Reset to the main page's picks")
        self._reset_btn.setStyleSheet(
            "QPushButton { padding: 4px 10px; border-radius: 4px;"
            f" background: transparent; color: {PALETTE['ink_soft']};"
            f" border: 1px solid {PALETTE['border_strong']}; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {PALETTE['ink']};"
            f" background: {PALETTE['surface_muted']}; }}"
            f"QPushButton:disabled {{ color: {seen.GREY_OUT};"
            f" border-color: {PALETTE['surface_muted']}; }}")
        self._reset_btn.clicked.connect(self._reset_to_inherited)
        self._reset_btn.setEnabled(False)
        commit_row.addWidget(self._reset_btn)
        commit_row.addStretch()
        self._apply_btn = QPushButton("✓ Apply refinement")
        make_main(self._apply_btn, pad="5px 14px", size=11, bold=True)
        self._apply_btn.clicked.connect(self._apply_and_collapse)
        commit_row.addWidget(self._apply_btn)
        grid_lay.addLayout(commit_row)

        self._grid_frame.setVisible(False)
        layout.addWidget(self._grid_frame)

    def _toggle_grid(self):
        self._expanded = not self._expanded
        self._grid_frame.setVisible(self._expanded)
        self._refine_btn.setText(
            "▴ Hide refine" if self._expanded else "✏ Refine scope…")

    def _on_tick(self, key: str, checked: bool):
        if checked and key not in self._scope:
            self._scope.append(key)
        elif not checked and key in self._scope:
            self._scope.remove(key)
        self._summary_label.setText(self._format_summary())
        # Reset is only meaningful when the user has actually
        # diverged from their inherited Step 1 picks.
        if hasattr(self, "_reset_btn"):
            self._reset_btn.setEnabled(
                sorted(self._scope) != sorted(self._inherited))
        self.scope_changed.emit()

    def _reset_to_inherited(self):
        """Restore the scope to the inherited Step 1 picks. Re-syncs
        every checkbox so the grid visibly reverts in one click."""
        self._scope = list(self._inherited)
        for key, cb in self._genre_checkboxes.items():
            # blockSignals so per-tick handler doesn't re-fire while
            # we're bulk-resetting.
            cb.blockSignals(True)
            cb.setChecked(key in self._scope)
            cb.blockSignals(False)
        self._summary_label.setText(self._format_summary())
        self._reset_btn.setEnabled(False)
        self.scope_changed.emit()

    def _apply_and_collapse(self):
        """Explicit commit affordance: collapse the grid and flash a
        brief "Applied" confirmation in the summary so the user sees
        the action took. The scope itself is applied live as ticks
        change; this button is the explicit "I'm done refining"
        moment so users have a clear commit gesture."""
        self._toggle_grid()  # closes the grid
        # Briefly prepend "✓ Applied — " to the summary, then revert
        # after 1.5 s. Cheap visual confirmation.
        original = self._format_summary()
        self._summary_label.setText(
            f"<span style='color:{word_ink('success')};'>✓ Applied — </span>" + original)
        try:
            QTimer.singleShot(
                1500,
                lambda: self._summary_label.setText(self._format_summary()))
        except Exception:
            self._summary_label.setText(original)

    def _format_summary(self) -> str:
        from src.data.genres import (
            display_name, expand_with_ancillaries,
        )
        if not self._scope:
            return ("<b>Scope:</b> all genres "
                    f"<span style='color:{PALETTE['ink_soft']};'>"
                    "(no genre ticks; runs on the full DB)</span>")
        expanded = sorted(expand_with_ancillaries(set(self._scope)))
        added = [g for g in expanded if g not in self._scope]
        names = ", ".join(display_name(g) for g in sorted(self._scope))
        # Heading wording reflects whether the scope is still the
        # inherited one or the user has refined it.
        if sorted(self._scope) == sorted(self._inherited):
            heading = ("Scope from the main page" if self._inherited
                       else "Scope")
        else:
            heading = "Refined scope"
        ancillary_note = ""
        if added:
            added_names = ", ".join(display_name(g) for g in added)
            ancillary_note = (
                f"<br><span style='color:{PALETTE['ink_soft']};'>"
                f"+ auto-included sibling genres: "
                f"{added_names}</span>")
        # Always make the fuzzy keep-craft escape visible so users
        # know plot/theory/instructional documents survive the
        # genre filter regardless of their tagged genre.
        craft_note = (
            f"<br><span style='color:{PALETTE['ink_soft']};'>"
            f"+ craft / theory / instructional documents kept "
            f"regardless of genre tag (auto-detected)"
            f"</span>")
        return f"<b>{heading}:</b> {names}{ancillary_note}{craft_note}"

    def current_scope(self) -> list:
        return list(self._scope)


class _FixDataPickerDialog(QDialog):
    """Fix Data tile picker.

    Inherits the genre scope from Step 1 (the user has already
    ticked their target genres there) and surfaces it as a single
    line at the top — no second checkbox grid to fill in. If they
    want a different scope, they go change the Step 1 picks and
    re-open this dialog: Step 1 stays the single source of truth
    for genre selection.

    Same tile pattern as :class:`_ChoiceTileDialog`. The chosen
    scope and chosen tile key are both exposed so the caller can
    route the scope down to the underlying handler (today the
    Audit tool honours it; other tools operate DB-wide).
    """

    def __init__(self, *, tiles, current_genres=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Fix training data")
        # Default to a comfortable size on a typical laptop; min
        # height stays small so a tall content area scrolls instead
        # of pushing Cancel off-screen on smaller displays.
        fit_to_screen(self, 620, 600)          # opens within the screen (U.3b)
        self.setMinimumSize(560, 360)
        self._chosen_key: str = ""
        self._scope_widget: Optional[_GenreScopeWidget] = None
        self._build_ui(tiles, current_genres or [])

    def _build_ui(self, tiles, current_genres):
        outer = QVBoxLayout(self)

        head = QLabel(
            "Which data-quality tool do you want to run? Each one "
            "targets a different problem.")
        head.setWordWrap(True)
        head.setStyleSheet(f"color:{PALETTE['ink_soft']};padding-bottom:4px;")
        outer.addWidget(head)

        # Scrollable content area. Wraps the scope widget + tool
        # tiles so the dialog remains usable on smaller screens or
        # when the Refine grid is expanded — Cancel stays pinned
        # at the bottom outside the scroll.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_inner = QWidget()
        scroll_layout = QVBoxLayout(scroll_inner)
        scroll_layout.setContentsMargins(0, 0, 6, 0)

        # Inherited scope (with optional Refine button). Defaults
        # to the user's Step 1 picks; collapsed UI for the most
        # common case, refine grid available on click for power
        # users who want a different scope just for this run.
        self._scope_widget = _GenreScopeWidget(
            initial_scope=current_genres, parent=self)
        scroll_layout.addWidget(self._scope_widget)

        # Footnote so users know which tools currently honour the
        # scope without having to click each one to find out.
        footnote = QLabel(
            f"<span style='color:{PALETTE['ink_soft']};font-size:10px;'>"
            "Respected by: <b>🎯 Audit</b> (groups by scope) and "
            "<b>🎯 Apply genre scope</b> (drops out-of-scope rows). "
            "Other tools operate DB-wide regardless of scope."
            "</span>")
        footnote.setWordWrap(True)
        scroll_layout.addWidget(footnote)

        # Tool tiles inside the scroll area.
        for key, emoji, title, subtitle in tiles:
            tile = _TileButton(key, emoji, title, subtitle, parent=self)
            tile.clicked.connect(self._pick)
            scroll_layout.addWidget(tile)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_inner)
        outer.addWidget(scroll, 1)

        # Cancel pinned outside the scroll so it stays visible
        # regardless of content height.
        cancel_row = QHBoxLayout()
        cancel_row.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        cancel_row.addWidget(cancel_btn)
        outer.addLayout(cancel_row)

    def _pick(self, key: str):
        self._chosen_key = key
        self.accept()

    def chosen_key(self) -> str:
        return self._chosen_key

    def chosen_genres(self) -> list:
        """Return the live scope from the widget (Step 1 picks,
        possibly refined by the user). Sibling expansion is applied
        downstream by the genre filter itself."""
        if self._scope_widget is None:
            return []
        return self._scope_widget.current_scope()


class DatasetCurationWindow(QMainWindow):
    """Build, clean and export the training and validation sets."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        # Sized for a 1366×768 laptop with room for OS chrome and the
        # CreativeOS launcher behind it. The page is dense — if its
        # content overflows, the inner QScrollArea kicks in and the
        # header stays fixed at the top.
        fit_to_screen(self, 820, 600)          # opens within the screen (U.3b)
        self.setMinimumSize(640, 460)

        self.db_path: Path = DEFAULT_DB_PATH
        self.dataset_jsonl: Optional[Path] = None
        # Per-corpus selection for the next export. ``None``
        # means "include every collection" (matches pre-feature
        # behavior); a list of keys narrows the export to just those
        # collections via the corpus filter dialog.
        self._selected_collection_keys: Optional[List[str]] = None

        self._init_ui()
        self._refresh_db_summary()
        self._refresh_preset_combo()

    @staticmethod
    def _wrap_in_scroll(page: QWidget) -> QScrollArea:
        """Wrap a step page in a scroll area so it fits small screens.

        ``setWidgetResizable(True)`` lets the page expand horizontally
        with the window while the vertical scrollbar appears only when
        the content exceeds the viewport. The frame is removed so the
        scroll edges blend with the surrounding layout.
        """
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setWidget(page)
        return scroll

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(14)

        header = QLabel(TITLE)
        header.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {PALETTE['ink']};")
        outer.addWidget(header)

        sub = QLabel(
            "Gather, clean and export the data a model learns your voice "
            "from: a training set, and a validation set held out from it. "
            "Train with the training tool, or anywhere else, on the "
            "exported files.")
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 12px;")
        outer.addWidget(sub)

        # The page is wrapped in a QScrollArea so users on smaller
        # screens (laptops, side-docked windows) can scroll it without
        # losing the header. One page: the stack is kept so code that
        # looked for the first step still finds it.
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        self.stack.addWidget(self._wrap_in_scroll(self._build_step_dataset()))

    # ── Step 1: dataset ──

    @staticmethod
    def _section_header(layout: QVBoxLayout, number: str, title: str,
                        description: str = "") -> None:
        """Insert a labelled section divider into the Step 1 layout.

        Step 1 is dense — preset bar, recipe description, source
        picker, corpus actions, synthesis, export — and used to be
        an unlabelled scroll of widgets. Section headers give the
        user a frame for "where am I in the flow" and a one-line
        cue for "what does this group of controls do".
        """
        header = QLabel(
            f"<div style='margin-top:14px;'>"
            f"<span style='font-size:13px;font-weight:bold;color:{PALETTE['ink']};'>"
            f"{number} · {title}</span></div>")
        layout.addWidget(header)
        if description:
            sub = QLabel(description)
            sub.setWordWrap(True)
            sub.setStyleSheet(
                f"color:{PALETTE['ink_soft']};font-size:11px;"
                f"padding:0 0 4px 0;border-bottom:1px solid {PALETTE['border']};"
                "margin-bottom:6px;")
            layout.addWidget(sub)

    def _build_step_dataset(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel(
            f"<div style='font-size:15px;font-weight:bold;color:{PALETTE['ink']};'>"
            "Describe &amp; assemble your dataset</div>"
            f"<div style='color:{PALETTE['ink_soft']};font-size:12px;margin-top:2px;'>"
            "Say what the data is for, then bring in the "
            "writing a model will learn from. The numbered sections "
            "below walk top-to-bottom.</div>"))

        self._section_header(
            layout, "1", "Start from a preset (optional)",
            "Reload a previous recipe — last 3 exports plus "
            "any presets you saved — or skip ahead to describe a new "
            "model below.")
        # ── Preset bar ──
        # Lets the user load a previous recipe (last 3 trainings + any
        # user-named presets) or save the current wizard state for
        # later. Selecting a preset reloads every field on Steps 1-3,
        # so a recipe round-trips cleanly.
        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Preset:"))
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(280)
        self.preset_combo.setToolTip(
            "Reload a previous recipe — last 3 exports plus any "
            "presets you saved.")
        self.preset_combo.activated.connect(self._on_preset_picked)
        preset_row.addWidget(self.preset_combo, 1)

        self.save_preset_btn = QPushButton("💾 Save as preset…")
        self.save_preset_btn.setToolTip(
            "Capture the current wizard state (sources, base model, "
            "hyperparameters) and save it under a name you choose.")
        self.save_preset_btn.clicked.connect(self._save_current_as_preset)
        preset_row.addWidget(self.save_preset_btn)

        self.manage_presets_btn = QPushButton("🗑")
        self.manage_presets_btn.setToolTip(
            "Manage saved presets — rename, delete, or reorder them.")
        self.manage_presets_btn.setFixedWidth(36)
        compact_button(self.manage_presets_btn)  # narrow: show its symbol
        self.manage_presets_btn.clicked.connect(self._open_manage_presets)
        preset_row.addWidget(self.manage_presets_btn)
        layout.addLayout(preset_row)

        self._section_header(
            layout, "2", "What are you building?",
            "Describe the model in plain language and pick the genres "
            "and tones you care about. ✨ Build Training Recipe turns "
            "this into a full plan — source mix, recommended corpora, "
            "format, base model, hyperparameters — that you can apply "
            "with one click.")

        # ── Describe your model ──
        describe_label = QLabel(
            "Tell the studio what you want to build. The recommendation "
            "below will pick the right data sources and an appropriate "
            "training format for you.")
        describe_label.setWordWrap(True)
        describe_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 12px;")
        layout.addWidget(describe_label)

        desc_row = QHBoxLayout()
        self.describe_edit = QLineEdit()
        self.describe_edit.setPlaceholderText(
            "e.g. \"horror novelist in my voice\", "
            "\"plot generator for sci-fi short stories\", "
            "\"witty writing assistant for screenplays\"…")
        self.describe_edit.textChanged.connect(self._refresh_recommendation)
        desc_row.addWidget(self.describe_edit, 1)

        # Goal & medium pickers — let the user constrain the agent before
        # it builds the recipe.
        self.goal_combo = QComboBox()
        for label, value in (("Auto-detect goal", ""),
                             ("Voice / style imitation", "voice"),
                             ("Plot / story generation", "plot"),
                             ("Voice + plot", "both"),
                             ("Worldbuilding generator", "worldbuilding"),
                             ("Character generator", "character"),
                             ("Critique / analysis model", "critique"),
                             ("Q&A / chat assistant", "qa")):
            self.goal_combo.addItem(label, value)
        self.goal_combo.currentIndexChanged.connect(self._refresh_recommendation)
        desc_row.addWidget(QLabel("Goal:"))
        desc_row.addWidget(self.goal_combo)

        self.medium_combo = QComboBox()
        for label, value in (("Auto-detect medium", ""),
                             ("Books / novels", "books"),
                             ("Movies / screenplays", "movies"),
                             ("TV / episodic", "tv"),
                             ("Short fiction", "short"),
                             ("Mixed", "mixed")):
            self.medium_combo.addItem(label, value)
        self.medium_combo.currentIndexChanged.connect(self._refresh_recommendation)
        desc_row.addWidget(QLabel("Medium:"))
        desc_row.addWidget(self.medium_combo)

        layout.addLayout(desc_row)

        # ── Genre picker (multi-select) ──
        # Tick any combination — the agent treats them as additive, so
        # "horror + romance" mixes both genres' corpora and authors.
        # The fuzzy matcher in src.data.genres also catches misspellings
        # in the description above ("horro", "westren", "thrler"…) so
        # the boxes auto-tick from typed text on every recommendation
        # refresh.
        from src.data import genres as _genre_taxonomy
        genre_label = QLabel(
            "<b>Genres</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "(check any — multi-select mixes corpora &amp; authors)</span>")
        layout.addWidget(genre_label)
        genre_grid = QHBoxLayout()
        genre_grid.setSpacing(6)
        self.genre_checkboxes: dict = {}
        # Two-row flow so 11 genres fit on a laptop without horizontal scroll.
        col_a = QVBoxLayout()
        col_b = QVBoxLayout()
        for i, key in enumerate(_genre_taxonomy.all_keys()):
            cb = QCheckBox(_genre_taxonomy.display_name(key))
            cb.setToolTip(
                f"{_genre_taxonomy.display_name(key)} — corpora and "
                f"authors are pre-curated. Aliases / misspellings "
                f"include: " +
                ", ".join(_genre_taxonomy.GENRES[key]["aliases"][:6]))
            cb.toggled.connect(self._on_genre_toggled)
            self.genre_checkboxes[key] = cb
            (col_a if i % 2 == 0 else col_b).addWidget(cb)
        col_a.addStretch()
        col_b.addStretch()
        genre_grid.addLayout(col_a)
        genre_grid.addLayout(col_b)
        genre_grid.addStretch()
        layout.addLayout(genre_grid)

        # Tone selector — orthogonal to genre. Defaults to "any tone"
        # (= no filter). Users opt in to narrow the genre's corpus to
        # books matching the chosen tones (grimdark, light, ironic…).
        from src.data import tones as _tone_taxonomy
        tone_label = QLabel(
            "<b>Tone</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "(optional — leave all unchecked for any tone)</span>")
        layout.addWidget(tone_label)
        tone_grid = QHBoxLayout()
        tone_grid.setSpacing(6)
        self.tone_checkboxes: dict = {}
        tone_col_a = QVBoxLayout()
        tone_col_b = QVBoxLayout()
        for i, key in enumerate(_tone_taxonomy.all_keys()):
            label = _tone_taxonomy.display_name(key)
            if _tone_taxonomy.is_low_coverage(key):
                label += " ⚠"
            cb = QCheckBox(label)
            tip = _tone_taxonomy.description_for(key)
            if _tone_taxonomy.is_low_coverage(key):
                tip += (" — public-domain coverage is thin for this "
                        "tone; expect a small training set.")
            cb.setToolTip(tip)
            self.tone_checkboxes[key] = cb
            (tone_col_a if i % 2 == 0 else tone_col_b).addWidget(cb)
        tone_col_a.addStretch()
        tone_col_b.addStretch()
        tone_grid.addLayout(tone_col_a)
        tone_grid.addLayout(tone_col_b)
        tone_grid.addStretch()
        layout.addLayout(tone_grid)

        # Action row: ask the agent to refine the recipe with the LLM
        action_row = QHBoxLayout()
        self.build_recipe_btn = QPushButton("✨ Build Training Recipe")
        self.build_recipe_btn.setToolTip(
            "Use the configured LLM (or offline heuristics) to turn your "
            "description into a full training recipe — source mix, "
            "corpora to download, format, base model, hyperparameters.")
        plain(self.build_recipe_btn, 13, "5px 12px", bold=True)
        self.build_recipe_btn.clicked.connect(self._build_recipe_clicked)
        action_row.addWidget(self.build_recipe_btn)

        self.apply_recipe_btn = QPushButton("Apply Recipe")
        self.apply_recipe_btn.setToolTip(
            "Apply every field of the recipe to the wizard — source "
            "checkboxes, recommended corpora to download, base model "
            "and hyperparameters on later steps.")
        self.apply_recipe_btn.setEnabled(False)
        self.apply_recipe_btn.clicked.connect(self._apply_recipe)
        action_row.addWidget(self.apply_recipe_btn)
        action_row.addStretch()
        layout.addLayout(action_row)

        self.recommendation_label = QLabel("")
        self.recommendation_label.setWordWrap(True)
        self.recommendation_label.setStyleSheet(
            f"background: {PALETTE['success_tint']}; border: 1px solid {PALETTE['success_border']}; "
            f"border-radius: 6px; padding: 8px 10px; color: {word_ink('success_ink')};")
        self.recommendation_label.setVisible(False)
        layout.addWidget(self.recommendation_label)
        self._current_recipe = None

        self._section_header(
            layout, "3", "Training data mix",
            "All your training rows live in one SQLite database "
            "(below). Tick the source types this run should pull "
            "from — different runs can use different subsets without "
            "re-ingesting anything.")

        form = QFormLayout()
        self.db_path_edit = QLineEdit(str(self.db_path))
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse_db)
        row = QHBoxLayout()
        row.addWidget(self.db_path_edit, 1)
        row.addWidget(browse_btn)
        form.addRow("Database:", row)
        layout.addLayout(form)

        # ── Source-type selection ──
        sources_label = QLabel("<b>Include these data sources:</b>")
        sources_label.setStyleSheet("padding-top: 8px;")
        layout.addWidget(sources_label)

        self.src_rephrase_cb = QCheckBox("Rephrase suggestions")
        self.src_rephrase_cb.setChecked(True)
        layout.addWidget(self.src_rephrase_cb)

        self.src_chat_writing_cb = QCheckBox("Chat — writing assistance")
        self.src_chat_writing_cb.setChecked(True)
        layout.addWidget(self.src_chat_writing_cb)

        self.src_chat_general_cb = QCheckBox("Chat — general / lookups")
        self.src_chat_general_cb.setChecked(False)
        layout.addWidget(self.src_chat_general_cb)

        self.src_corpus_cb = QCheckBox("Uploaded writing corpus")
        self.src_corpus_cb.setChecked(True)
        layout.addWidget(self.src_corpus_cb)

        self.src_agent_cb = QCheckBox("Other agent outputs")
        self.src_agent_cb.setChecked(False)
        layout.addWidget(self.src_agent_cb)

        self.src_worldbuilding_cb = QCheckBox(
            "Worldbuilding generations (places, factions, lore)")
        self.src_worldbuilding_cb.setChecked(False)
        layout.addWidget(self.src_worldbuilding_cb)

        self.src_character_cb = QCheckBox("Character generations")
        self.src_character_cb.setChecked(False)
        layout.addWidget(self.src_character_cb)

        self.src_plot_cb = QCheckBox("Plot / outline generations")
        self.src_plot_cb.setChecked(False)
        layout.addWidget(self.src_plot_cb)
        self.src_critique_cb = QCheckBox("Critiques (rated critique reports)")
        self.src_critique_cb.setToolTip(
            "Rated outputs of the Critique tab. Needed to train a "
            "critiquing model.")
        self.src_critique_cb.setChecked(False)
        layout.addWidget(self.src_critique_cb)

        # ── Voice / genre tagging for the next corpus upload ──
        # Anything uploaded after these are filled in is tagged with this
        # voice + genre so the model can later be trained selectively
        # (e.g. only `voice=jane-austen` rows). Empty = leave untagged.
        tag_row = QHBoxLayout()
        tag_row.addWidget(QLabel("Tag uploads with —"))
        tag_row.addWidget(QLabel("Voice:"))
        self.upload_voice_edit = QLineEdit()
        self.upload_voice_edit.setPlaceholderText(
            "e.g. \"my-voice\", \"jane-austen\"")
        self.upload_voice_edit.setMaximumWidth(180)
        tag_row.addWidget(self.upload_voice_edit)
        tag_row.addWidget(QLabel("Genre:"))
        self.upload_genre_edit = QLineEdit()
        self.upload_genre_edit.setPlaceholderText("e.g. horror, romance")
        self.upload_genre_edit.setMaximumWidth(180)
        tag_row.addWidget(self.upload_genre_edit)
        tag_row.addStretch()
        layout.addLayout(tag_row)

        self._section_header(
            layout, "4", "What's in your training DB right now",
            "Live stats for the database above. Use 🔍 Detailed "
            "quality check for sample passages and a verdict; "
            "🧹 Clean junk rows for retroactive cleanup.")

        # ── Corpus dashboard ──
        # Live at-a-glance panel showing what's in the training DB:
        # row counts, source breakdown, voice-tag rate, junk-row
        # estimate. Inline shortcuts to the full quality check and
        # the cleaner. Refreshes after every corpus-modifying
        # action so the user sees the impact of what they just did.
        self.corpus_dashboard = _CorpusDashboardWidget(
            self.db_path, parent_window=self)
        layout.addWidget(self.corpus_dashboard)

        self._section_header(
            layout, "5", "Bring corpora in & maintain them",
            "➕ Add Data ingests new writing (your files, project "
            "chapters, or curated public-domain corpora). 🩹 Fix Data "
            "audits and cleans what's already in the DB. 🔎 Browse "
            "lets you inspect rows; ✓ Corpora filter chooses which "
            "ingested collections feed the next export.")

        # Consolidated corpus actions — one entry-point button per
        # workflow group. Old layout had nine buttons in this row,
        # half of them rarely-used cleanup tools the user had to
        # disambiguate (Clean vs. Scrub vs. Prune). The consolidated
        # set is four buttons; the picker dialogs surface the
        # individual workflows with descriptions so a new user can
        # tell them apart.
        corpus_row = QHBoxLayout()

        self.add_data_btn = QPushButton("➕ Add Data…")
        make_main(self.add_data_btn, pad="6px 14px", bold=True)
        self.add_data_btn.setToolTip(
            "Bring new writing into the training DB — local files, "
            "project chapters, or curated catalogs.")
        self.add_data_btn.clicked.connect(self._open_add_data_picker)
        corpus_row.addWidget(self.add_data_btn)

        self.fix_data_btn = QPushButton("🩹 Fix Data…")
        plain(self.fix_data_btn, 13, "6px 14px", bold=True)
        self.fix_data_btn.setToolTip(
            "Inspect quality, clean junk rows, scrub inline garbage, "
            "prune for variability, or rebuild catalog downloads.")
        self.fix_data_btn.clicked.connect(self._open_fix_data_picker)
        corpus_row.addWidget(self.fix_data_btn)

        # Per-row inspector — kept as a top-level button because it
        # answers a different question ("what's actually in here?")
        # and the user might want it without committing to a fix
        # workflow.
        self.browse_db_btn = QPushButton("🔎 Browse rows…")
        self.browse_db_btn.setToolTip(
            "Searchable view of every row in the training DB. "
            "Filter by source / genre / corpus, search text, click "
            "a row for full details.")
        self.browse_db_btn.clicked.connect(self._open_corpus_browser)
        corpus_row.addWidget(self.browse_db_btn)

        # Per-run corpus picker — orthogonal to data quality (it
        # filters which collections feed the *next* training run
        # without touching the data). Kept top-level so the user
        # sees its current state ("✓ All corpora" vs a count).
        self.corpus_filter_btn = QPushButton("✓ All corpora")
        self.corpus_filter_btn.setToolTip(
            "Choose which ingested corpus collections feed the next "
            "export. Default: all. Pick a subset to (e.g.) "
            "train only on your project chapters without re-"
            "ingesting anything.")
        self.corpus_filter_btn.clicked.connect(self._open_corpus_filter)
        corpus_row.addWidget(self.corpus_filter_btn)

        corpus_row.addStretch()
        layout.addLayout(corpus_row)
        # NOTE: Smart Pick used to live here; it's now reachable
        # from inside the Corpus Library dialog (download flow)
        # since smart-picking only makes sense when you're picking
        # what to download.

        self._section_header(
            layout, "6", "Synthesize new training pairs",
            "Use a configured LLM to manufacture supervision data "
            "from what you already have. Pacing pairs teach genre-"
            "appropriate rhythm; rephrase pairs teach the model to "
            "rewrite in YOUR voice. Each rewrite is verified — only "
            "kept if it actually moved toward the target.")

        # Pacing-pair synthesis: walk corpus rows, ask the configured
        # LLM to rewrite each toward a target genre's CONLIT baseline,
        # verify the rewrite actually moved closer, and save the kept
        # ones as plot/pacing training rows. CONLIT is only a
        # statistical reference (no full text), but its baselines are
        # excellent supervision targets — that's how its data turns
        # into training data.
        pacing_row = QHBoxLayout()
        self.pacing_pairs_btn = QPushButton(
            "📊 Generate pacing training pairs (CONLIT)…")
        self.pacing_pairs_btn.setToolTip(
            "Use the configured LLM to rewrite corpus passages toward "
            "a target genre's CONLIT pacing baseline. Each rewrite is "
            "verified — only kept if its avg sentence length actually "
            "moves closer to the genre norm. Resulting rows train a "
            "model to do genre-aware pacing rewrites.")
        self.pacing_pairs_btn.clicked.connect(
            lambda _=False: self._open_pacing_pairs_dialog())
        pacing_row.addWidget(self.pacing_pairs_btn)

        # Rephrase-pair synthesis: walk corpus rows, ask the LLM to
        # paraphrase each, and verify the rewrite is "different
        # enough but same meaning" via bigram-overlap + length gates.
        # Best free way to produce voice-specific rephrase training
        # data — the model learns to rephrase IN the user's voice.
        self.rephrase_pairs_btn = QPushButton(
            "✏ Synthesize rephrase training pairs…")
        self.rephrase_pairs_btn.setToolTip(
            "Use the configured LLM to paraphrase corpus passages. "
            "Each paraphrase is verified — only kept when it's "
            "genuinely a rephrase (bigram overlap < 0.7, length "
            "within ±30%). Ideal supervision for training a "
            "rephrase model that uses YOUR voice as the rephrase "
            "target.")
        self.rephrase_pairs_btn.clicked.connect(
            lambda _=False: self._open_rephrase_pairs_dialog())
        pacing_row.addWidget(self.rephrase_pairs_btn)
        pacing_row.addStretch()
        layout.addLayout(pacing_row)

        self._section_header(
            layout, "7", "Readiness and export",
            "Check the set against what each task needs, then export it: "
            "a training file, and a validation file held out from it, "
            "for the training tool or any HuggingFace pipeline (TRL, "
            "Axolotl, an external GPU box).")

        self.db_summary = QLabel("")
        self.db_summary.setStyleSheet(
            f"padding: 10px; background-color: {PALETTE['surface_soft']}; border-radius: 6px;")
        self.db_summary.setWordWrap(True)
        layout.addWidget(self.db_summary)
        layout.addWidget(self._build_task_readiness_group())
        layout.addLayout(self._build_curation_form())

        export_row = QHBoxLayout()
        self.export_btn = QPushButton("📤 Export Dataset (JSONL)")
        self.export_btn.setToolTip(
            "Export the training set (and, with Hold out a validation set, "
            "the validation set beside it) for fine-tuning in the training "
            "tool or elsewhere. JSONL is the standard input for HuggingFace "
            "Trainer / Axolotl / TRL pipelines.")
        self.export_btn.clicked.connect(self._export_dataset)
        export_row.addWidget(self.export_btn)

        self.format_combo = QComboBox()
        self.format_combo.addItem("Instruction (Alpaca, positive only)", "instruction")
        self.format_combo.addItem("Chat (ShareGPT, positive only)", "chat")
        self.format_combo.addItem("DPO preference pairs (chosen/rejected)", "dpo")
        self.format_combo.addItem("Raw row dump (every row + ratings)", "raw")
        export_row.addWidget(self.format_combo)
        export_row.addStretch()
        # Decision 38: training moved to its own tool; the old Step 4
        # button stays as a shortcut to the Local Models Hub, where
        # trained models are listed, tested and deleted.
        self.manage_trained_btn = QPushButton("🗑 Manage trained models…")
        self.manage_trained_btn.setToolTip(
            "Manage trained models…\nOpens the Local Models Hub: every "
            "locally-trained model, to test or delete. Deleting one "
            "removes its files and clears any tool that was pointing at it.")
        self.manage_trained_btn.clicked.connect(self._open_manage_trained_models)
        export_row.addWidget(self.manage_trained_btn)
        layout.addLayout(export_row)

        layout.addStretch()
        return page

    def _open_manage_trained_models(self) -> None:
        """The Local Models Hub, kept open beside this window."""
        from src.ui.model_hub_window import ModelHubWindow
        hub = getattr(self, "_hub_window", None)
        try:
            if hub is not None and hub.isVisible():
                hub.raise_()
                hub.activateWindow()
                return
        except RuntimeError:          # closed and deleted by Qt
            pass
        self._hub_window = ModelHubWindow()
        self._hub_window.show()

    def _browse_db(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select rephrase database",
            str(self.db_path.parent), "SQLite (*.db);;All Files (*)")
        if path:
            self.db_path_edit.setText(path)
            self.db_path = Path(path)
            self._refresh_db_summary()

    def _refresh_db_summary(self):
        try:
            db = RephraseDatabase(self.db_path)
            stats = db.stats()
            counts = db.counts_by_source()
            top_genres = ", ".join(
                f"{k} ({v})" for k, v in list(stats["by_genre"].items())[:3])
            by_rating = stats.get("by_rating", {})
            ratings_line = " &nbsp;·&nbsp; ".join(
                f"{lbl} {by_rating.get(key, 0)}"
                for key, lbl in (("excellent", "⭐"), ("good", "👍"),
                                 ("neutral", "•"), ("poor", "👎"),
                                 ("bad", "✖"))
            )
            dpo = stats.get("dpo_pairs_available", 0)
            sources_line = " &nbsp;·&nbsp; ".join(
                f"{label}: <b>{counts.get(key, 0)}</b>" for label, key in (
                    ("Rephrase", SOURCE_REPHRASE),
                    ("Chat (writing)", SOURCE_CHAT_WRITING),
                    ("Chat (general)", SOURCE_CHAT_GENERAL),
                    ("Corpus", SOURCE_CORPUS),
                    ("Agent", SOURCE_AGENT),
                    ("Worldbuilding", SOURCE_WORLDBUILDING),
                    ("Character", SOURCE_CHARACTER),
                    ("Plot", SOURCE_PLOT),
                ))
            # Corpus-aware base model recommendation. Uses the same logic
            # the Model Builder Agent applies, so what's shown here and
            # what the recipe ends up picking are consistent. Only good+
            # rows are eligible for SFT, so use that as the size signal.
            eligible = (by_rating.get("excellent", 0)
                        + by_rating.get("good", 0))
            self.db_summary.setText(
                f"<b>{stats['total']}</b> rows collected "
                f"({stats['accepted']} accepted, "
                f"<b>{eligible}</b> eligible for training)<br>"
                f"By source: {sources_line}<br>"
                f"Ratings: {ratings_line}<br>"
                f"DPO pairs available: <b>{dpo}</b><br>"
                f"Top genres: {top_genres or '(none yet)'}"
                f"<br><small>Path: {self.db_path}</small>")
        except Exception as e:
            self.db_summary.setText(f"Could not read database: {e}")
        # Keep the dashboard panel in sync with the (possibly
        # changed) DB. Cheap — same DB scan we just ran, plus one
        # more SQL query for junk-row sampling.
        if hasattr(self, 'corpus_dashboard'):
            try:
                self.corpus_dashboard.refresh()
            except Exception:
                pass

    def _selected_source_types(self) -> list:
        """Return the source_types corresponding to the checked boxes."""
        out = []
        if self.src_rephrase_cb.isChecked():       out.append(SOURCE_REPHRASE)
        if self.src_chat_writing_cb.isChecked():   out += [SOURCE_CHAT_WRITING, "draft_revision"]   # A.26: your revisions of chat drafts
        if self.src_chat_general_cb.isChecked():   out.append(SOURCE_CHAT_GENERAL)
        if self.src_corpus_cb.isChecked():         out.append(SOURCE_CORPUS)
        if self.src_agent_cb.isChecked():          out.append(SOURCE_AGENT)
        if self.src_worldbuilding_cb.isChecked():  out.append(SOURCE_WORLDBUILDING)
        if self.src_character_cb.isChecked():      out.append(SOURCE_CHARACTER)
        if self.src_plot_cb.isChecked():           out.append(SOURCE_PLOT)
        if self.src_critique_cb.isChecked():       out.append(SOURCE_CRITIQUE)
        return out

    # ── Preset capture / apply ──

    def _capture_current_preset(self, name: str = "",
                                is_recent: bool = False):
        """Snapshot the curation settings into a TrainingPreset (the
        stored shape is unchanged, so older presets and the training
        tool read it as before)."""
        from src.config.training_presets import TrainingPreset

        def _txt(name, default=""):
            w = getattr(self, name, None)
            return w.text().strip() if w is not None else default

        def _combo_data(name, default=""):
            w = getattr(self, name, None)
            return (w.currentData() if w is not None else default) or default

        def _spin(name, default):
            w = getattr(self, name, None)
            return w.value() if w is not None else default

        def _check(name, default=False):
            w = getattr(self, name, None)
            return w.isChecked() if w is not None else default

        # The training fields (base model, epochs, LoRA, overfitting
        # protection, preference stage) have no control here since model
        # training moved to its own tool (decision 38). They are carried
        # from the preset last applied, so a preset saved here keeps them
        # for the training tool.
        from dataclasses import replace
        base = getattr(self, "_applied_preset", None) or TrainingPreset()
        return replace(
            base,
            name=name,
            is_recent=is_recent,
            timestamp="",
            description=_txt("describe_edit"),
            goal=_combo_data("goal_combo", ""),
            medium=_combo_data("medium_combo", ""),
            src_rephrase=_check("src_rephrase_cb", True),
            src_chat_writing=_check("src_chat_writing_cb", True),
            src_chat_general=_check("src_chat_general_cb", False),
            src_corpus=_check("src_corpus_cb", True),
            src_agent=_check("src_agent_cb", False),
            src_worldbuilding=_check("src_worldbuilding_cb", False),
            src_character=_check("src_character_cb", False),
            src_plot=_check("src_plot_cb", False),
            src_critique=_check("src_critique_cb", False),
            upload_voice=_txt("upload_voice_edit"),
            upload_genre=_txt("upload_genre_edit"),
            export_format=_combo_data("format_combo", "instruction"),
            export_min_rating=_combo_data("min_rating_combo", "good"),
            expand_corpus_windows=_check("expand_corpus_cb", False),
            enforce_purpose_fit=_check("purpose_fit_cb", False),
            tasks=self._selected_tasks(),
            eval_fraction=_spin("val_split_spin", 15) / 100.0,
        )

    def _apply_preset(self, preset) -> None:
        """Push a preset's curation fields back into the controls.

        Idempotent. Missing widgets are skipped silently. Its training
        fields are kept (``_applied_preset``) and written back on save.
        """
        def _set_text(name, value):
            w = getattr(self, name, None)
            if w is not None:
                w.setText(value)

        def _set_combo_data(name, value):
            w = getattr(self, name, None)
            if w is None:
                return
            for i in range(w.count()):
                if w.itemData(i) == value:
                    w.setCurrentIndex(i)
                    return
            # Editable combos: fall through to typing the value
            if w.isEditable() and value:
                w.setEditText(str(value))

        def _set_check(name, value):
            w = getattr(self, name, None)
            if w is not None:
                w.setChecked(bool(value))

        def _set_spin(name, value):
            w = getattr(self, name, None)
            if w is not None:
                w.setValue(value)

        # Step 1
        _set_text("describe_edit", preset.description)
        _set_combo_data("goal_combo", preset.goal)
        _set_combo_data("medium_combo", preset.medium)
        _set_check("src_rephrase_cb", preset.src_rephrase)
        _set_check("src_chat_writing_cb", preset.src_chat_writing)
        _set_check("src_chat_general_cb", preset.src_chat_general)
        _set_check("src_corpus_cb", preset.src_corpus)
        _set_check("src_agent_cb", preset.src_agent)
        _set_check("src_worldbuilding_cb", preset.src_worldbuilding)
        _set_check("src_character_cb", preset.src_character)
        _set_check("src_plot_cb", preset.src_plot)
        _set_check("src_critique_cb", getattr(preset, "src_critique", False))
        _set_text("upload_voice_edit", preset.upload_voice)
        _set_text("upload_genre_edit", preset.upload_genre)
        _set_combo_data("format_combo", preset.export_format)
        _set_combo_data("min_rating_combo", preset.export_min_rating)
        _set_check("expand_corpus_cb",
                   bool(getattr(preset, "expand_corpus_windows", False)))
        _set_check("purpose_fit_cb",
                   bool(getattr(preset, "enforce_purpose_fit", False)))
        # Tasks and the validation share (absent in presets saved before
        # these controls existed → dataclass defaults apply).
        for key, cb in getattr(self, "task_checkboxes", {}).items():
            cb.setChecked(key in (getattr(preset, "tasks", None) or ["rephrase"]))
        _set_spin("val_split_spin", int(round(
            float(getattr(preset, "eval_fraction", 0.15)) * 100)))
        # Kept whole, so saving again keeps its training fields.
        self._applied_preset = preset
        self._refresh_db_summary()

    # ── Preset bar wiring ──

    def _refresh_preset_combo(self) -> None:
        """Rebuild the dropdown contents from the on-disk presets."""
        if not hasattr(self, 'preset_combo'):
            return
        from src.config.training_presets import (
            load_recent, load_saved, _humanize_age,
        )
        self.preset_combo.blockSignals(True)
        try:
            self.preset_combo.clear()
            self.preset_combo.addItem("— pick a preset —", None)
            recents = load_recent()
            saved = load_saved()
            if recents:
                self.preset_combo.insertSeparator(self.preset_combo.count())
                for p in recents:
                    age = _humanize_age(p.timestamp)
                    label = f"⏱ {p.name}" + (f"  ({age})" if age else "")
                    self.preset_combo.addItem(label, ("recent", p.name))
            if saved:
                self.preset_combo.insertSeparator(self.preset_combo.count())
                for p in saved:
                    self.preset_combo.addItem(f"⭐ {p.name}",
                                              ("saved", p.name))
            if not recents and not saved:
                self.preset_combo.addItem(
                    "(no presets yet — export once or save below)", None)
        finally:
            self.preset_combo.blockSignals(False)

    def _on_preset_picked(self, index: int) -> None:
        """Load whichever preset the user just selected."""
        data = self.preset_combo.itemData(index)
        if not data:
            return
        kind, name = data
        from src.config.training_presets import find_preset
        preset = find_preset(name, recent=(kind == "recent"))
        if preset is None:
            return
        self._apply_preset(preset)
        # Reset selection back to the placeholder so the same preset
        # can be re-picked later (and so the activation feels like an
        # action rather than a sticky filter).
        self.preset_combo.blockSignals(True)
        self.preset_combo.setCurrentIndex(0)
        self.preset_combo.blockSignals(False)

    def _save_current_as_preset(self) -> None:
        """Prompt for a name and persist the current wizard state."""
        from PyQt6.QtWidgets import QInputDialog
        from src.config.training_presets import save_named, load_saved
        existing = {p.name for p in load_saved()}
        suggested = "my-preset"
        if suggested in existing:
            n = 2
            while f"{suggested}-v{n}" in existing:
                n += 1
            suggested = f"{suggested}-v{n}"
        name, ok = QInputDialog.getText(
            self, "Save preset",
            "Name this preset (you'll be able to reload it later):",
            text=suggested)
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        if name in existing:
            reply = QMessageBox.question(
                self, "Overwrite?",
                f"A preset named '{name}' already exists. Overwrite it?",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
        preset = self._capture_current_preset(name=name, is_recent=False)
        save_named(preset)
        self._refresh_preset_combo()
        QMessageBox.information(
            self, "Preset saved",
            f"Saved '{name}'. Pick it from the Preset combo next time "
            f"to reload these settings in one click.")

    def _open_manage_presets(self) -> None:
        """Open a small dialog to remove user-saved presets."""
        dlg = _ManagePresetsDialog(self)
        dlg.exec()
        # User may have deleted things — refresh the dropdown either way.
        self._refresh_preset_combo()

    def selected_genres(self) -> list:
        """Return the canonical genre keys currently checked on Step 1."""
        if not hasattr(self, 'genre_checkboxes'):
            return []
        return [k for k, cb in self.genre_checkboxes.items() if cb.isChecked()]

    def selected_tones(self) -> list:
        """Return the canonical tone keys checked on Step 1.

        Empty list = user opted out of tone filtering — call sites
        should pass through the unfiltered genre selection in that
        case.
        """
        if not hasattr(self, 'tone_checkboxes'):
            return []
        return [k for k, cb in self.tone_checkboxes.items() if cb.isChecked()]

    def _on_genre_toggled(self, _checked: bool) -> None:
        """When the user toggles a genre, refresh the recommendation card.

        We deliberately *don't* mutate the description text — the user's
        words are theirs. The genre tick contributes to the recipe via
        ``selected_genres()`` instead.
        """
        if hasattr(self, '_refresh_recommendation'):
            self._refresh_recommendation()

    def _sync_genres_from_description(self, text: str) -> None:
        """Auto-tick genre checkboxes whose aliases / misspellings match
        the description. Called from ``_refresh_recommendation`` so the
        UI stays in sync as the user types.

        Uses the fuzzy matcher in src.data.genres so "horro story" or
        "westren ranch" still light up the right boxes.
        """
        if not hasattr(self, 'genre_checkboxes'):
            return
        try:
            from src.data.genres import match_genres
            detected = set(match_genres(text or ""))
        except Exception:
            detected = set()
        for key, cb in self.genre_checkboxes.items():
            if key in detected and not cb.isChecked():
                # Block signals so we don't recursively re-fire
                # _refresh_recommendation while the user is mid-type.
                cb.blockSignals(True)
                cb.setChecked(True)
                cb.blockSignals(False)

    def _refresh_recommendation(self):
        """Read the user's free-text description and steer source-type
        checkboxes + suggest a training format. Pure offline keyword
        matching today; can be swapped with an LLM call later.
        """
        # Sync the genre checkboxes from typed text (handles
        # misspellings / aliases via the fuzzy matcher).
        self._sync_genres_from_description(self.describe_edit.text())

        text = self.describe_edit.text().lower().strip()
        if not text:
            self.recommendation_label.setVisible(False)
            return

        # Heuristics keyed on intent
        wants_voice = any(k in text for k in
                          ("my voice", "in my voice", "imitate", "style"))
        wants_chat = any(k in text for k in
                         ("chat", "assistant", "answer", "respond"))
        wants_writing = any(k in text for k in
                            ("write", "novel", "story", "prose", "fiction",
                             "poetry", "horror", "romance", "mystery",
                             "fantasy", "scifi", "thriller"))
        wants_dpo = any(k in text for k in
                        ("avoid", "don't", "do not", "preferences",
                         "preference", "dislike"))
        wants_worldbuilding = any(k in text for k in
                                  ("worldbuilding", "world building", "lore",
                                   "faction", "kingdom", "magic system",
                                   "setting"))
        wants_character = any(k in text for k in
                              ("character", "protagonist", "antagonist",
                               "love interest", "backstory", "cast"))

        # Steer checkboxes (without overriding the user's manual choice
        # too hard — only check additional sources, don't uncheck)
        if wants_voice or wants_writing:
            self.src_rephrase_cb.setChecked(True)
            self.src_corpus_cb.setChecked(True)
            self.src_chat_writing_cb.setChecked(True)
        if wants_chat:
            self.src_chat_writing_cb.setChecked(True)
            if not wants_writing:
                self.src_chat_general_cb.setChecked(True)
        if wants_worldbuilding:
            self.src_worldbuilding_cb.setChecked(True)
            self.src_agent_cb.setChecked(True)
        if wants_character:
            self.src_character_cb.setChecked(True)
            self.src_agent_cb.setChecked(True)

        # Suggest format
        if wants_dpo:
            suggested_fmt = "DPO preference pairs (chosen/rejected)"
        elif wants_chat and not wants_voice:
            suggested_fmt = "Chat (ShareGPT)"
        else:
            suggested_fmt = "Instruction (Alpaca)"

        sources_text = []
        if self.src_rephrase_cb.isChecked():       sources_text.append("rephrase")
        if self.src_chat_writing_cb.isChecked():   sources_text.append("writing-chat")
        if self.src_chat_general_cb.isChecked():   sources_text.append("general-chat")
        if self.src_corpus_cb.isChecked():         sources_text.append("uploaded corpus")
        if self.src_worldbuilding_cb.isChecked():  sources_text.append("worldbuilding")
        if self.src_character_cb.isChecked():      sources_text.append("character")
        if self.src_plot_cb.isChecked():           sources_text.append("plot")
        if self.src_critique_cb.isChecked():       sources_text.append("critique")

        self.recommendation_label.setVisible(True)
        self.recommendation_label.setText(
            f"<b>Recommendation:</b> use {', '.join(sources_text) or 'no sources?'}; "
            f"export as <b>{suggested_fmt}</b>. "
            f"You can still tweak any of the checkboxes below.")

    # ── Step 1 consolidated pickers ──

    def _open_add_data_picker(self):
        """Show the Add Data tile picker. Routes to one of three
        existing data-ingestion handlers based on the user's pick.

        Replaces three top-level buttons (Upload Local / Import
        Project / Open Library) with one. The dialog explains each
        option in a sentence so a new user can tell them apart.
        """
        tiles = [
            ("upload", "📚", "Upload local writing",
             "Pick text files (or a zip) of writing you admire. The "
             "studio splits, tags, and ingests each as training rows."),
            ("project", "📖", "Import from a Writer project",
             "Pull chapters from one of your existing Writer projects, "
             "tag them with voice and genre, and ingest as corpus rows."),
            ("library", "🌐", "Open the corpus library",
             "Browse curated public-domain corpora to download — or "
             "register your own URLs / local folders to ingest."),
        ]
        dlg = _ChoiceTileDialog(
            window_title="Add training data",
            intro=("Where should the new training data come from? "
                   "Pick a source and the matching tool opens."),
            tiles=tiles, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        key = dlg.chosen_key()
        if key == "upload":
            self._upload_corpus()
        elif key == "project":
            self._open_project_import()
        elif key == "library":
            self._open_corpus_library()

    def _open_fix_data_picker(self):
        """Show the Fix Data tile picker. Routes to one of six
        existing data-quality handlers.

        The picker also surfaces an optional **genre scope** at the
        top — selected genres flow down to whichever tool the user
        picks (today the audit honours it; other tools operate
        DB-wide regardless of scope).

        The descriptions intentionally call out *what differs*
        between the tools — historically the most-asked question
        was "do I want Clean or Scrub or Prune?" so the dialog
        spells it out at the choice point.
        """
        tiles = [
            ("check", "🔍", "Check corpus quality",
             "Preview what the trainer will see — row counts, vocab "
             "diversity, sample passages, and a verdict. Read-only."),
            ("clean", "🧹", "Clean junk rows (drop)",
             "Walk every row; drop ones that match junk signatures "
             "(boilerplate, refusals, tool-call JSON, page numbers)."),
            ("scrub", "🩹", "Scrub records (in-place fix)",
             "Per-row content cleanup — repeated-word runs, mojibake, "
             "HTML entities, control chars. Mutates rows; doesn't "
             "drop them."),
            ("prune", "📊", "Prune for variability",
             "Drop redundancy: exact duplicates, oversampled openers, "
             "dominant sources. Different from Clean — this removes "
             "well-formed rows that pile up the same patterns."),
            ("audit_fit", "🎯", "Audit prompt fit (cluster review)",
             "Group rows by source_type × shape, cluster each bucket, "
             "and surface outlier clusters. Respects the genre scope "
             "above (with sibling expansion)."),
            ("apply_scope", "🎯", "Apply genre scope (drop unrelated)",
             "Walk the DB and drop rows that don't match the genre "
             "scope above. Sibling genres auto-include; craft / "
             "theory / instructional documents are kept regardless. "
             "Preview before deleting."),
            ("rebuild", "♻", "Rebuild catalog downloads",
             "Drop every row that came through the catalog downloader "
             "so you can re-download with the current splitter. "
             "User uploads / project imports are preserved."),
        ]
        # Inherit the user's Step 1 genre picks — Step 1 stays the
        # single source of truth for genre selection. Sibling
        # expansion is applied later by the genre filter itself.
        try:
            current_genres = self.selected_genres()
        except Exception:
            current_genres = []
        dlg = _FixDataPickerDialog(
            tiles=tiles, current_genres=current_genres, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        key = dlg.chosen_key()
        scope = dlg.chosen_genres()
        if key == "check":
            self._open_corpus_quality_check()
        elif key == "clean":
            self._open_clean_corpus_dialog()
        elif key == "scrub":
            self._open_row_scrubber_dialog()
        elif key == "prune":
            self._open_variability_prune_dialog()
        elif key == "audit_fit":
            self._open_prompt_fit_audit_dialog(initial_genres=scope)
        elif key == "apply_scope":
            self._open_genre_scope_apply_dialog(initial_genres=scope)
        elif key == "rebuild":
            self._open_rebuild_corpus_dialog()

    # ── Corpus upload ──

    def _upload_corpus(self):
        """Open the upload dialog — handles single files, multi-files,
        and zip archives uniformly with metadata tagging.
        """
        # Pre-fill voice/genre from the Step 1 inline fields when set
        # (the dialog has its own copies but it's friendlier to seed
        # them from what the user already typed).
        seeded_voice = (self.upload_voice_edit.text().strip()
                        if hasattr(self, 'upload_voice_edit') else "")
        seeded_genre = (self.upload_genre_edit.text().strip()
                        if hasattr(self, 'upload_genre_edit') else "")
        dlg = _UploadCorpusDialog(self.db_path,
                                  seeded_voice=seeded_voice,
                                  seeded_genre=seeded_genre, parent=self)
        dlg.exec()
        self._refresh_db_summary()

    def _build_recipe_clicked(self):
        """Run the model-builder agent and show its recipe."""
        from src.ai.model_builder_agent import build_recipe
        desc = self.describe_edit.text().strip()
        goal = self.goal_combo.currentData() or ""
        medium = self.medium_combo.currentData() or ""
        # Explicit genre ticks — additive; the agent treats each as
        # equally weighted. If the user typed nothing but ticked some
        # boxes, that alone is a valid signal.
        ticked_genres = self.selected_genres()
        if not desc and not goal and not medium and not ticked_genres:
            QMessageBox.information(
                self, "Describe Your Model",
                "Type a short description, pick a Goal/Medium, or tick "
                "one or more Genres so the agent has something to "
                "work with.")
            return

        # Folding ticked genres into the description means the existing
        # heuristic + LLM path picks them up uniformly with typed text.
        # We keep the user's original text intact; the agent doesn't
        # need to know which path supplied each genre.
        full_desc = desc
        if ticked_genres:
            full_desc = (full_desc + " " + " ".join(ticked_genres)).strip()
        # Same trick for tones — the agent doesn't have a separate
        # tone path, so folding the tone keys (or their display names)
        # into the description lets the LLM pick them up. Empty list =
        # opt-out, no-op.
        ticked_tones = self.selected_tones()
        if ticked_tones:
            full_desc = (full_desc + " " + " ".join(ticked_tones)).strip()

        # Pass the user's eligible-row count so the agent picks a base
        # model whose size matches their data. Falls back to 0 (i.e.
        # "use default sweet spot") if the DB is unreadable.
        eligible = 0
        try:
            db = RephraseDatabase(self.db_path)
            br = db.stats().get("by_rating", {})
            eligible = br.get("excellent", 0) + br.get("good", 0)
        except Exception:
            pass

        recipe = build_recipe(full_desc, goal_hint=goal, medium_hint=medium,
                              corpus_size=eligible)
        # Apply the deterministic tone filter to the agent's output —
        # the description-folding above gives the LLM a hint, but
        # filter_corpora_by_tones is what actually narrows the
        # recommended-corpora list to tone-matching books. The filter
        # has a definitive-minimum floor so the recipe always lists
        # enough books to train on, even for thin (genre × tone)
        # combos that needed augmentation.
        if ticked_tones and getattr(recipe, "recommended_corpora", None):
            from src.data.tones import filter_corpora_by_tones
            tone_result = filter_corpora_by_tones(
                list(recipe.recommended_corpora), ticked_tones)
            recipe.recommended_corpora = tone_result.corpus_ids
            # Stash so the recipe-render step can surface the status.
            self._last_tone_filter_result = tone_result
        self._current_recipe = recipe

        # Render the recipe as a friendly card
        from src.data.corpus_catalog import CATALOG
        cat_by_id = {e.id: e for e in CATALOG}

        def _corpus_block(ids, header):
            lines = "<br>&nbsp;&nbsp;• ".join(
                f"<b>{cat_by_id[c].name}</b>"
                f" <span style='color:{PALETTE['ink_soft']}'>({cat_by_id[c].license})</span>"
                for c in ids if c in cat_by_id)
            if not lines:
                return ""
            return f"{header}:<br>&nbsp;&nbsp;• {lines}<br>"

        corp_block = _corpus_block(recipe.recommended_corpora,
                                   "Recommended corpora")
        craft_block = _corpus_block(recipe.recommended_craft,
                                    "Genre writing-craft documents")

        # Authors + comps panel — comp titles are PD-only; users
        # interested in modern comps can register them through Add
        # Custom URL with attestation.
        authors_html = ""
        if recipe.recommended_authors:
            authors_html = (
                "Touchstone authors:<br>&nbsp;&nbsp;• "
                + "<br>&nbsp;&nbsp;• ".join(recipe.recommended_authors[:8])
                + "<br>")
        comps_html = ""
        if recipe.recommended_comps:
            comps_html = (
                "Comps (public-domain reference):<br>&nbsp;&nbsp;• "
                + "<br>&nbsp;&nbsp;• ".join(recipe.recommended_comps[:6])
                + "<br>")

        # CONLIT genre baselines — when a canonical genre is detected
        # AND the user has loaded the CONLIT dataset, surface Piper's
        # contemporary-literature stats for that genre as a comparison
        # point ("mystery's avg sentence length is 13.8 words; horror
        # corpora skew longer at ~16"). Empty when CONLIT isn't loaded
        # or the genre isn't in the CONLIT taxonomy.
        conlit_html = ""
        try:
            from src.data.conlit_loader import (
                get_genre_stats_cached, summary_lines,
            )
            genre_stats = get_genre_stats_cached()
            if genre_stats and recipe.detected_genres:
                # Surface the first detected genre that CONLIT covers.
                # (Mystery, scifi, romance, literary — horror, western,
                # fantasy aren't in CONLIT.)
                blocks = []
                for g in recipe.detected_genres:
                    lines = summary_lines(genre_stats, g)
                    if lines:
                        blocks.append(
                            "<br>&nbsp;&nbsp;".join(lines))
                        # Only show the first match — multi-genre recipes
                        # would otherwise produce a wall of stats.
                        break
                if blocks:
                    conlit_html = (
                        "<br>📊 <b>CONLIT genre baseline</b> "
                        "(contemporary lit reference, "
                        "Piper et al.):<br>&nbsp;&nbsp;"
                        + blocks[0] + "<br>")
        except Exception:
            pass

        genres_line = ""
        if recipe.detected_genres:
            from src.data.genres import display_name
            names = ", ".join(display_name(g) for g in recipe.detected_genres)
            genres_line = f"Genres: <b>{names}</b><br>"

        oversample_line = ""
        if recipe.user_voice_oversample > 1:
            oversample_line = (
                f"User-voice oversample: <b>{recipe.user_voice_oversample}×"
                f"</b> "
                f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
                f"(your rephrase rows get repeated so the trained model "
                f"learns *your* voice as the dominant one)"
                f"</span><br>")

        # Tone-filter status line — shows the user *why* the corpus
        # list looks the way it does. We only show it when a non-
        # trivial fallback fired, so the common case (no tones picked
        # OR clean intersection) stays uncluttered.
        tone_status_line = ""
        tone_result = getattr(self, '_last_tone_filter_result', None)
        if (tone_result is not None
                and tone_result.status not in ("opted_out", "intersection")):
            color = (word_ink('warning_ink')
                     if tone_result.status == "augmented_with_genre_pool"
                     else word_ink('ink_faint'))
            tone_status_line = (
                f"<span style='color:{color};font-size:11px;'>"
                f"Tone filter: {tone_result.explain()}"
                f"</span><br>")

        html = (
            f"<b>Recipe</b><br>"
            f"Intent: <b>{recipe.intent}</b> · "
            f"Medium: <b>{recipe.medium}</b> · "
            f"Format: <b>{recipe.export_format}</b><br>"
            f"{genres_line}"
            f"Sources: {', '.join(recipe.source_types) or '—'}<br>"
            f"Base model: <code>{recipe.base_model}</code><br>"
            f"Epochs: {recipe.epochs} · "
            f"LR: {recipe.learning_rate:g} · "
            f"LoRA r: {recipe.lora_r}<br>"
            f"{oversample_line}"
            f"{tone_status_line}"
            f"<br>{corp_block}"
            f"{craft_block}"
            f"{authors_html}"
            f"{comps_html}"
            f"{conlit_html}"
            f"<i>{recipe.summary}</i>")
        self.recommendation_label.setText(html)
        self.recommendation_label.setVisible(True)
        self.apply_recipe_btn.setEnabled(True)

    def _apply_recipe(self):
        """Push every field of the current recipe into the wizard widgets."""
        rec = self._current_recipe
        if rec is None:
            return
        # Source-type checkboxes
        self.src_rephrase_cb.setChecked(SOURCE_REPHRASE in rec.source_types)
        self.src_chat_writing_cb.setChecked(SOURCE_CHAT_WRITING in rec.source_types)
        self.src_chat_general_cb.setChecked(SOURCE_CHAT_GENERAL in rec.source_types)
        self.src_corpus_cb.setChecked(SOURCE_CORPUS in rec.source_types)
        self.src_agent_cb.setChecked(SOURCE_AGENT in rec.source_types)
        self.src_worldbuilding_cb.setChecked(SOURCE_WORLDBUILDING in rec.source_types)
        self.src_character_cb.setChecked(SOURCE_CHARACTER in rec.source_types)
        self.src_plot_cb.setChecked(SOURCE_PLOT in rec.source_types)
        self.src_critique_cb.setChecked(SOURCE_CRITIQUE in rec.source_types)
        # A critique recipe trains the Critiquing task (readiness check +
        # the intent the finished model is registered under).
        if (getattr(rec, "intent", "") == "critique"
                and getattr(self, "task_checkboxes", None)
                and "critique" in self.task_checkboxes):
            for key, cb in self.task_checkboxes.items():
                cb.setChecked(key == "critique")
        # The recipe's base model and settings are the training tool's:
        # kept with the preset (``_applied_preset``) so Save preset… keeps
        # them, with no control here (decision 38).
        from dataclasses import replace
        from src.config.training_presets import TrainingPreset
        base = getattr(self, "_applied_preset", None) or TrainingPreset()
        self._applied_preset = replace(
            base, base_model=rec.base_model, epochs=int(rec.epochs),
            learning_rate=float(rec.learning_rate), lora_r=int(rec.lora_r),
            train_min_rating=rec.min_rating)
        # Format
        for i in range(self.format_combo.count()):
            if self.format_combo.itemData(i) == rec.export_format:
                self.format_combo.setCurrentIndex(i)
                break
        # The recipe's rating floor
        for i in range(self.min_rating_combo.count()):
            if self.min_rating_combo.itemData(i) == rec.min_rating:
                self.min_rating_combo.setCurrentIndex(i)
                break

        QMessageBox.information(
            self, "Recipe Applied",
            f"Settings updated. To pull the recommended corpora, click "
            f"'🌐 Open Corpus Library' and download the {len(rec.recommended_corpora)} "
            f"items the agent suggested.")

    def _open_corpus_library(self):
        """Show the catalog/registry browser so the user can pick or add
        a corpus to download. Each download runs through the adapter
        pipeline and lands as ``corpus`` rows in the unified DB.

        Plumbs the user's current intent + genres + tones into the
        dialog so its Smart Pick button has the context it needs to
        recommend complementary entries.
        """
        intent = ""
        recipe = getattr(self, '_current_recipe', None)
        if recipe is not None:
            intent = (getattr(recipe, "intent", "") or "").lower()
        if not intent:
            try:
                intent = self._infer_intent_from_db()
            except Exception:
                intent = "general"
        ticked_genres = (self.selected_genres()
                          if hasattr(self, 'selected_genres') else [])
        ticked_tones = (self.selected_tones()
                         if hasattr(self, 'selected_tones') else [])
        dlg = _CorpusLibraryDialog(
            self.db_path, self,
            intent=intent,
            genres=ticked_genres,
            tones=ticked_tones,
            llm_generate=self._build_quality_llm_hook())
        dlg.exec()
        # Either way, refresh stats — the user may have ingested more rows
        self._refresh_db_summary()

    def _open_project_import(self):
        """Pull chapters from a Writer Tool project into the training DB.

        The dialog is self-contained: it loads the project, lets the
        user tick chapters, tag them with voice + genre(s), and ingest
        them as corpus rows. Refresh stats afterward so the new rows
        show up in the per-source breakdown.
        """
        dlg = _ProjectImportDialog(self.db_path, self)
        dlg.exec()
        self._refresh_db_summary()


    def _open_pacing_pairs_dialog(self) -> None:
        """Generate pacing-rewrite training pairs using CONLIT baselines.

        Surfaces the dialog that drives ``synthesize_pacing_pairs``.
        Refreshes the DB summary on close so the user sees the new
        rows immediately.
        """
        dlg = _PacingPairsDialog(self.db_path,
                                 selected_collection_keys=
                                 self._selected_collection_keys,
                                 parent=self)
        dlg.exec()
        self._refresh_db_summary()

    def _open_rephrase_pairs_dialog(self) -> None:
        """Synthesize rephrase training pairs from the user's corpora."""
        dlg = _RephrasePairsDialog(
            self.db_path,
            selected_collection_keys=self._selected_collection_keys,
            parent=self)
        dlg.exec()
        self._refresh_db_summary()

    def _open_corpus_filter(self) -> None:
        """Per-corpus checklist for the next export.

        Defaults to all-checked. The selection is stored on the window
        and consumed by ``_write_curated`` when it calls
        ``export_jsonl``.
        """
        dlg = _CorpusFilterDialog(
            self.db_path,
            current_selection=self._selected_collection_keys,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._selected_collection_keys = dlg.selected_keys()
            self._refresh_db_summary()  # update breakdown
            # Also refresh the corpus-filter button label so the user
            # can see at a glance whether they've narrowed the set.
            self._refresh_corpus_filter_button_label()

    def _open_clean_corpus_dialog(self) -> None:
        """Run the text cleaner over every existing DB row.

        Two-phase flow: a dry-run pass first that *reports* what would
        be dropped (categorised by drop reason) and lets the user
        approve before any rows are deleted. Then the actual delete
        runs only on the IDs the user confirmed. Output passages are
        what the model is taught to *generate*, so we drop a row when
        its output_text is junk; if the source is junk but the output
        is real prose, we leave the row alone (the training pipeline
        masks the prompt anyway, so source-side junk doesn't poison
        the loss).
        """
        from src.data.text_cleaner import clean_passage
        from src.data.corpus_adapters import split_text_into_pairs
        from PyQt6.QtWidgets import QMessageBox, QProgressDialog
        from PyQt6.QtCore import Qt as _Qt

        # Dry run — gather the IDs that would be dropped, plus the
        # subset that we can RESCUE by re-chunking. The previous
        # version dropped any row whose output was >2500 chars on
        # the assumption it was junk; in practice that often
        # discards real prose. Now: re-run the splitter on those
        # rows and turn each into many paragraph-pairs.
        try:
            db = RephraseDatabase(self.db_path)
            with db._conn() as c:
                cur = c.execute(
                    "SELECT id, source_type, source_text, output_text, "
                    "voice, genre, character_name, notes, rating "
                    "FROM rephrases")
                rows = cur.fetchall()
        except Exception as e:
            QMessageBox.warning(
                self, "Could not read DB",
                f"Could not read training DB:\n{e}")
            return

        if not rows:
            QMessageBox.information(
                self, "Nothing to clean",
                "Your training database has no rows yet.")
            return

        # Pick a format hint per source_type. Corpus rows tend to come
        # from PG / scraped sources and benefit from the gutenberg
        # pass; everything else uses the plain pass.
        from src.data.rephrase_database import SOURCE_CORPUS
        progress = QProgressDialog(
            "Scanning training rows…", "Cancel", 0, len(rows), self)
        progress.setWindowModality(_Qt.WindowModality.WindowModal)
        to_drop: list = []
        # ``to_rescue`` mirrors ``to_drop`` but also carries the
        # split pairs so we can re-insert them at apply time.
        to_rescue: list = []
        rescued_pair_count = 0
        for i, row in enumerate(rows):
            if i % 50 == 0:
                progress.setValue(i)
                if progress.wasCanceled():
                    return
            fmt_hint = ("gutenberg"
                        if row["source_type"] == SOURCE_CORPUS
                        else "plain")
            # Drop the row when the OUTPUT (what the model learns to
            # generate) is junk. Source-side junk we leave alone —
            # instruction rows mask the prompt at training time so
            # prompt junk doesn't reach the loss.
            _cleaned, drop_reason = clean_passage(
                row["output_text"] or "", format_hint=fmt_hint)
            if not drop_reason:
                continue

            # Rescue path: too-long corpus rows often contain real
            # prose that just needs re-chunking. Run the splitter on
            # the output_text; if it returns ≥1 valid pair, queue
            # the rescue. Other drop_reasons (boilerplate, page
            # numbers, JSON blobs, etc.) are real junk — drop them.
            if (drop_reason == "too_long"
                    and row["source_type"] == SOURCE_CORPUS):
                pairs = split_text_into_pairs(row["output_text"] or "")
                if pairs:
                    to_rescue.append({
                        "id": row["id"],
                        "pairs": pairs,
                        "voice": row["voice"] or "",
                        "genre": row["genre"] or "",
                        "character_name": row["character_name"] or "",
                        "notes": row["notes"] or "",
                        "rating": row["rating"] or "",
                    })
                    rescued_pair_count += len(pairs)
                    continue

            to_drop.append((row["id"], drop_reason,
                            (row["output_text"] or "")[:100]))
        progress.setValue(len(rows))

        if not to_drop and not to_rescue:
            QMessageBox.information(
                self, "No junk found",
                f"Scanned {len(rows)} rows. Nothing matched the junk "
                f"signatures — your data is clean.")
            return

        # Summarise drops by reason + rescue plan for the confirm dialog.
        from collections import Counter
        reason_counts = Counter(r for _, r, _ in to_drop)
        drop_breakdown = "\n".join(
            f"  • {n:,} rows: {reason}"
            for reason, n in reason_counts.most_common())
        rescue_text = ""
        if to_rescue:
            rescue_text = (
                f"\n\n<b>Rescue plan:</b> {len(to_rescue):,} too-long "
                f"corpus rows will be split into "
                f"<b>{rescued_pair_count:,}</b> shorter paragraph "
                f"pairs (and the originals removed) instead of being "
                f"dropped wholesale. Net: "
                f"<b>+{rescued_pair_count - len(to_rescue):,}</b> rows "
                f"after this operation.")
        confirm = QMessageBox(self)
        confirm.setIcon(QMessageBox.Icon.Question)
        confirm.setWindowTitle("Confirm cleanup")
        confirm.setTextFormat(_Qt.TextFormat.RichText)
        if to_drop:
            drop_block = (
                f"<b>{len(to_drop):,}</b> rows match junk signatures "
                f"and will be deleted:<br><pre>{drop_breakdown}</pre>")
        else:
            drop_block = (
                f"<b>0</b> rows match junk signatures (besides the "
                f"rescue plan below).")
        confirm.setText(
            f"Scanned {len(rows):,} rows.<br><br>"
            f"{drop_block}{rescue_text}<br><br>"
            f"Backups go to <code>~/.creativeos/cleanup_backup/</code>.")
        confirm.setStandardButtons(
            QMessageBox.StandardButton.Cancel
            | QMessageBox.StandardButton.Yes)
        confirm.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return

        # Backup + delete + rescue.
        from datetime import datetime as _dt
        backup_dir = Path.home() / ".creativeos" / "cleanup_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = _dt.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"cleanup-{ts}.jsonl"
        import json as _json
        try:
            with open(backup_path, "w", encoding="utf-8") as f:
                for rid, reason, snippet in to_drop:
                    f.write(_json.dumps({
                        "id": rid, "reason": reason,
                        "output_snippet": snippet,
                        "action": "delete"}) + "\n")
                for r in to_rescue:
                    f.write(_json.dumps({
                        "id": r["id"], "reason": "too_long_rescued",
                        "n_pairs": len(r["pairs"]),
                        "action": "rechunk"}) + "\n")
        except Exception as e:
            QMessageBox.warning(
                self, "Backup failed",
                f"Could not write backup file ({e}). Aborting "
                f"cleanup so nothing is lost.")
            return

        # Apply rescues first (insert new pairs), then drop originals
        # + the regular junk rows. Doing rescues first means we never
        # delete a row before its replacement pairs are committed — if
        # something fails mid-flight, the user keeps the original data.
        rescued_inserted = 0
        try:
            for r in to_rescue:
                title = r["notes"]  # parsed by log_corpus_pair
                # Use log_corpus_pair so the new rows go in via the
                # same code path as a fresh ingest — keeping notes,
                # voice, genre, rating, character_name aligned.
                for opener, rest in r["pairs"]:
                    db.log_corpus_pair(
                        prompt=opener,
                        completion=rest,
                        voice=r["voice"],
                        genre=r["genre"],
                        character_name=r["character_name"],
                        notes=r["notes"],
                        rating=r["rating"] or "good",
                    )
                    rescued_inserted += 1
        except Exception as e:
            QMessageBox.warning(
                self, "Rescue partially applied",
                f"Re-chunking failed mid-flight: {e}\n\n"
                f"{rescued_inserted:,} new pairs were inserted. The "
                f"originals were NOT deleted, so nothing is lost. "
                f"Re-run when ready.")
            return

        try:
            # Delete: regular junk rows + the originals of every
            # rescued row (their replacements are already inserted).
            ids = ([rid for rid, _, _ in to_drop]
                   + [r["id"] for r in to_rescue])
            with db._conn() as c:
                # Use parameter chunks of 500 to stay under any SQLite
                # query-length limits on huge corpora.
                CHUNK = 500
                for i in range(0, len(ids), CHUNK):
                    chunk = ids[i:i + CHUNK]
                    placeholders = ",".join("?" * len(chunk))
                    c.execute(
                        f"DELETE FROM rephrases WHERE id IN ({placeholders})",
                        chunk)
        except Exception as e:
            QMessageBox.warning(
                self, "Cleanup failed",
                f"Cleanup partially failed: {e}\n\nBackup is at:\n"
                f"{backup_path}")
            return

        msg = (f"Deleted {len(to_drop):,} junk rows.")
        if to_rescue:
            msg += (f"\nRescued {len(to_rescue):,} too-long rows into "
                    f"{rescued_inserted:,} paragraph pairs "
                    f"(net +{rescued_inserted - len(to_rescue):,}).")
        msg += f"\n\nBackup saved to:\n{backup_path}\n\nRefreshing summary…"
        QMessageBox.information(self, "Cleanup complete", msg)
        self._refresh_db_summary()

    def _open_row_scrubber_dialog(self) -> None:
        """Open the per-row scrubber dialog.

        Mutates row content (output_text) instead of dropping
        rows. Shows per-issue checkboxes with before/after
        examples so the user can preview each fix before applying.
        Backs up the original text of every modified row to
        ~/.creativeos/cleanup_backup/ so the operation is
        reversible by replaying the JSONL.
        """
        dlg = _RowScrubberDialog(self.db_path, parent=self)
        dlg.exec()
        if hasattr(self, "corpus_dashboard"):
            self.corpus_dashboard.refresh()
        self._refresh_db_summary()

    def _open_variability_prune_dialog(self) -> None:
        """Open the variability audit + prune dialog.

        Different from the junk cleaner: this looks at distribution
        (duplicates, oversampling) rather than per-row junk
        signatures. Shows stats per category and drops only what
        the user approves.
        """
        dlg = _VariabilityPruneDialog(self.db_path, parent=self)
        dlg.exec()
        # Refresh dashboard / summary since rows may have been
        # dropped.
        if hasattr(self, "corpus_dashboard"):
            self.corpus_dashboard.refresh()
        self._refresh_db_summary()

    def _open_genre_scope_apply_dialog(
            self, *, initial_genres: Optional[list] = None) -> None:
        """Open the genre-scope apply dialog (preview + delete).

        Drops rows that don't match the inherited Step 1 genre
        scope (with sibling expansion + craft-keep escape). Reuses
        the same composed filter rules as the export pipeline so
        what gets dropped here matches what the trainer would have
        excluded — but persists the change to the DB instead of
        only filtering at export time.
        """
        dlg = _GenreScopeApplyDialog(
            self.db_path,
            initial_genres=initial_genres,
            parent=self)
        dlg.exec()
        if hasattr(self, "corpus_dashboard"):
            self.corpus_dashboard.refresh()
        self._refresh_db_summary()

    def _open_prompt_fit_audit_dialog(
            self, *, initial_genres: Optional[list] = None) -> None:
        """Open the prompt-fit cluster audit dialog.

        Group rows by (source_type, shape), cluster each bucket,
        surface outlier clusters whose sample rows don't match the
        bucket's purpose. The user reviews and approves drops.
        Companion to the always-on heuristic gate that runs in
        ``export_jsonl``: the gate auto-drops obvious garbage; this
        dialog catches systematic drift that needs human eyes.

        ``initial_genres`` (optional) pre-checks the audit's genre
        scope picker — used when the Fix Data picker passes its own
        scope down so the user doesn't have to re-pick the same
        genres in the child dialog.
        """
        dlg = _PromptFitAuditDialog(
            self.db_path, parent=self,
            initial_genres=initial_genres)
        dlg.exec()
        if hasattr(self, "corpus_dashboard"):
            self.corpus_dashboard.refresh()
        self._refresh_db_summary()

    def _open_corpus_browser(self) -> None:
        """Open the searchable DB browser. Read-only — no edits.

        Routed through :class:`_CorpusBrowserDialog` which handles
        free-text search + filters and pages through results 200 at
        a time so a 1.4M-row DB stays responsive.
        """
        dlg = _CorpusBrowserDialog(self.db_path, parent=self)
        dlg.exec()

    def _open_rebuild_corpus_dialog(self) -> None:
        """Drop every row that came from the catalog downloader so the
        user can re-run downloads with the current splitter / cleaner.

        User uploads, project imports, character / worldbuilding / plot
        rows are preserved (they don't carry a ``corpus_id=`` note).
        """
        from PyQt6.QtWidgets import QMessageBox
        try:
            db = RephraseDatabase(self.db_path)
            summary = db.catalog_rows_summary()
        except Exception as e:
            QMessageBox.warning(
                self, "Could not read DB",
                f"Could not read training DB:\n{e}")
            return

        catalog_total = summary.get("total", 0)
        if catalog_total == 0:
            QMessageBox.information(
                self, "Nothing to rebuild",
                "No catalog-downloaded rows found in your training DB. "
                "Manual uploads and project imports are not affected by "
                "this action — only rows that came through the corpus "
                "downloader.")
            return

        by_id = summary.get("by_id", {})
        top = sorted(by_id.items(), key=lambda kv: -kv[1])[:8]
        breakdown = "\n".join(
            f"  • {cid}: {n:,} rows" for cid, n in top)
        if len(by_id) > len(top):
            breakdown += f"\n  • … and {len(by_id) - len(top)} more"

        confirm = QMessageBox(self)
        confirm.setIcon(QMessageBox.Icon.Warning)
        confirm.setWindowTitle("Rebuild downloaded corpus")
        confirm.setText(
            f"Drop <b>{catalog_total:,}</b> rows that came through the "
            f"catalog downloader across <b>{len(by_id)}</b> corpora?<br><br>"
            f"<b>Preserved:</b> manual uploads, project imports, "
            f"character / worldbuilding / plot rows, and any test history."
            f"<br><br>"
            f"<b>Top corpora that will be dropped:</b><pre>{breakdown}</pre>"
            f"A backup JSONL is written to "
            f"<code>~/.creativeos/cleanup_backup/</code> first. After this "
            f"finishes you can re-download the same corpora from the "
            f"Library to pick up the splitter fix.")
        confirm.setStandardButtons(
            QMessageBox.StandardButton.Cancel
            | QMessageBox.StandardButton.Yes)
        confirm.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return

        # Backup before delete: dump the rows-to-be-deleted as JSONL
        # so the user can recover if they change their mind. Same
        # backup directory the cleaner uses.
        from datetime import datetime as _dt
        import json as _json
        backup_dir = Path.home() / ".creativeos" / "cleanup_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = _dt.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"rebuild-{ts}.jsonl"
        try:
            with db._conn() as c:
                cur = c.execute(
                    "SELECT * FROM rephrases "
                    "WHERE notes LIKE '%corpus_id=%'")
                with open(backup_path, "w", encoding="utf-8") as f:
                    for row in cur:
                        f.write(_json.dumps(dict(row),
                                            default=str) + "\n")
        except Exception as e:
            QMessageBox.warning(
                self, "Backup failed",
                f"Could not write backup file ({e}). Aborting "
                f"rebuild so nothing is lost.")
            return

        try:
            n = db.delete_catalog_rows()
        except Exception as e:
            QMessageBox.warning(
                self, "Rebuild failed",
                f"Delete failed: {e}\n\nBackup is at:\n{backup_path}")
            return

        QMessageBox.information(
            self, "Downloads cleared",
            f"Deleted {n:,} catalog-downloaded rows. Backup saved to:\n"
            f"{backup_path}\n\n"
            f"Open the Corpus Library to re-download. New rows will use "
            f"the current splitter (longer openers, balanced rest).")
        self._refresh_db_summary()
        if hasattr(self, "corpus_dashboard"):
            self.corpus_dashboard.refresh()

    def _refresh_corpus_filter_button_label(self) -> None:
        """Reflect the current per-corpus selection in the button text."""
        if not hasattr(self, 'corpus_filter_btn'):
            return
        keys = self._selected_collection_keys
        if keys is None:
            self.corpus_filter_btn.setText("✓ All corpora")
            self.corpus_filter_btn.setStyleSheet("")
        else:
            self.corpus_filter_btn.setText(
                f"✓ {len(keys)} corpus collection(s) selected")
            # Subtle highlight so the user notices they've narrowed
            # the set.
            self.corpus_filter_btn.setStyleSheet(
                f"QPushButton {{ background-color: {PALETTE['warning_tint']}; }}")

    def _export_dataset(self):
        """Write the training set, and with Hold out a validation set the
        validation set beside it (``name.val.jsonl``)."""
        fmt = self.format_combo.currentData()
        if not self._selected_source_types():
            QMessageBox.warning(
                self, "Pick a Source",
                "Tick at least one data source above before exporting.")
            return
        suggested = self.db_path.with_suffix(
            ".dpo.jsonl" if fmt == "dpo" else ".jsonl")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export dataset", str(suggested), "JSONL (*.jsonl)")
        if not path:
            return
        got = self._write_curated(Path(path), fmt)
        if got is None:
            return
        n, _extras = got
        self.dataset_jsonl = Path(path)
        lines = [f"Wrote {n} examples to:\n{path}"]
        if fmt != "raw" and self.val_hold_cb.isChecked():
            from src.data import dataset_split
            try:
                n_train, n_val, val_path = dataset_split.split_file(
                    Path(path), self.val_split_spin.value() / 100.0)
            except Exception as e:
                QMessageBox.warning(self, "Export Failed",
                                    f"The validation set could not be held out: {e}")
                return
            if n_val:
                lines = [f"Training set: {n_train} examples in\n{path}",
                         f"Validation set: {n_val} examples in\n{val_path}"]
            else:
                lines.append("Too few unique examples to hold out a validation set.")
        if fmt == "dpo":
            lines.append("Use with HuggingFace TRL's DPOTrainer to train the model "
                         "to prefer your highly-rated outputs over the ones you "
                         "rated poor/bad.")
        elif fmt != "raw":
            lines.append("Use these files with the training tool, HuggingFace "
                         "Trainer or TRL's SFTTrainer on any machine.")
        try:                                   # the preset bar's recent list
            from src.config.training_presets import add_recent
            add_recent(self._capture_current_preset(
                name=f"{fmt} export · {Path(path).stem}", is_recent=True))
            self._refresh_preset_combo()
        except Exception as e:
            print(f"[dataset curation] recent preset: {e}")
        QMessageBox.information(self, "Exported", "\n\n".join(lines))

    def _build_curation_form(self) -> QFormLayout:
        """Which rows go into the set, and the validation share. The
        rating floor, corpus expansion and purpose fit were on the old
        Train page (decision 38 moved them here)."""
        form = QFormLayout()
        self.min_rating_combo = QComboBox()
        self.min_rating_combo.addItem("Include ⭐ Excellent + 👍 Good only", "good")
        self.min_rating_combo.addItem("Include ⭐ Excellent only", "excellent")
        self.min_rating_combo.addItem("Include all ratings except 👎/✖", "neutral")
        self.min_rating_combo.setToolTip(
            "Filter rows by minimum rating. Negative ratings are NEVER "
            "included in SFT exports — they're only used to build DPO "
            "preference pairs.")
        form.addRow("Min rating:", self.min_rating_combo)

        # Sliding-window corpus expansion: long multi-paragraph corpus
        # rows are sliced into multiple (context, next) pairs at export
        # time. Off by default: the multiplier interacts with the
        # user-voice oversample setting.
        self.expand_corpus_cb = QCheckBox(
            "Expand long corpus rows into sliding-window pairs")
        self.expand_corpus_cb.setToolTip(
            "Slice each multi-paragraph corpus passage into 2-4 "
            "(context, next-paragraph) training pairs. More "
            "supervision per row at varying context lengths — but "
            "multiplies corpus row count 2-4×, which inflates the "
            "user-voice oversample's effect. Leave off unless you "
            "specifically want voice training to dominate the loss.")
        form.addRow("Corpus expansion:", self.expand_corpus_cb)

        # Purpose fit: voice rows drop craft / criticism essays; plot,
        # character and worldbuilding rows keep them but take the genre
        # filter too.
        self.purpose_fit_cb = QCheckBox(
            "Match passages to training purpose (drop off-genre + "
            "craft essays from voice training)")
        self.purpose_fit_cb.setToolTip(
            "Filter rows so each emitted bucket gets passages it "
            "can actually learn from:\n\n"
            "• Voice (corpus bucket): drops craft / criticism / "
            "\"how to write\" essays. They aren't voice exemplars; "
            "use your own writing or CONLIT corpora to teach voice.\n"
            "• Plot / character / worldbuilding: KEEPS craft essays "
            "(they teach structure explicitly), but applies the "
            "genre filter across these buckets too — so a horror "
            "plot row won't bleed into a romance training set.\n\n"
            "Off by default for backward compatibility.")
        form.addRow("Purpose fit:", self.purpose_fit_cb)

        val_row = QHBoxLayout()
        self.val_hold_cb = QCheckBox("Hold out a validation set")
        self.val_hold_cb.setChecked(True)
        self.val_hold_cb.setToolTip(
            "Write a second file beside the export (name.val.jsonl) with "
            "this share of the unique examples. Copies of an example "
            "always stay on one side, so validation can't leak. The raw "
            "row dump is never split.")
        val_row.addWidget(self.val_hold_cb)
        self.val_split_spin = QSpinBox()
        self.val_split_spin.setRange(5, 30)
        self.val_split_spin.setSuffix(" %")
        self.val_split_spin.setValue(15)
        self.val_split_spin.setMaximumWidth(150)
        self.val_split_spin.setToolTip(
            "Share of unique examples held out for validation.")
        self.val_hold_cb.toggled.connect(self.val_split_spin.setEnabled)
        val_row.addWidget(self.val_split_spin)
        val_row.addStretch()
        form.addRow("Validation:", val_row)
        return form

    # ── Tasks and dataset readiness ──

    def _build_task_readiness_group(self) -> QGroupBox:
        from src.ai.training_insights import TASKS, TASK_ORDER
        box = QGroupBox("🎯 Tasks && dataset readiness")
        v = QVBoxLayout(box)
        row = QHBoxLayout()
        row.addWidget(QLabel("For:"))
        self.task_checkboxes = {}
        for key in TASK_ORDER:
            spec = TASKS[key]
            cb = QCheckBox(spec.label)
            cb.setToolTip(
                f"{spec.description}\n\nEffective examples needed: "
                f"minimum {spec.minimum:,}, recommended {spec.recommended:,}, "
                f"strong {spec.strong:,}.")
            cb.setChecked(key == "rephrase")
            cb.toggled.connect(self._on_tasks_changed)
            self.task_checkboxes[key] = cb
            row.addWidget(cb)
        row.addStretch()
        self.analyze_dataset_btn = QPushButton("📊 Analyze dataset")
        self.analyze_dataset_btn.setToolTip(
            "Export the data selected above and measure its size and "
            "quality against the chosen task(s): unique examples, "
            "duplicates, defects, ratings, and per-task coverage vs. the "
            "examples needed.")
        self.analyze_dataset_btn.clicked.connect(self._analyze_dataset_clicked)
        row.addWidget(self.analyze_dataset_btn)
        v.addLayout(row)
        self.readiness_label = QLabel(
            f"<span style='color:{PALETTE['ink_soft']}'>Pick the task(s) and click "
            "<b>Analyze dataset</b> to see how many examples you have vs. "
            "how many the task needs.</span>")
        self.readiness_label.setWordWrap(True)
        self.readiness_label.setTextFormat(Qt.TextFormat.RichText)
        self.readiness_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['surface_soft']}; border-radius: 4px;")
        v.addWidget(self.readiness_label)
        self._last_readiness = None
        return box


    def _selected_tasks(self) -> list:
        tasks = [k for k, cb in getattr(self, "task_checkboxes", {}).items()
                 if cb.isChecked()]
        return tasks or ["rephrase"]

    def _on_tasks_changed(self, _checked: bool = False) -> None:
        # A previous analysis no longer matches the selection.
        if getattr(self, "_last_readiness", None) is not None:
            self.readiness_label.setText(
                f"<span style='color:{word_ink('warning_ink')}'>Task selection changed — click "
                "<b>Analyze dataset</b> again for updated numbers.</span>")
            self._last_readiness = None
        # Critique data lives in its own source bucket.
        if (_checked and self.task_checkboxes.get("critique")
                and self.task_checkboxes["critique"].isChecked()
                and not self.src_critique_cb.isChecked()):
            self.src_critique_cb.setChecked(True)
        if (_checked and self.task_checkboxes.get("worldbuilding")
                and self.task_checkboxes["worldbuilding"].isChecked()
                and not self.src_worldbuilding_cb.isChecked()):
            self.src_worldbuilding_cb.setChecked(True)

    def _analyze_dataset_clicked(self) -> None:
        prep = self._prepare_training_dataset()
        if prep is None:
            return
        dataset_path = prep[0]
        from src.ui.training_insights_widgets import ReadinessWorker
        self.analyze_dataset_btn.setEnabled(False)
        self.readiness_label.setText(
            f"<span style='color:{PALETTE['ink_soft']}'>Analyzing dataset…</span>")
        self._readiness_worker = ReadinessWorker(
            dataset_path, self._selected_tasks(),
            eval_fraction=self.val_split_spin.value() / 100.0, parent=self)
        self._readiness_worker.finished_ok.connect(self._on_readiness_ready)
        self._readiness_worker.failed.connect(self._on_readiness_failed)
        self._readiness_worker.start()

    def _on_readiness_ready(self, report) -> None:
        from src.ui.training_insights_widgets import readiness_html
        self.analyze_dataset_btn.setEnabled(True)
        self._last_readiness = report
        self.readiness_label.setText(readiness_html(report))

    def _on_readiness_failed(self, msg: str) -> None:
        self.analyze_dataset_btn.setEnabled(True)
        self.readiness_label.setText(
            f"<span style='color:{word_ink('error_ink')}'>Analysis failed: {msg}</span>")

    def _open_smart_pick(self) -> None:
        """Open the smart-pick corpus downloader dialog.

        Resolves the user's current intent + genres + tones and
        passes them to ``_SmartDownloadDialog``, which runs the
        recommender (deterministic + optional LLM agentic
        refinement when an LLM is configured) and lets the user
        review + confirm before any downloads start.
        """
        intent = ""
        recipe = getattr(self, '_current_recipe', None)
        if recipe is not None:
            intent = (getattr(recipe, "intent", "") or "").lower()
        if not intent:
            try:
                intent = self._infer_intent_from_db()
            except Exception:
                intent = "general"

        ticked_genres = (self.selected_genres()
                          if hasattr(self, 'selected_genres') else [])
        ticked_tones = (self.selected_tones()
                         if hasattr(self, 'selected_tones') else [])

        if not ticked_genres and not ticked_tones:
            QMessageBox.information(
                self, "Pick genres or tones first",
                "The smart-pick recommender uses the genres and "
                "tones you've ticked on the main page to decide which "
                "corpora to suggest. Tick at least one before "
                "opening this dialog.")
            return

        dlg = _SmartDownloadDialog(
            db_path=self.db_path,
            intent=intent,
            genres=ticked_genres,
            tones=ticked_tones,
            llm_generate=self._build_quality_llm_hook(),
            parent=self)
        dlg.exec()
        # Refresh the DB summary line so any newly-ingested rows
        # show up in the count immediately.
        try:
            self._refresh_db_summary()
        except Exception:
            pass

    def _open_corpus_quality_check(self) -> None:
        """Corpus quality preview. The dialog's Continue and Cancel
        buttons both close it without action — only the Clean button
        triggers the cleaner."""
        # Reuse the dataset-prep pipeline: checks there is data and a
        # source, as the export does.
        prep = self._prepare_training_dataset()
        if prep is None:
            return  # helper already showed the warning
        dataset_path, _n_rows, _extras = prep

        llm_generate = self._build_quality_llm_hook()

        intent = ""
        recipe = getattr(self, '_current_recipe', None)
        if recipe is not None:
            intent = (getattr(recipe, "intent", "") or "").lower()
        if not intent:
            try:
                intent = self._infer_intent_from_db()
            except Exception:
                intent = "general"

        ticked_genres = (self.selected_genres()
                          if hasattr(self, 'selected_genres') else [])
        ticked_tones = (self.selected_tones()
                         if hasattr(self, 'selected_tones') else [])

        dlg = _CorpusQualityDialog(
            jsonl_path=dataset_path,
            intent=intent,
            selected_genres=ticked_genres,
            selected_tones=ticked_tones,
            llm_generate=llm_generate,
            parent=self)
        # Continue only closes the dialog here.
        try:
            dlg.continue_btn.setText("✓ Looks good")
            dlg.continue_btn.setToolTip(
                "Close the dialog. The quality check is informational "
                "only.")
        except Exception:
            pass

        result = dlg.exec()
        # Clean opens the cleaner.
        if result == _CorpusQualityDialog.CLEAN_REQUESTED:
            try:
                self._open_clean_corpus_dialog()
            except Exception as e:
                QMessageBox.warning(
                    self, "Cleaner unavailable",
                    f"Could not open cleaner: {e}")

    def _build_quality_llm_hook(self):
        """Return a ``(prompt, system) -> str`` callable that uses
        the configured CreativeOS LLM, or ``None`` when no LLM is
        available. Used by both the standalone quality check and
        the pre-training gate so they get identical AI-opinion
        behaviour."""
        try:
            from src.config.creativeos_config import get_creativeos_config
            cfg = get_creativeos_config()
            if cfg.get("disable_all_ai") or not cfg.has_llm_configured():
                return None
            from src.ai.llm_client import (
                LLMClient, LLMProvider, HuggingFaceConfig,
            )
            s = cfg.shared_llm_settings()
            if (s.get("prefer_local_model")
                    and s.get("enable_local_models")
                    and s.get("local_model_id")):
                is_mlx = "mlx" in s["local_model_id"].lower()
                hf_config = HuggingFaceConfig(
                    model_id=s["local_model_id"], use_local=True,
                    device=s.get("local_model_device", "auto"),
                    quantization=(
                        s.get("local_model_quantization", "none")
                        if s.get("local_model_quantization") != "none"
                        else None),
                )
                provider = (LLMProvider.MLX_LOCAL if is_mlx
                            else LLMProvider.HUGGINGFACE_LOCAL)
                llm = LLMClient(provider=provider, hf_config=hf_config)
            else:
                from src.ai.provider_names import provider_for_name
                provider_name = s.get("default_llm", "claude")
                api_key = (
                    s.get("claude_api_key")
                    if provider_name == "claude"
                    else s.get("chatgpt_api_key")
                    if provider_name in ("chatgpt", "openai")
                    else s.get("gemini_api_key"))
                if not api_key:
                    return None
                llm = LLMClient(
                    provider=provider_for_name(provider_name),
                    api_key=api_key)
            return lambda prompt, system: llm.generate_text(
                prompt, system, max_tokens=600, temperature=0.3)
        except Exception:
            return None


    def _write_curated(self, path: Path, fmt: str):
        """Write the curated set to ``path`` in ``fmt``: the rating
        floor, the ticked sources, genres and collections, the recipe's
        user-voice oversample, corpus expansion and purpose fit. Returns
        ``(n_rows, extras)``, or None (the writer has been told why)."""
        min_rating = self.min_rating_combo.currentData()
        sources = self._selected_source_types()
        if not sources:
            QMessageBox.warning(
                self, "Pick a Source",
                "Tick at least one data source above first.")
            return None
        try:
            db = RephraseDatabase(self.db_path)
            if fmt != "raw":
                # Per-source eligible row counts at the current rating
                # threshold (``counts_by_source``).
                breakdown = db.counts_by_source(
                    min_rating=min_rating, only_accepted=True)
                if sum(breakdown.get(st, 0) for st in sources) == 0:
                    QMessageBox.warning(
                        self, "No Data",
                        f"None of the selected sources have rows that pass "
                        f"the '{min_rating}' rating filter.")
                    return None
            oversample = 1
            recipe = getattr(self, '_current_recipe', None)
            if recipe is not None:
                oversample = max(1, int(
                    getattr(recipe, "user_voice_oversample", 1)))
            ticked_genres = self.selected_genres()
            n = db.export_jsonl(
                path, fmt=fmt, min_rating=min_rating,
                source_types=sources,
                user_voice_oversample=oversample,
                genre_filter=ticked_genres or None,
                corpus_collection_keys=self._selected_collection_keys,
                expand_corpus_windows=self.expand_corpus_cb.isChecked(),
                enforce_purpose_fit=self.purpose_fit_cb.isChecked())
        except Exception as e:
            QMessageBox.warning(self, "Dataset Error",
                                f"Could not prepare the dataset: {e}")
            return None
        return n, {"oversample": oversample, "ticked_genres": ticked_genres}

    def _prepare_training_dataset(self):
        """The curated set as instruction rows in a scratch file, for
        Analyze dataset and the quality check. Returns ``(jsonl_path,
        n_rows, extras)`` or None."""
        import tempfile
        tmp = Path(tempfile.gettempdir()) / "creativeos_curation_preview.jsonl"
        got = self._write_curated(tmp, "instruction")
        if got is None:
            return None
        n, extras = got
        if n == 0:
            QMessageBox.warning(self, "No Data", "Export produced 0 examples.")
            return None
        return tmp, n, extras


    # Training intent → the writing-tool task it can serve.
    _INTENT_TASK_KEYS = {
        "critique": "model_for_critique",
        "worldbuilding": "model_for_worldbuilding",
        "character": "model_for_character",
        "plot": "model_for_plot",
        "rephrase": "model_for_rephrase",
        "voice": "model_for_rephrase",
    }



    def _infer_intent_from_db(self) -> str:
        """Guess training intent from the dominant source_type in the
        user's database.

        Used as a fallback for legacy registry entries that pre-date
        the ``intent`` field. The dominant source_type in the DB at
        training time was almost certainly the dominant source_type
        the model was trained on — there's no per-run snapshot of
        what data fed which run, but the DB at "now" is the closest
        proxy we have.

        Returns the canonical intent key ("voice", "rephrase", "plot",
        "worldbuilding", "character", "chat") for the dominant
        source_type, or "rephrase" if the DB is empty / unreadable.
        """
        try:
            from src.data.rephrase_database import (
                SOURCE_CORPUS, SOURCE_REPHRASE, SOURCE_PLOT,
                SOURCE_WORLDBUILDING, SOURCE_CHARACTER,
                SOURCE_CHAT_WRITING, SOURCE_CHAT_GENERAL,
            )
            with RephraseDatabase(self.db_path)._conn() as c:
                cur = c.execute(
                    "SELECT source_type, COUNT(*) n FROM rephrases "
                    "GROUP BY source_type ORDER BY n DESC LIMIT 1")
                row = cur.fetchone()
                if not row:
                    return "rephrase"
                dominant = row[0]
        except Exception:
            return "rephrase"

        # Map source_type → intent. SOURCE_CORPUS is the voice /
        # continuation training mode; the other source types map to
        # their generation tasks. Chat sources fold into "chat" since
        # they share the same prompt-as-instruction shape.
        return {
            SOURCE_CORPUS: "voice",
            SOURCE_REPHRASE: "rephrase",
            SOURCE_PLOT: "plot",
            SOURCE_WORLDBUILDING: "worldbuilding",
            SOURCE_CHARACTER: "character",
            SOURCE_CHAT_WRITING: "chat",
            SOURCE_CHAT_GENERAL: "chat",
            "draft_revision": "chat",                       # A.26
        }.get(dominant, "rephrase")


    # ── Navigation ──



# ── Corpus Library dialog ──────────────────────────────────────

#: The name it had while it also trained models (kept for code that imports it).
TrainingToolWindow = DatasetCurationWindow


class _CorpusDownloadWorker(QThread):
    """Runs the corpus download + adapter pipeline off the UI thread.

    The ``progress`` signal carries a ``(current, total, label)``
    triple — total is ``0`` when indeterminate (HF datasets without
    a known total, HTTP servers without ``Content-Length``). The
    label changes when the worker switches phases (downloading →
    streaming → writing) so the receiving widget can reset its
    bar's scale at phase boundaries.
    """

    log = pyqtSignal(str)
    progress = pyqtSignal(int, int, str)  # current, total, label
    finished_ok = pyqtSignal(int)  # passages logged
    failed = pyqtSignal(str)

    def __init__(self, entry, db_path: Path):
        super().__init__()
        self.entry = entry
        self.db_path = db_path

    def run(self):
        try:
            from src.data.rephrase_database import RephraseDatabase
            from src.data.corpus_downloader import (
                ingest, CorpusLicenseError,
            )
            db = RephraseDatabase(self.db_path)
            result = ingest(
                self.entry, db=db,
                on_progress=lambda c, t, lbl: self.progress.emit(c, t, lbl),
                on_log=lambda s: self.log.emit(s),
            )
            self.finished_ok.emit(result.passages_logged)
        except CorpusLicenseError as e:
            self.failed.emit(str(e))
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(f"Download/parse failed: {e}")


class _SmartDownloadDialog(QDialog):
    """Smart-pick corpus downloader.

    Runs :func:`corpus_recommender.recommend_downloads` against
    the user's current Step-1 selection (genres, tones, intent),
    excludes anything already in the DB, and shows the top N
    suggestions with per-entry rationale. The user reviews,
    optionally deselects entries, and clicks Download — the
    dialog drives a sequential batch through
    :class:`_CorpusDownloadWorker` so downloads don't all race.

    Why not auto-download everything? Because corpora vary 100×
    in size, license, and quality. The recommender narrows the
    catalog to a handful of high-value picks; the user gets the
    final say on which ones land in their DB.
    """

    def __init__(self, *,
                 db_path: Path,
                 intent: str,
                 genres: List[str],
                 tones: List[str],
                 llm_generate=None,
                 parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._intent = intent
        self._genres = genres
        self._tones = tones
        self._llm_generate = llm_generate
        self._suggestions: list = []
        self._row_widgets: list = []  # (checkbox, suggestion)
        self._download_queue: list = []
        self._current_worker: Optional[_CorpusDownloadWorker] = None
        self._completed: list = []
        self._failed: list = []

        self.setWindowTitle("Smart-pick corpora")
        self.setMinimumSize(720, 540)
        self._build_ui()
        self._populate()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("<b>Smart-pick corpora</b>")
        f = title.font(); f.setPointSize(13); title.setFont(f)
        layout.addWidget(title)

        intro = QLabel(
            f"Recommendations for the current selection "
            f"(intent: <b>{self._intent or 'general'}</b>, "
            f"genres: {self._genres or '—'}, "
            f"tones: {self._tones or '—'}). Already-ingested "
            f"corpora are skipped. Deselect any you don't want, "
            f"then click Download.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding-bottom: 6px;")
        layout.addWidget(intro)

        # Suggestions list — populated in _populate.
        from PyQt6.QtWidgets import QScrollArea, QFrame
        self._list_widget = QWidget()
        self._list_layout = QVBoxLayout(self._list_widget)
        self._list_layout.setSpacing(6)
        self._list_layout.setContentsMargins(2, 2, 2, 2)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._list_widget)
        layout.addWidget(scroll, 1)

        # Footer status + buttons.
        self._status_label = QLabel("")
        self._status_label.setWordWrap(True)
        self._status_label.setStyleSheet(
            f"color: {PALETTE['ink_soft']}; padding-top: 4px;")
        layout.addWidget(self._status_label)

        actions = QHBoxLayout()
        self._cancel_btn = stay_plain(QPushButton("Cancel"))
        self._cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self._cancel_btn)
        self._refresh_btn = QPushButton("⟳ Re-recommend")
        self._refresh_btn.clicked.connect(self._populate)
        self._refresh_btn.setToolTip(
            "Re-run the recommender. Useful after you've "
            "ingested data outside this dialog and want fresh "
            "picks that account for it.")
        actions.addWidget(self._refresh_btn)
        actions.addStretch()
        self._download_btn = QPushButton("📥 Download selected")
        make_main(self._download_btn, pad="6px 14px", bold=True)
        self._download_btn.clicked.connect(self._on_download_clicked)
        actions.addWidget(self._download_btn)
        layout.addLayout(actions)

    def _populate(self):
        from src.data.corpus_recommender import recommend_downloads
        # Clear existing rows.
        for w, _ in self._row_widgets:
            w.parentWidget().deleteLater()
        self._row_widgets = []

        try:
            self._suggestions = recommend_downloads(
                intent=self._intent,
                genres=self._genres,
                tones=self._tones,
                db_path=self.db_path,
                max_suggestions=5,
                llm_generate=self._llm_generate)
        except Exception as e:
            self._status_label.setText(
                f"<span style='color:{word_ink('error_ink')};'>"
                f"Couldn't run recommender: {e}</span>")
            return

        if not self._suggestions:
            self._status_label.setText(
                "<i>No recommendations — either you've already "
                "ingested everything relevant to your selection, "
                "or no genres/tones are ticked. Pick some on "
                "the main page and re-open this dialog.</i>")
            self._download_btn.setEnabled(False)
            return

        for s in self._suggestions:
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(8, 6, 8, 6)
            cb = QCheckBox()
            cb.setChecked(True)
            row.addWidget(cb)
            text = (
                f"<div><b>{s.name}</b> "
                f"<span style='color:{PALETTE['ink_soft']};'>"
                f"({s.size_kb} KB · {s.license})</span></div>"
                f"<div style='color:{PALETTE['ink']};font-size:11px;"
                f"margin-top:2px;'>{s.reason}</div>")
            label = QLabel(text)
            label.setWordWrap(True)
            row.addWidget(label, 1)
            row_widget.setStyleSheet(
                f"QWidget {{ background: {PALETTE['surface_soft']}; border-radius: 4px; "
                f"border-left: 3px solid {PALETTE['primary_light']}; }}")
            self._list_layout.addWidget(row_widget)
            self._row_widgets.append((cb, s))

        self._status_label.setText(
            f"{len(self._suggestions)} suggestions "
            f"(deselect any you don't want).")
        self._download_btn.setEnabled(True)

    def _on_download_clicked(self):
        # Build the download queue from selected rows.
        self._download_queue = [
            s for cb, s in self._row_widgets if cb.isChecked()]
        if not self._download_queue:
            self._status_label.setText(
                f"<span style='color:{word_ink('warning_ink')};'>"
                "Pick at least one entry to download.</span>")
            return
        self._completed = []
        self._failed = []
        self._cancel_btn.setEnabled(False)
        self._refresh_btn.setEnabled(False)
        self._download_btn.setEnabled(False)
        self._status_label.setText(
            f"Starting download of {len(self._download_queue)} "
            f"corpora…")
        self._dispatch_next()

    def _dispatch_next(self):
        if not self._download_queue:
            self._on_all_downloads_done()
            return
        sugg = self._download_queue.pop(0)
        self._status_label.setText(
            f"Downloading <b>{sugg.name}</b> "
            f"({len(self._completed) + 1} of "
            f"{len(self._completed) + 1 + len(self._download_queue)})…")
        worker = _CorpusDownloadWorker(
            sugg.catalog_entry, self.db_path)
        worker.finished_ok.connect(
            lambda n_passages, s=sugg: self._on_one_done(s, n_passages))
        worker.failed.connect(
            lambda msg, s=sugg: self._on_one_failed(s, msg))
        self._current_worker = worker
        worker.start()

    def _on_one_done(self, sugg, n_passages: int):
        self._completed.append((sugg, n_passages))
        self._dispatch_next()

    def _on_one_failed(self, sugg, msg: str):
        self._failed.append((sugg, msg))
        self._dispatch_next()

    def _on_all_downloads_done(self):
        self._cancel_btn.setEnabled(True)
        self._refresh_btn.setEnabled(True)
        self._download_btn.setEnabled(True)
        msg_parts = []
        if self._completed:
            total_rows = sum(n for _, n in self._completed)
            msg_parts.append(
                f"✅ Downloaded {len(self._completed)} corpora "
                f"({total_rows} rows logged).")
        if self._failed:
            msg_parts.append(
                f"⚠️ {len(self._failed)} failed.")
            for s, m in self._failed:
                msg_parts.append(f"  • {s.name}: {m[:100]}")
        self._status_label.setText("<br>".join(msg_parts))
        # Auto-close on full success after a brief pause; leave
        # open on partial failure so the user can read errors.
        if self._completed and not self._failed:
            QTimer.singleShot(1200, self.accept)


class _CorpusLibraryDialog(QDialog):
    """Browse the catalog + custom registry, tick what to download,
    bulk-ingest with one click. Already-downloaded corpora carry a
    ✓ marker so the user can see at a glance what's still missing.
    """

    def __init__(self, db_path: Path, parent=None,
                 *,
                 intent: str = "",
                 genres: Optional[List[str]] = None,
                 tones: Optional[List[str]] = None,
                 llm_generate=None):
        """Args:
            intent / genres / tones: user's current Step-1 selection.
                Powers the Smart Pick button — the recommender uses
                them to score candidates. Defaults are safe:
                ``intent=""`` plus empty lists make Smart Pick show a
                "tick a genre first" message rather than crashing.
            llm_generate: optional ``(prompt, system) -> str``. When
                provided, Smart Pick uses agentic LLM refinement on
                top of the deterministic ranker.
        """
        super().__init__(parent)
        self.db_path = db_path
        self._smart_intent = intent
        self._smart_genres = list(genres or [])
        self._smart_tones = list(tones or [])
        self._smart_llm = llm_generate
        # Persistent checked-state set. Survives across filter
        # changes — the search / kind dropdown both rebuild the
        # visible list, but a row that gets filtered out keeps its
        # check state in this set so it returns checked when the
        # filter changes back. The previous implementation read
        # check state from the visible list_widget alone, so
        # filtered-out items lost their ticks.
        self._checked_ids: set = set()
        self.setWindowTitle("Corpus Library")
        fit_to_screen(self, 820, 600)          # opens within the screen (U.3b)
        self.setMinimumSize(640, 460)
        self._init_ui()
        self._refresh_list()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        intro = QLabel(
            "Tick the corpora you want and hit <b>⬇ Download checked</b>. "
            "Built-in entries are public-domain or permissively-licensed; "
            "custom URLs require attestation. ✓ marks corpora already in "
            "your training DB.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        # ── Filter row ──
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Filter:"))
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(
            "search by name, author, tag, license, genre…")
        self.filter_edit.textChanged.connect(self._refresh_list)
        filter_row.addWidget(self.filter_edit, 1)

        self.kind_combo = QComboBox()
        for label, value in (("All entries", "all"),
                             ("Built-in catalog", "builtin"),
                             ("Custom (user-added)", "custom"),
                             ("Already downloaded", "downloaded"),
                             ("Not yet downloaded", "missing")):
            self.kind_combo.addItem(label, value)
        self.kind_combo.currentIndexChanged.connect(self._refresh_list)
        filter_row.addWidget(self.kind_combo)
        layout.addLayout(filter_row)

        # ── Quick actions ──
        quick = QHBoxLayout()
        for label, slot in (
            ("Check all (visible)",   self._check_all_visible),
            ("Uncheck all",           self._uncheck_all),
            ("Check missing PD only", self._check_missing_pd),
        ):
            b = stay_plain(QPushButton(label))
            b.clicked.connect(slot)
            quick.addWidget(b)
        # Smart Pick — runs the recommender against the user's
        # current intent + genres + tones and ticks the suggested
        # rows in this dialog. Distinct visual treatment so it
        # stands out as the "do the smart thing" path next to the
        # generic Check-all/Uncheck-all defaults.
        self.smart_pick_btn = QPushButton("🎯 Smart Pick…")
        plain(self.smart_pick_btn, 13, "4px 10px", bold=True)
        self.smart_pick_btn.setToolTip(
            "Smart Pick: recommend a small set of catalog entries to "
            "download based on the wizard's current intent / genres / "
            "tones. Skips already-ingested corpora and (when an LLM is "
            "configured) uses agentic refinement to pick complementary "
            "picks. Refreshes this list when it finishes.")
        self.smart_pick_btn.clicked.connect(
            self._on_smart_pick_clicked)
        quick.addWidget(self.smart_pick_btn)
        quick.addStretch()
        layout.addLayout(quick)
        flow_row(quick)                        # wraps when narrow (U.3b)

        # ── List ──
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        # Keep highlighting (used by the Add/Remove buttons) alongside
        # the per-row checkboxes that drive bulk download.
        self.list_widget.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        # Two slots on itemChanged:
        #   1. Mirror the visible row's check state into
        #      ``self._checked_ids`` so a subsequent filter change
        #      can restore it.
        #   2. Refresh the status line summary.
        self.list_widget.itemChanged.connect(self._on_item_check_changed)
        self.list_widget.itemChanged.connect(self._update_status)
        layout.addWidget(self.list_widget, 1)

        # ── Status footer ──
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['surface_soft']}; "
            f"border-radius: 4px; font-size: 11px; color: {PALETTE['ink']};")
        layout.addWidget(self.status_label)

        # ── Progress + log ──
        # Two-tier progress: top label says which entry of N is
        # currently being processed; the QProgressBar shows the
        # *current* entry's bytes-or-rows-or-pairs progress so the
        # user gets motion even for huge HF streams that don't
        # increment the entry counter for many minutes.
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet(f"font-size: 11px; color: {PALETTE['ink_soft']};")
        layout.addWidget(self.progress_label)

        self.aggregate_bar = QProgressBar()
        self.aggregate_bar.setRange(0, 1)
        self.aggregate_bar.setValue(0)
        self.aggregate_bar.setFormat("%p% — %v of %m corpora")
        self.aggregate_bar.setVisible(False)
        layout.addWidget(self.aggregate_bar)

        self.entry_bar = QProgressBar()
        self.entry_bar.setRange(0, 1)
        self.entry_bar.setValue(0)
        self.entry_bar.setFormat("%p%")
        self.entry_bar.setVisible(False)
        layout.addWidget(self.entry_bar)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(110)
        self.log_box.setStyleSheet(
            "font-family: monospace; font-size: 11px; "
            f"background-color: {PALETTE['console_bg']}; color: {word_ink('border_strong', 'console_bg')};")
        layout.addWidget(self.log_box)
        self.log_heading = fold_log(self.log_box)

        # ── Action buttons ──
        btn_row = QHBoxLayout()
        self.download_btn = QPushButton("⬇ Download checked")
        make_main(self.download_btn, pad="6px 14px", bold=True)
        self.download_btn.setToolTip(
            "Download every checked entry that isn't already "
            "ingested. Already-downloaded entries are skipped.")
        self.download_btn.clicked.connect(self._download_checked)
        btn_row.addWidget(self.download_btn)

        # The "use for training" path closes the loop the user
        # cares about: take this curated subset, make sure
        # everything's downloaded, then set it as the active
        # training filter so the next training run uses ONLY
        # these corpora.
        self.use_for_training_btn = QPushButton(
            "🎯 Use checked for training")
        plain(self.use_for_training_btn, 13, "6px 14px", bold=True)
        self.use_for_training_btn.setToolTip(
            "Build a training-ready subset from what's checked: "
            "downloads anything not yet ingested, then sets this "
            "selection as the active corpus filter so the next "
            "export uses ONLY these corpora. Optionally "
            "runs the cleaner first.")
        self.use_for_training_btn.clicked.connect(
            self._on_use_for_training_clicked)
        btn_row.addWidget(self.use_for_training_btn)

        # S.1: the second 🎯 Smart Pick… that sat here is gone; the one beside
        # the Check buttons runs the same handler.


        self.add_btn = QPushButton("➕ Add Custom URL…")
        self.add_btn.setToolTip(
            "Register your own corpus URL. Attestation required.")
        self.add_btn.clicked.connect(self._add_custom)
        btn_row.addWidget(self.add_btn)

        self.add_local_btn = QPushButton("📁 Add Local Folder / Zip…")
        self.add_local_btn.setToolTip(
            "Register a corpus you already have on disk — a folder of "
            "text files or a zip archive. Tagged with genre + voice, "
            "shows up here as a checkable row, can be re-ingested, and "
            "the genre filter routes it to matching fine-tunes.")
        self.add_local_btn.clicked.connect(self._add_local_corpus)
        btn_row.addWidget(self.add_local_btn)

        self.remove_btn = QPushButton("🗑 Remove highlighted")
        self.remove_btn.setToolTip(
            "Remove the highlighted user-added entry (built-in catalog "
            "can't be deleted). Operates on the highlighted row, not "
            "the checked rows.")
        self.remove_btn.clicked.connect(self._remove_selected)
        btn_row.addWidget(self.remove_btn)
        btn_row.addStretch()

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)
        # U.3b: shorter words, then wrap, in a narrow window; Close stays right.
        short_label(self.download_btn, "⬇ Download")
        short_label(self.use_for_training_btn, "🎯 Use for training")
        short_label(self.add_btn, "➕ Add URL…")
        short_label(self.add_local_btn, "📁 Add folder…")
        short_label(self.remove_btn, "🗑 Remove")
        flow_row(btn_row)

    # ── List rendering ──

    def _ingested_ids(self) -> set:
        """Catalog ids that already have rows in the DB.

        Cheap query — looks at the DISTINCT notes prefix and parses
        ``corpus_id=…`` tokens out, the same logic as
        ``src.data.corpus_recommender._ingested_corpus_ids``.
        """
        ids = set()
        try:
            db = RephraseDatabase(self.db_path)
            with db._conn() as c:
                cur = c.execute(
                    "SELECT DISTINCT notes FROM rephrases "
                    "WHERE source_type = 'corpus' AND notes LIKE 'corpus_id=%'")
                for row in cur:
                    notes = row["notes"] or ""
                    tok = notes.split(maxsplit=1)[0] if notes else ""
                    if tok.startswith("corpus_id="):
                        ids.add(tok.split("=", 1)[1])
        except Exception:
            pass
        return ids

    def _refresh_list(self):
        from src.data.corpus_registry import (
            all_entries, license_label_for, builtin_ids,
        )
        ingested = self._ingested_ids()
        builtins = builtin_ids()
        kind = self.kind_combo.currentData() or "all"
        q = (self.filter_edit.text() or "").strip().lower()

        # Preserve the user's check state across refreshes — read
        # from the persistent ``_checked_ids`` set rather than the
        # visible list, so rows filtered out by the current search
        # / kind combo keep their ticks for when the filter
        # changes back.
        previously_checked = set(self._checked_ids)

        self.list_widget.blockSignals(True)
        try:
            self.list_widget.clear()
            for e in all_entries():
                # Filter: kind
                is_builtin = e.id in builtins
                is_downloaded = e.id in ingested
                if kind == "builtin" and not is_builtin:
                    continue
                if kind == "custom" and is_builtin:
                    continue
                if kind == "downloaded" and not is_downloaded:
                    continue
                if kind == "missing" and is_downloaded:
                    continue

                # Filter: text search across name + id + tags + author +
                # license + description. Including ``id`` lets users
                # type slugs ("gutenberg-frankenstein", "hf-pg19") and
                # land on the right row instantly.
                if q:
                    haystack = " ".join((
                        e.id, e.name, e.author or "",
                        " ".join(e.tags or []),
                        e.license, e.description or "",
                    )).lower()
                    if q not in haystack:
                        continue

                # Build a compact two-line label. Downloaded entries
                # carry a ✓ prefix and turn green so the user can scan
                # the list and immediately see what's still missing.
                tags = ", ".join(e.tags[:4]) if e.tags else ""
                size_kb = getattr(e, "size_hint_kb", 0) or 0
                size_label = (f"{size_kb / 1024:.1f}MB" if size_kb >= 1024
                              else (f"{size_kb}KB" if size_kb else "—"))
                # Visual markers: ✓ = already ingested; 📁 = local
                # folder/zip on the user's disk; the kind is otherwise
                # implicit in the format field.
                check_marker = "✓ " if is_downloaded else ""
                kind_marker = ("📁 " if e.format in
                               ("local_folder", "local_zip") else "")
                line1 = (f"{check_marker}{kind_marker}{e.name}  "
                         f"·  {license_label_for(e)}  ·  ~{size_label}")
                line2 = (f"   {e.description}\n"
                         f"   format={e.format} · "
                         f"author={e.author or '—'} · "
                         f"tags={tags}")
                item = QListWidgetItem(f"{line1}\n{line2}")
                item.setData(Qt.ItemDataRole.UserRole, e.id)
                item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                              | Qt.ItemFlag.ItemIsEnabled
                              | Qt.ItemFlag.ItemIsSelectable)
                # Preserve check state across refresh; default the rest
                # to unchecked so the user explicitly opts in.
                item.setCheckState(
                    Qt.CheckState.Checked
                    if e.id in previously_checked
                    else Qt.CheckState.Unchecked)
                if is_downloaded:
                    item.setForeground(QColor(word_ink('success_ink')))
                    item.setToolTip(
                        f"✓ Already in your DB.\n{e.name}\n"
                        f"id: {e.id}")
                else:
                    item.setToolTip(
                        f"{e.name}\nid: {e.id}\nlicense: {e.license}")
                self.list_widget.addItem(item)
        finally:
            self.list_widget.blockSignals(False)
        self._update_status()

    # ── Multi-check helpers ──

    def _currently_checked_ids(self) -> set:
        """Return every checked id, including ones filtered out of
        the visible list. Reads from the persistent set."""
        return set(self._checked_ids)

    def _on_item_check_changed(self, item):
        """Mirror the visible row's check state into
        ``self._checked_ids``. Fires for every itemChanged signal
        — including the ones our own _refresh_list emits — so we
        only listen to user-initiated changes (the refresh-time
        ones happen while signals are blocked)."""
        cid = item.data(Qt.ItemDataRole.UserRole)
        if not cid:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._checked_ids.add(cid)
        else:
            self._checked_ids.discard(cid)

    def _checked_entries(self) -> List:
        from src.data.corpus_registry import all_entries
        ids = self._currently_checked_ids()
        return [e for e in all_entries() if e.id in ids]

    def _set_check(self, item: QListWidgetItem, checked: bool) -> None:
        """Set the visible row's check state. The itemChanged signal
        fires and ``_on_item_check_changed`` updates the persistent
        set, so a single ``_set_check`` call keeps both the row and
        the persistent set in sync."""
        if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            item.setCheckState(Qt.CheckState.Checked if checked
                               else Qt.CheckState.Unchecked)

    def _set_check_by_id(self, cid: str, checked: bool) -> None:
        """Set the persistent check state for a corpus id, whether
        or not its row is currently visible. If the row IS visible
        the visible row updates too via ``_set_check``."""
        if not cid:
            return
        if checked:
            self._checked_ids.add(cid)
        else:
            self._checked_ids.discard(cid)
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == cid:
                self._set_check(item, checked)
                return

    def _check_all_visible(self) -> None:
        """Tick every row currently rendered (filter-aware)."""
        for i in range(self.list_widget.count()):
            self._set_check(self.list_widget.item(i), True)

    def _uncheck_all(self) -> None:
        """Clear EVERY check, including filtered-out rows. The
        button label says "Uncheck all" without qualification, so
        users expect a clean slate — not a "clear visible only"
        action. Wipes the persistent set first, then mirrors that
        to the visible list."""
        self._checked_ids.clear()
        for i in range(self.list_widget.count()):
            self._set_check(self.list_widget.item(i), False)

    def _check_missing_pd(self) -> None:
        """Tick everything that's PD-licensed AND not yet downloaded.

        The least-friction starting point: gives the user a one-click
        path to populate their DB with the genre essentials without
        touching anything that needs attestation.
        """
        from src.data.corpus_registry import all_entries
        from src.data.corpus_catalog import is_license_safe
        ingested = self._ingested_ids()
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            cid = item.data(Qt.ItemDataRole.UserRole)
            entry = next((e for e in all_entries() if e.id == cid), None)
            if entry is None:
                continue
            self._set_check(
                item,
                is_license_safe(entry.license)
                and entry.id not in ingested)

    def _on_smart_pick_clicked(self) -> None:
        """Run the recommender against the user's ENTIRE corpus pool
        (ingested + downloadable) and tick the suggested rows.

        The user's mental model: each checkbox in this list says
        "include this corpus in training". Smart Pick fills those
        checkboxes with the most-relevant entries for the active
        intent / genres / tones — whether or not they've been
        downloaded yet. The Download-checked / Use-checked-for-
        training buttons turn that selection into action.
        """
        if not self._smart_genres and not self._smart_tones:
            QMessageBox.information(
                self, "Pick genres or tones first",
                "Smart Pick uses the genres and tones you've ticked "
                "on the main page to choose complementary catalog entries. "
                "Tick at least one and re-open this dialog.")
            return
        from src.data.corpus_recommender import (
            recommend_downloads_with_diagnosis,
        )
        try:
            result = recommend_downloads_with_diagnosis(
                intent=self._smart_intent or "general",
                genres=self._smart_genres,
                tones=self._smart_tones,
                db_path=self.db_path,
                max_suggestions=8,
                llm_generate=self._smart_llm,
                include_ingested=True)
        except Exception as e:
            QMessageBox.warning(
                self, "Smart Pick failed",
                f"Couldn't run recommender:\n{e}")
            return

        suggs = result.suggestions
        if not suggs:
            QMessageBox.information(
                self, "Smart Pick", result.summary or
                "Couldn't find any candidates for this selection.")
            return

        target_ids = {s.corpus_id for s in suggs}

        # Tick suggested rows + clear everything else, including
        # filtered-out rows. Using the by-id variant ensures rows
        # the recommender suggests but the current search hides
        # still get ticked — useful when the adjacent-genre
        # fallback surfaces entries that don't match the current
        # filter text.
        previously = set(self._checked_ids)
        for cid in target_ids:
            self._set_check_by_id(cid, True)
        for cid in previously - target_ids:
            self._set_check_by_id(cid, False)
        ticked = len(target_ids)
        unticked = len(previously - target_ids)

        # Build the summary from the diagnostic result.
        n_to_dl = sum(1 for s in suggs if s.requires_download)
        n_in_db = sum(1 for s in suggs if not s.requires_download)
        lines = []
        for s in suggs:
            tag = ("⬇ download" if s.requires_download
                   else "✓ already in DB")
            lines.append(
                f"<b>{s.name}</b> <span style='color:{PALETTE['ink_soft']}'>"
                f"({s.size_kb} KB · {tag})</span><br>"
                f"&nbsp;&nbsp;<i>{s.reason}</i>")
        notes_html = ""
        if result.notes:
            notes_html = ("<br><br>"
                          + "<br>".join(f"<i>{n}</i>"
                                         for n in result.notes))
        body = (f"Smart Pick selected {ticked} entries "
                f"({n_in_db} already in your DB, "
                f"{n_to_dl} to download):<br><br>"
                + "<br><br>".join(lines)
                + notes_html
                + "<br><br><i>Click <b>📥 Download missing &amp; "
                "use for training</b> below to download the "
                "{n_to_dl} missing entries (if any) and set this "
                "subset as the active training filter.</i>".format(
                    n_to_dl=n_to_dl))
        QMessageBox.information(self, "Smart Pick", body)

        hidden = sum(
            1 for i in range(self.list_widget.count())
            if self.list_widget.item(i).isHidden()
            and self.list_widget.item(i).data(
                Qt.ItemDataRole.UserRole) in target_ids)
        if hidden:
            self.status_label.setText(
                f"⚠ {hidden} of the picked entries are hidden by "
                f"the current filter — clear it to see them.")

    def _update_status(self, *_args) -> None:
        entries = self._checked_entries()
        if not entries:
            self.status_label.setText(
                f"<i>0 corpora checked.</i>  "
                f"List shows {self.list_widget.count()} entry(ies).")
            self.download_btn.setEnabled(False)
            return
        total_kb = sum(getattr(e, "size_hint_kb", 0) or 0 for e in entries)
        size_label = (f"{total_kb / 1024 / 1024:.1f}GB"
                      if total_kb >= 1024 * 1024
                      else (f"{total_kb / 1024:.1f}MB"
                            if total_kb >= 1024
                            else f"{total_kb}KB"))
        n_attested = sum(1 for e in entries
                         if (e.license or "").lower() == "user-attested")
        msg = (f"<b>{len(entries)}</b> corpora checked, "
               f"~{size_label} total to download.")
        if n_attested:
            msg += (f"  <span style='color:{word_ink('warning_ink')};'>"
                    f"{n_attested} require attestation</span>")
        self.status_label.setText(msg)
        self.download_btn.setEnabled(True)

    # ── Selected (highlighted) entry — used by Add/Remove ──

    def _selected_entry(self):
        from src.data.corpus_registry import all_entries
        item = self.list_widget.currentItem()
        if not item:
            return None
        cid = item.data(Qt.ItemDataRole.UserRole)
        return next((e for e in all_entries() if e.id == cid), None)

    def _on_smart_pick_clicked(self):
        """Open the smart-pick dialog. Delegates to the parent
        window because the dialog needs the wizard's current
        intent / genres / tones / LLM config to make suggestions —
        the library dialog itself doesn't know any of that.

        After Smart Pick finishes, refresh our list so any newly-
        downloaded entries show their ✓ marker.
        """
        parent = self.parent()
        if parent is None or not hasattr(parent, "_open_smart_pick"):
            QMessageBox.warning(
                self, "Smart Pick unavailable",
                "Smart Pick requires the training wizard to be "
                "open — couldn't reach it from here.")
            return
        parent._open_smart_pick()
        self._refresh_list()

    # ── Bulk download ──

    def _on_use_for_training_clicked(self):
        """Take the currently-checked corpora and set them up as
        the active training subset.

        Steps, all driven from the user's check state:
          1. Download anything checked that's not yet ingested.
          2. Set the parent window's corpus filter to the checked
             collection keys (so only those rows feed the next
             training run).
          3. Offer to run the cleaner before training.

        At the end the user is one Start-Training click from a
        run on the curated subset.
        """
        entries = self._checked_entries()
        if not entries:
            QMessageBox.information(
                self, "Nothing checked",
                "Tick the corpora you want to train on first. "
                "Smart Pick can do this automatically based on "
                "your intent / genres / tones.")
            return

        ingested = self._ingested_ids()
        to_download = [e for e in entries if e.id not in ingested]
        already_in = [e for e in entries if e.id in ingested]

        # Confirm the plan before doing anything.
        clean_question = (
            "<br><br>Run the corpus cleaner over the selected "
            "subset before training? <i>(Recommended for "
            "newly-downloaded entries; safe to skip if you've "
            "cleaned recently.)</i>")
        plan_lines = []
        if to_download:
            plan_lines.append(
                f"⬇ Download {len(to_download)} entry/entries: "
                f"{', '.join(e.name[:30] for e in to_download[:4])}"
                f"{'…' if len(to_download) > 4 else ''}")
        if already_in:
            plan_lines.append(
                f"✓ Use {len(already_in)} already-ingested "
                f"entry/entries directly")
        plan_lines.append(
            "🎯 Set the active training filter to this subset "
            "(only these corpora feed the next export)")
        plan_html = "<br>&nbsp;&nbsp;• " + "<br>&nbsp;&nbsp;• ".join(
            plan_lines)
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setWindowTitle("Use checked for training")
        msg.setText(
            f"<b>Set up training subset?</b>"
            f"<br><br>Plan:{plan_html}"
            f"{clean_question}")
        msg.setStandardButtons(
            QMessageBox.StandardButton.Cancel |
            QMessageBox.StandardButton.No |   # No-clean
            QMessageBox.StandardButton.Yes)   # Yes-clean
        msg.button(QMessageBox.StandardButton.No).setText(
            "Skip cleaning")
        msg.button(QMessageBox.StandardButton.Yes).setText(
            "Clean then continue")
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        choice = msg.exec()
        if choice == QMessageBox.StandardButton.Cancel:
            return
        run_cleaner = choice == QMessageBox.StandardButton.Yes

        # Phase 1: download anything missing. Reuse the same
        # batched flow Download-checked uses.
        self._pending_post_download = {
            "checked_entries": entries,
            "run_cleaner": run_cleaner,
        }
        if to_download:
            # _download_checked reads the current checkbox state,
            # so we don't need to pass anything explicitly.
            self._download_checked()
            # The download worker will trigger _all_downloads_done
            # which checks _pending_post_download to continue.
        else:
            # Nothing to download — go straight to filter set.
            self._finish_use_for_training()

    def _finish_use_for_training(self):
        """Phase 2 of _on_use_for_training_clicked: set the parent
        window's corpus filter and optionally open the cleaner.
        Called after any pending downloads complete."""
        if not getattr(self, '_pending_post_download', None):
            return
        info = self._pending_post_download
        self._pending_post_download = None

        entries = info.get("checked_entries", [])
        run_cleaner = info.get("run_cleaner", False)

        # Set the parent's corpus filter to the checked collection
        # keys. The Training Studio uses _selected_collection_keys
        # to narrow which corpus rows feed export_jsonl. The keys
        # are catalog-prefixed.
        parent = self.parent()
        if parent is not None and hasattr(
                parent, '_selected_collection_keys'):
            keys = {f"catalog:{e.id}" for e in entries}
            parent._selected_collection_keys = keys
            try:
                parent._refresh_corpus_filter_button_label()
            except Exception:
                pass
            try:
                parent._refresh_db_summary()
            except Exception:
                pass

        names_html = "<br>&nbsp;&nbsp;• " + "<br>&nbsp;&nbsp;• ".join(
            f"<b>{e.name[:50]}</b>" for e in entries[:8])
        if len(entries) > 8:
            names_html += (
                f"<br>&nbsp;&nbsp;… and {len(entries) - 8} more")
        msg = (f"Training subset ready: <b>{len(entries)} "
               f"corpora</b>.<br><br>{names_html}<br><br>"
               f"The corpus filter is set on the main page — the "
               f"export will use ONLY these corpora.")
        QMessageBox.information(
            self, "Training subset set", msg)

        if run_cleaner and parent is not None and hasattr(
                parent, '_open_clean_corpus_dialog'):
            try:
                parent._open_clean_corpus_dialog()
            except Exception:
                pass

        # Close the library dialog so the user lands back on the
        # main page, ready to export.
        self.accept()

    def _download_checked(self):
        entries = self._checked_entries()
        if not entries:
            return
        # Surface user-attested entries in one prompt rather than
        # interrupting the loop for each.
        attested = [e for e in entries
                    if (e.license or "").lower() == "user-attested"]
        if attested:
            names = "\n".join(f"  • {e.name}" for e in attested[:8])
            more = (f"\n  …and {len(attested) - 8} more"
                    if len(attested) > 8 else "")
            reply = QMessageBox.question(
                self, "Attestation required",
                f"{len(attested)} corpus/corpora require you to "
                f"attest you have the right to download and use the "
                f"source for training:\n\n{names}{more}\n\n"
                f"Click Yes to attest for all of them, No to skip "
                f"those entries (the rest will still download), "
                f"or Cancel to abort.",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No |
                QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Yes)
            if reply == QMessageBox.StandardButton.Cancel:
                return
            if reply == QMessageBox.StandardButton.No:
                entries = [e for e in entries
                           if (e.license or "").lower() != "user-attested"]
                if not entries:
                    return

        from src.data.corpus_downloader import CorpusLicenseError
        from PyQt6.QtCore import QEventLoop
        self.log_box.clear()
        self.log_heading.download_started()   # S.1: the log opens for a download
        self.download_btn.setEnabled(False)
        self.use_for_training_btn.setEnabled(False)

        # Set up the aggregate bar across all entries; entry bar is
        # reset per-entry as each worker emits progress signals.
        total_entries = len(entries)
        self.aggregate_bar.setRange(0, total_entries)
        self.aggregate_bar.setValue(0)
        self.aggregate_bar.setVisible(True)
        self.entry_bar.setRange(0, 0)  # busy by default until first signal
        self.entry_bar.setValue(0)
        self.entry_bar.setVisible(True)

        ok = 0
        skipped = []
        failed = []
        try:
            for i, entry in enumerate(entries, 1):
                self.progress_label.setText(
                    f"[{i}/{total_entries}] {entry.name}")
                self.log_box.appendPlainText(
                    f"\n[{i}/{total_entries}] downloading {entry.name}…")

                # Run one worker per entry, blocking the loop on a
                # local QEventLoop. This gives us a real off-thread
                # download (the UI stays responsive during multi-
                # minute HF streams) while keeping the sequential
                # semantics the previous code had.
                worker = _CorpusDownloadWorker(entry, self.db_path)
                worker_loop = QEventLoop()

                outcome = {"status": "ok", "msg": ""}

                def _on_log(s: str):
                    self.log_box.appendPlainText(f"  {s}")

                def _on_progress(current: int, total: int, label: str):
                    if total > 0:
                        self.entry_bar.setRange(0, total)
                        self.entry_bar.setValue(current)
                        # Format hint: include label so the user
                        # can see whether we're streaming, writing,
                        # parsing, etc.
                        self.entry_bar.setFormat(f"{label} — %p%")
                    else:
                        # Indeterminate: spin the busy bar and put
                        # the label + counter in the format.
                        self.entry_bar.setRange(0, 0)
                        self.entry_bar.setFormat(
                            f"{label} — {current:,}"
                            if current else label)

                def _on_ok(_n_passages: int):
                    outcome["status"] = "ok"
                    worker_loop.quit()

                def _on_failed(msg: str):
                    outcome["status"] = "failed"
                    outcome["msg"] = msg
                    worker_loop.quit()

                worker.log.connect(_on_log)
                worker.progress.connect(_on_progress)
                worker.finished_ok.connect(_on_ok)
                worker.failed.connect(_on_failed)
                worker.start()
                worker_loop.exec()
                worker.wait()

                if outcome["status"] == "ok":
                    ok += 1
                else:
                    msg = outcome["msg"]
                    if "license" in msg.lower() or "attest" in msg.lower():
                        skipped.append(entry.name)
                        self.log_box.appendPlainText(
                            f"  needs attestation, skipped: {msg}")
                    else:
                        failed.append((entry.name, msg))
                        self.log_box.appendPlainText(
                            f"  failed: {msg}")

                self.aggregate_bar.setValue(i)
        finally:
            self.download_btn.setEnabled(True)
            self.use_for_training_btn.setEnabled(True)
            self.progress_label.setText(
                f"Done — {ok}/{total_entries} ingested")
            self.entry_bar.setVisible(False)
            # Leave the aggregate bar visible at its final value so
            # the user can see the completion state at a glance.

        # Refresh so the ✓ markers update for everything just downloaded.
        self._refresh_list()

        # Wrap-up summary
        msg_parts = [f"<b>{ok}</b> corpus/corpora ingested."]
        if skipped:
            msg_parts.append(f"<br>Skipped (attestation): "
                             f"{', '.join(skipped[:5])}"
                             + ("…" if len(skipped) > 5 else ""))
        if failed:
            msg_parts.append(
                f"<br><span style='color:{word_ink('error_ink')};'>{len(failed)} "
                f"failed:</span> "
                + "; ".join(f"{n} ({e[:40]})" for n, e in failed[:3])
                + ("…" if len(failed) > 3 else ""))
        QMessageBox.information(self, "Bulk download complete",
                                "".join(msg_parts))

        # If "Use checked for training" is in flight, continue
        # into phase 2 now that the downloads have settled.
        if getattr(self, '_pending_post_download', None):
            self._finish_use_for_training()

    # ── Add/Remove (act on highlighted row, not checked) ──

    def _add_local_corpus(self):
        """Register a folder or zip on disk as a first-class catalog
        entry. The dialog handles metadata (id/name/genres/etc.) and
        the registry stores ``format=local_folder`` or ``local_zip``;
        the downloader's local-path branch then handles ingest.
        """
        dlg = _AddLocalCorpusDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            entry = dlg.get_entry()
            if entry is None:
                return
            from src.data.corpus_registry import add_user_entry
            if add_user_entry(entry):
                self._refresh_list()
                QMessageBox.information(
                    self, "Corpus registered",
                    f"<b>{entry.name}</b> is now in your catalog.<br><br>"
                    f"Tick its row and hit <b>⬇ Download checked</b> to "
                    f"ingest its contents into your training database.")
            else:
                QMessageBox.warning(
                    self, "Could Not Add",
                    "Couldn't save that entry — id may collide with a "
                    "built-in entry, or the id field is empty.")

    def _add_custom(self):
        dlg = _AddCorpusDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            entry = dlg.get_entry()
            if entry is None:
                return
            from src.data.corpus_registry import add_user_entry
            if add_user_entry(entry):
                self._refresh_list()
            else:
                QMessageBox.warning(
                    self, "Could Not Add",
                    "Couldn't save that entry — it may collide with a "
                    "built-in id, or the id field is empty.")

    def _remove_selected(self):
        from src.data.corpus_registry import remove_user_entry, builtin_ids
        entry = self._selected_entry()
        if entry is None:
            QMessageBox.information(
                self, "Pick a row",
                "Highlight a custom-added row in the list (single click) "
                "to remove it. Built-in entries can't be removed.")
            return
        if entry.id in builtin_ids():
            QMessageBox.information(
                self, "Read-only",
                "Built-in catalog entries cannot be removed.")
            return
        if QMessageBox.question(
                self, "Remove?",
                f"Remove '{entry.name}' from your registry?") != \
                QMessageBox.StandardButton.Yes:
            return
        remove_user_entry(entry.id)
        self._refresh_list()


class _AddCorpusDialog(QDialog):
    """Form for the user to register their own corpus: a text at a URL,
    or (decision 38) a Hugging Face dataset, a file or folder on this
    computer, a rows file at a URL, a DVC or git repository, or a cloud
    bucket (``src/data/dataset_sources.py``)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Custom Corpus")
        self.setMinimumWidth(540)
        layout = QVBoxLayout(self)

        warning = QLabel(
            "<b>Copyright reminder:</b> only add sources you have the "
            "right to use — public-domain works, your own writing, or "
            "content under a license that permits download and "
            "training. CreativeOS will refuse to download anything "
            "you can't attest to.")
        warning.setWordWrap(True)
        warning.setStyleSheet(
            f"background: {PALETTE['warning_tint']}; border: 1px solid {PALETTE['warning_border']}; "
            f"padding: 8px; border-radius: 6px; color: {word_ink('warning_ink')};")
        layout.addWidget(warning)

        form = QFormLayout()
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText("short-id-with-no-spaces")
        form.addRow("ID:", self.id_edit)

        self.name_edit = QLineEdit()
        form.addRow("Display name:", self.name_edit)

        self.author_edit = QLineEdit()
        form.addRow("Author:", self.author_edit)

        from src.data.dataset_sources import SOURCE_CHOICES
        self.format_combo = QComboBox()
        self._placeholders = {}
        for label, value in (("Plain text", "txt"),
                             ("Markdown", "markdown"),
                             ("Project Gutenberg .txt", "gutenberg"),
                             ("EPUB (extracted text)", "epub"),
                             ("Other (LLM-assisted parse)", "llm")):
            self.format_combo.addItem(label, value)
            self._placeholders[value] = "https://…"
        for label, value, hint in SOURCE_CHOICES:
            self.format_combo.addItem(label, value)
            self._placeholders[value] = hint
        self.format_combo.setToolTip(
            "Format\nA text at a URL, or a dataset: Hugging Face, a file or "
            "folder here, a rows file at a URL (JSONL, CSV, Parquet), DVC, "
            "git, or a cloud bucket. Rows in prompt/completion, Alpaca, "
            "question/answer, chat or text shape are read as they are.")
        form.addRow("Format:", self.format_combo)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://…")
        loc_row = QHBoxLayout()
        loc_row.setContentsMargins(0, 0, 0, 0)
        loc_row.addWidget(self.url_edit, 1)
        self.browse_btn = QPushButton("Browse…")
        self.browse_btn.clicked.connect(self._browse_location)
        self.browse_btn.setVisible(False)
        loc_row.addWidget(self.browse_btn)
        loc_holder = QWidget()
        loc_holder.setLayout(loc_row)
        form.addRow("URL:", loc_holder)
        self._loc_label = form.labelForField(loc_holder)
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)

        self.license_combo = QComboBox()
        from src.data.corpus_catalog import LICENSE_OK
        for lic in sorted(LICENSE_OK):
            self.license_combo.addItem(lic, lic)
        self.license_combo.addItem("user-attested (other)", "user-attested")
        form.addRow("License:", self.license_combo)

        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText(
            "comma-separated tags (genre, voice…)")
        form.addRow("Tags:", self.tags_edit)

        self.desc_edit = QLineEdit()
        form.addRow("Description:", self.desc_edit)

        layout.addLayout(form)

        self.attest_cb = QCheckBox(
            "I attest that I have the right to download and use this "
            "source for training.")
        self.attest_cb.setChecked(False)
        layout.addWidget(self.attest_cb)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._on_ok)
        bb.rejected.connect(self.reject)
        layout.addWidget(bb)

        self._entry = None

    def _on_ok(self):
        if not self.attest_cb.isChecked():
            QMessageBox.warning(
                self, "Attestation Required",
                "Please confirm that you have permission to use this source.")
            return
        if not self.id_edit.text().strip() or not self.url_edit.text().strip():
            QMessageBox.warning(self, "Missing Info",
                                "ID and URL are required.")
            return
        from src.data import dataset_sources
        fmt = self.format_combo.currentData() or "txt"
        location = self.url_edit.text().strip()
        problem = dataset_sources.check_location(fmt, location)
        if fmt in dataset_sources.FORMATS + ("hf_dataset",) and problem:
            QMessageBox.warning(self, "Check the location", problem)
            return
        extra = {}
        if fmt == "hf_dataset":
            location, config, split = dataset_sources.hf_dataset_id(location)
            extra = {"hf_config": config, "hf_split": split or "train"}
        elif fmt == "dataset_file":
            location = str(Path(location).expanduser())
        from src.data.corpus_catalog import CorpusEntry
        self._entry = CorpusEntry(
            id=self.id_edit.text().strip(),
            name=self.name_edit.text().strip() or self.id_edit.text().strip(),
            description=self.desc_edit.text().strip(),
            url=location,
            license=self.license_combo.currentData() or "user-attested",
            format=fmt,
            author=self.author_edit.text().strip(),
            tags=[t.strip() for t in self.tags_edit.text().split(',')
                  if t.strip()],
            source_page=self.url_edit.text().strip(),
            **extra,
        )
        self.accept()

    def _on_format_changed(self, _index=None) -> None:
        """The location box's hint and name follow the format."""
        fmt = self.format_combo.currentData() or "txt"
        self.url_edit.setPlaceholderText(self._placeholders.get(fmt, "https://…"))
        local = fmt == "dataset_file"
        self.browse_btn.setVisible(local)
        if self._loc_label is not None:
            self._loc_label.setText(
                "Path:" if local else
                "Dataset:" if fmt == "hf_dataset" else
                "Location:" if fmt in ("dvc", "git", "cloud") else "URL:")

    def _browse_location(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Pick a dataset file", str(Path.home()),
            "Datasets (*.jsonl *.ndjson *.json *.csv *.tsv *.parquet *.txt *.md);;"
            "All Files (*)")
        if path:
            self.url_edit.setText(path)

    def get_entry(self):
        return self._entry


# ── Manage saved presets ───────────────────────────────────────

class _ManagePresetsDialog(QDialog):
    """Browse user-saved training presets; delete the ones that aren't
    pulling their weight. Recent (auto-history) entries aren't shown
    here — they roll over automatically as new trainings start.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Training Presets")
        self.setMinimumSize(540, 420)

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Saved presets you can reload from Dataset Curation's "
            "Preset combo. Recent exports are kept automatically — only "
            "the last 3 are kept and they aren't shown here.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.list_widget, 1)

        btn_row = QHBoxLayout()
        self.delete_btn = stay_plain(QPushButton("🗑 Delete selected"))  # not coloured as a main action
        self.delete_btn.clicked.connect(self._delete_selected)
        btn_row.addWidget(self.delete_btn)
        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._refresh_list()

    def _refresh_list(self) -> None:
        from src.config.training_presets import load_saved
        self.list_widget.clear()
        for p in load_saved():
            label = (f"⭐ {p.name}\n"
                     f"   intent={p.goal or '?'} · "
                     f"base={p.base_model} · "
                     f"epochs={p.epochs}")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, p.name)
            self.list_widget.addItem(item)
        if self.list_widget.count() == 0:
            empty = QListWidgetItem(
                "(no saved presets yet — use Save as preset…)")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(empty)

    def _delete_selected(self) -> None:
        item = self.list_widget.currentItem()
        if item is None:
            return
        name = item.data(Qt.ItemDataRole.UserRole)
        if not name:
            return  # placeholder row
        reply = QMessageBox.question(
            self, "Delete preset?",
            f"Delete preset '{name}'? This can't be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        from src.config.training_presets import delete_named
        delete_named(name)
        self._refresh_list()


# ── Import chapters from a Writer Tool project ───────────────────

class _ProjectImportDialog(QDialog):
    """Pick chapters from a saved WriterProject and ingest them as
    genre-tagged corpus rows.

    The dialog is forgiving: any chapter content the project knows
    about (active revision, raw ``content``, or content reloaded from
    disk via ``load_content_from_file``) is acceptable. Chapters with
    no readable text are greyed out and can't be selected.

    Imported rows are tagged with:
      * ``source_type = "corpus"`` — same bucket as Upload Local Writing
      * ``voice`` — the user's voice tag (default = project name slug)
      * ``genre`` — comma-separated canonical genre keys the user ticks
      * ``notes`` carries ``project_source=<project name> chapter=<title>``
        so the rows are traceable and can later be filtered out.

    Genre filtering at training time: ``RephraseDatabase.export_jsonl``
    will only include corpus rows whose ``genre`` field overlaps the
    selected training genres (rows with empty ``genre`` are always
    included as generic context).
    """

    def __init__(self, db_path: Path, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Import chapters from a Writer Tool project")
        self.setMinimumSize(720, 600)

        self._project = None
        self._project_path: Optional[Path] = None

        self._init_ui()
        wrap_details(self)                     # U.3b: hints wrap, a short screen
        scroll_dialog(self, 720, 600)          # scrolls
        self._try_load_last_project()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        intro = QLabel(
            "Pick a project, choose chapters, and tag them with a voice "
            "+ genre(s). The chapters become corpus rows that train "
            "your model in your voice on the genres you select.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 4px;")
        layout.addWidget(intro)

        # ── Project picker row ──
        proj_row = QHBoxLayout()
        proj_row.addWidget(QLabel("Project file:"))
        self.project_path_edit = QLineEdit()
        self.project_path_edit.setPlaceholderText(
            "Path to .json project file (or browse below)")
        proj_row.addWidget(self.project_path_edit, 1)
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse_project)
        proj_row.addWidget(browse_btn)
        load_btn = QPushButton("Load")
        load_btn.clicked.connect(self._load_project)
        proj_row.addWidget(load_btn)
        layout.addLayout(proj_row)

        self.project_summary = QLabel("(no project loaded)")
        self.project_summary.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['surface_soft']}; "
            "border-radius: 4px; font-size: 11px;")
        self.project_summary.setWordWrap(True)
        layout.addWidget(self.project_summary)

        # ── Tabbed picker: Chapters / Characters / Worldbuilding ──
        # Chapters → corpus rows (voice/style training)
        # Characters → SOURCE_CHARACTER (character-generation training)
        # Worldbuilding → SOURCE_WORLDBUILDING (faction/place/lore generation)
        # The taxonomy mirrors what's in rephrase_database._format_row,
        # so each tab's rows automatically use the right prompt template
        # at training time.
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_chapters_tab(), "Chapters")
        self.tabs.addTab(self._build_characters_tab(), "Characters")
        self.tabs.addTab(self._build_worldbuilding_tab(), "Worldbuilding")
        layout.addWidget(self.tabs, 1)

        # ── Voice + genre tagging ──
        tag_form = QFormLayout()
        self.voice_edit = QLineEdit()
        self.voice_edit.setPlaceholderText(
            "e.g. \"my-voice\", \"working-title\", or your pen name")
        tag_form.addRow("Voice tag:", self.voice_edit)

        # Genre multi-select (compact, two columns)
        from src.data import genres as _genres
        genre_widget = QWidget()
        genre_layout = QHBoxLayout(genre_widget)
        genre_layout.setContentsMargins(0, 0, 0, 0)
        genre_layout.setSpacing(4)
        col_a = QVBoxLayout()
        col_b = QVBoxLayout()
        self._genre_checkboxes: dict = {}
        for i, key in enumerate(_genres.all_keys()):
            cb = QCheckBox(_genres.display_name(key))
            cb.setProperty("genre_key", key)
            self._genre_checkboxes[key] = cb
            (col_a if i % 2 == 0 else col_b).addWidget(cb)
        col_a.addStretch()
        col_b.addStretch()
        genre_layout.addLayout(col_a)
        genre_layout.addLayout(col_b)
        genre_layout.addStretch()
        tag_form.addRow("Genres:", genre_widget)
        layout.addLayout(tag_form)

        # Status / log
        self.import_log = QLabel("")
        self.import_log.setWordWrap(True)
        self.import_log.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['success_tint']}; "
            f"border-radius: 4px; color: {word_ink('success_ink')}; font-size: 11px;")
        self.import_log.setVisible(False)
        layout.addWidget(self.import_log)

        # Action buttons
        bb = QHBoxLayout()
        bb.addStretch()
        self.import_btn = QPushButton("📥 Import selected chapters")
        make_main(self.import_btn, pad="6px 16px", bold=True)
        self.import_btn.setEnabled(False)
        self.import_btn.clicked.connect(self._do_import)
        bb.addWidget(self.import_btn)
        close_btn = stay_plain(QPushButton("Close"))
        close_btn.clicked.connect(self.accept)
        bb.addWidget(close_btn)
        layout.addLayout(bb)

    # ── Project loading ──

    # ── Tab builders ──

    def _build_chapters_tab(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(8, 8, 8, 8)
        v.addWidget(QLabel(
            "Chapters become <b>corpus</b> rows (voice/style training). "
            "Each chapter is split into paragraphs; sentences become "
            "prompt → completion pairs that teach the model to continue "
            "prose in your voice."))
        self.chapter_list = QListWidget()
        self.chapter_list.setMinimumHeight(180)
        v.addWidget(self.chapter_list, 1)
        btns = QHBoxLayout()
        all_btn = QPushButton("Select all")
        all_btn.clicked.connect(lambda: self._toggle_all(self.chapter_list, True))
        btns.addWidget(all_btn)
        none_btn = QPushButton("Select none")
        none_btn.clicked.connect(lambda: self._toggle_all(self.chapter_list, False))
        btns.addWidget(none_btn)
        btns.addStretch()
        v.addLayout(btns)
        return page

    def _build_characters_tab(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(8, 8, 8, 8)
        v.addWidget(QLabel(
            "Characters become <b>character</b> training rows. The "
            "model learns to expand a brief like <i>'a stoic detective "
            "named Mira'</i> into the full profile you've written: "
            "personality, backstory, traits, appearance."))
        self.character_list = QListWidget()
        self.character_list.setMinimumHeight(180)
        v.addWidget(self.character_list, 1)
        btns = QHBoxLayout()
        all_btn = QPushButton("Select all")
        all_btn.clicked.connect(lambda: self._toggle_all(self.character_list, True))
        btns.addWidget(all_btn)
        none_btn = QPushButton("Select none")
        none_btn.clicked.connect(lambda: self._toggle_all(self.character_list, False))
        btns.addWidget(none_btn)
        btns.addStretch()
        v.addLayout(btns)
        return page

    def _build_worldbuilding_tab(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(8, 8, 8, 8)
        v.addWidget(QLabel(
            "Factions, places, cultures, magic systems, and "
            "technologies become <b>worldbuilding</b> training rows. "
            "Element type stays in the prompt template (\"Generate a "
            "faction…\", \"Generate a magic system…\") so a trained "
            "model can produce typed worldbuilding entries on demand."))
        self.worldbuilding_list = QListWidget()
        self.worldbuilding_list.setMinimumHeight(220)
        v.addWidget(self.worldbuilding_list, 1)
        btns = QHBoxLayout()
        all_btn = QPushButton("Select all")
        all_btn.clicked.connect(
            lambda: self._toggle_all(self.worldbuilding_list, True))
        btns.addWidget(all_btn)
        none_btn = QPushButton("Select none")
        none_btn.clicked.connect(
            lambda: self._toggle_all(self.worldbuilding_list, False))
        btns.addWidget(none_btn)
        btns.addStretch()
        v.addLayout(btns)
        return page

    @staticmethod
    def _toggle_all(list_widget: QListWidget, checked: bool) -> None:
        state = (Qt.CheckState.Checked if checked
                 else Qt.CheckState.Unchecked)
        for i in range(list_widget.count()):
            item = list_widget.item(i)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(state)

    def _try_load_last_project(self) -> None:
        """Pre-fill the path with the last project the Writing Tool used."""
        try:
            from src.config.ai_config import get_ai_config
            last = get_ai_config().get_last_project_path() or ""
        except Exception:
            last = ""
        if last:
            self.project_path_edit.setText(last)
            # Best-effort auto-load — ignore failures and let the user
            # pick their own file via Browse.
            self._load_project()

    def _browse_project(self) -> None:
        # Default to the parent of the currently-typed path, or HOME.
        current = self.project_path_edit.text().strip()
        start = (str(Path(current).parent)
                 if current and Path(current).exists()
                 else str(Path.home()))
        path, _ = QFileDialog.getOpenFileName(
            self, "Pick a Writer Tool project file",
            start,
            "Writer Tool projects (*.json);;All Files (*)")
        if path:
            self.project_path_edit.setText(path)
            self._load_project()

    def _load_project(self) -> None:
        path = self.project_path_edit.text().strip()
        if not path:
            return
        p = Path(path)
        if not p.exists():
            QMessageBox.warning(self, "Not found",
                                f"No file at {p}.")
            return
        try:
            from src.models.project import WriterProject
            project = WriterProject.load_project(str(p))
        except Exception as e:
            QMessageBox.warning(self, "Could not load",
                                f"Failed to read project file:\n{e}")
            return

        self._project = project
        self._project_path = p
        # Default voice tag to a slug of the project name.
        if not self.voice_edit.text().strip() and project.name:
            slug = "".join(
                ch.lower() if ch.isalnum() else "-"
                for ch in project.name).strip("-")
            self.voice_edit.setText(slug or "")

        # Try to detect the project's genre from its metadata.
        genre_meta = (getattr(project, "genre", "") or "").lower()
        if genre_meta:
            from src.data.genres import match_genres
            for key in match_genres(genre_meta):
                if key in self._genre_checkboxes:
                    self._genre_checkboxes[key].setChecked(True)

        chapters = list(project.manuscript.chapters or [])
        characters = list(getattr(project, "characters", []) or [])
        wb_entities = self._collect_worldbuilding(project)

        self.project_summary.setText(
            f"<b>{project.name or '(unnamed)'}</b><br>"
            f"{len(chapters)} chapter(s) · "
            f"{len(characters)} character(s) · "
            f"{len(wb_entities)} worldbuilding entry(ies) · "
            f"genre on file: {genre_meta or '—'}")
        self._populate_chapters(chapters)
        self._populate_characters(characters)
        self._populate_worldbuilding(wb_entities)
        self.import_btn.setEnabled(
            bool(chapters or characters or wb_entities))

    def _populate_chapters(self, chapters) -> None:
        """Render one row per chapter; greying out empty ones."""
        self.chapter_list.clear()
        project_dir = (self._project_path.parent
                       if self._project_path else None)
        for ch in chapters:
            text = self._chapter_text(ch, project_dir)
            wc = len(text.split()) if text else 0
            label = (f"Chapter {ch.number}: {ch.title or '(untitled)'}  "
                     f"— {wc:,} words")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, ch.id)
            if not text or wc < 50:
                # Greyed-out: not enough text to be useful as corpus.
                item.setFlags(Qt.ItemFlag.ItemIsSelectable)
                item.setForeground(QColor(PALETTE['ink_disabled']))
                item.setToolTip(
                    "Skipped — chapter content empty or too short to "
                    "produce useful training passages.")
            else:
                item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                              | Qt.ItemFlag.ItemIsEnabled
                              | Qt.ItemFlag.ItemIsSelectable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setToolTip(
                    f"Chapter {ch.number} · {wc:,} words · will produce "
                    f"~{max(1, wc // 200)} training passage(s).")
            self.chapter_list.addItem(item)

    def _chapter_text(self, chapter, project_dir: Optional[Path]) -> str:
        """Return the best plain-text content for a chapter.

        Tries (in order): the chapter's ``content`` field, the active
        revision's content, then ``load_content_from_file`` to pull
        from disk if the project hasn't loaded it yet.
        """
        text = (chapter.content or "").strip()
        if text:
            return text
        try:
            rev = chapter._get_active_revision()
            if rev and (rev.content or "").strip():
                return rev.content.strip()
        except Exception:
            pass
        if project_dir is not None:
            try:
                if chapter.load_content_from_file(project_dir):
                    return (chapter.content or "").strip()
            except Exception:
                pass
        return ""

    # ── Characters ──

    def _populate_characters(self, characters) -> None:
        self.character_list.clear()
        for ch in characters:
            prompt, completion = self._character_to_pair(ch)
            short_role = (ch.character_type or "character").lower()
            label = (f"{ch.name or '(unnamed)'}  "
                     f"— {short_role}  "
                     f"({len(completion)} chars of detail)")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, ch.id)
            if not completion or len(completion) < 80:
                item.setFlags(Qt.ItemFlag.ItemIsSelectable)
                item.setForeground(QColor(PALETTE['ink_disabled']))
                item.setToolTip(
                    "Skipped — character has too little detail to be "
                    "useful as training data (need personality / "
                    "backstory / appearance, etc.).")
            else:
                item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                              | Qt.ItemFlag.ItemIsEnabled
                              | Qt.ItemFlag.ItemIsSelectable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setToolTip(prompt + "\n\n" + completion[:300] + "…")
            self.character_list.addItem(item)

    @staticmethod
    def _character_to_pair(character) -> tuple:
        """Convert a Character into a (prompt, completion) pair.

        Prompt is a short brief in the style the character generator is
        trained to receive; completion is the full structured profile
        the model should produce. Empty fields are dropped — the model
        learns from whatever the user actually wrote.
        """
        name = (character.name or "").strip() or "an unnamed character"
        ctype = (character.character_type or "character").strip().lower()
        prompt = f"Generate a complete character profile for {name}, a {ctype}."

        parts = []
        if (character.personality or "").strip():
            parts.append(f"Personality: {character.personality.strip()}")
        if (character.backstory or "").strip():
            parts.append(f"Backstory: {character.backstory.strip()}")
        appearance = (character.physical_description or "").strip()
        if appearance:
            parts.append(f"Appearance: {appearance}")
        if (character.notes or "").strip():
            parts.append(f"Notes: {character.notes.strip()}")
        completion = "\n\n".join(parts)
        return prompt, completion

    # ── Worldbuilding ──

    def _collect_worldbuilding(self, project) -> List[dict]:
        """Pull every worldbuilding entity into a normalized list.

        Each item: ``{kind, id, name, prompt, completion}``. ``kind``
        is the element_type tag (faction / place / culture / magic /
        technology) that ends up in the row's notes — the trainer's
        prompt template uses it to generate "Generate a magic system…"
        style instructions when this row trains.
        """
        wb = getattr(project, "worldbuilding", None)
        if wb is None:
            return []

        out: List[dict] = []

        def _add(kind: str, entity):
            prompt, completion = self._worldbuilding_to_pair(kind, entity)
            if not completion or len(completion) < 60:
                return
            ent_id = getattr(entity, "id", None) or f"{kind}:{getattr(entity, 'name', '?')}"
            out.append({
                "kind": kind,
                "id": ent_id,
                "name": getattr(entity, "name", "(unnamed)"),
                "prompt": prompt,
                "completion": completion,
            })

        for f in getattr(wb, "factions", []) or []:
            _add("faction", f)
        for p in getattr(wb, "places", []) or []:
            _add("place", p)
        for c in getattr(wb, "cultures", []) or []:
            _add("culture", c)
        for m in getattr(wb, "magic_systems", []) or []:
            _add("magic_system", m)
        for t in getattr(wb, "technologies", []) or []:
            _add("technology", t)
        return out

    @staticmethod
    def _worldbuilding_to_pair(kind: str, entity) -> tuple:
        """Convert a worldbuilding entity into a (prompt, completion).

        Walks the entity's fields generically — anything that's a
        non-empty string gets included, with type-specific list /
        dict handling. Empty entities produce empty completions and
        are skipped upstream.
        """
        name = (getattr(entity, "name", "") or "").strip() or "an unnamed entry"
        type_field = ""
        for attr in ("faction_type", "place_type", "magic_type",
                     "technology_type"):
            v = getattr(entity, attr, None)
            if v is not None:
                type_field = (str(v.value) if hasattr(v, "value")
                              else str(v))
                break
        kind_label = kind.replace("_", " ")
        if type_field:
            prompt = (f"Generate a worldbuilding {kind_label} of type "
                      f"'{type_field}' named {name}.")
        else:
            prompt = f"Generate a worldbuilding {kind_label} named {name}."

        # Generic completion — every non-empty primitive/list/dict field
        # gets a labeled line. Order is stable for reproducibility.
        # ``mode='json'`` makes pydantic serialize enums as their value
        # ("military") instead of the repr ("FactionType.MILITARY"), so
        # the training data matches the user's actual content.
        SKIP_FIELDS = {"id"}
        parts: List[str] = []
        try:
            data = entity.model_dump(mode="json")
        except Exception:
            try:
                data = entity.dict()  # pydantic v1
            except Exception:
                data = {}
        for field_name, value in data.items():
            if field_name in SKIP_FIELDS or value in (None, "", [], {}):
                continue
            label = field_name.replace("_", " ").capitalize()
            if isinstance(value, list):
                if all(isinstance(v, str) for v in value):
                    parts.append(f"{label}: {', '.join(value)}")
                else:
                    # list of objects — skip; too noisy for training
                    continue
            elif isinstance(value, dict):
                if all(isinstance(v, (str, int, float)) for v in value.values()):
                    pretty = "; ".join(f"{k}: {v}" for k, v in value.items())
                    parts.append(f"{label}: {pretty}")
            else:
                parts.append(f"{label}: {value}")
        completion = "\n".join(parts)
        return prompt, completion

    def _populate_worldbuilding(self, entries: List[dict]) -> None:
        self.worldbuilding_list.clear()
        if not entries:
            placeholder = QListWidgetItem(
                "(no worldbuilding entries with usable detail)")
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.worldbuilding_list.addItem(placeholder)
            return
        for e in entries:
            label = (f"[{e['kind']}] {e['name']}  "
                     f"({len(e['completion'])} chars)")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, e["id"])
            item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                          | Qt.ItemFlag.ItemIsEnabled
                          | Qt.ItemFlag.ItemIsSelectable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setToolTip(
                e["prompt"] + "\n\n" + e["completion"][:400] + "…")
            self.worldbuilding_list.addItem(item)

    # ── Ingest ──

    def _checked_ids_in(self, list_widget: QListWidget) -> List[str]:
        ids = []
        for i in range(list_widget.count()):
            item = list_widget.item(i)
            if (item.flags() & Qt.ItemFlag.ItemIsUserCheckable
                    and item.checkState() == Qt.CheckState.Checked):
                cid = item.data(Qt.ItemDataRole.UserRole)
                if cid:
                    ids.append(cid)
        return ids

    def _selected_chapter_ids(self) -> List[str]:
        return self._checked_ids_in(self.chapter_list)

    def _selected_genres(self) -> List[str]:
        return [k for k, cb in self._genre_checkboxes.items()
                if cb.isChecked()]

    def _do_import(self) -> None:
        """Import every ticked item across the three tabs.

        Each tab routes to a different ``source_type`` so the trainer's
        prompt templates pick the right one:
          - Chapters → ``corpus``         (continue prose in voice)
          - Characters → ``character``    (generate full profile)
          - Worldbuilding → ``worldbuilding`` (generate typed element)
        """
        if self._project is None:
            QMessageBox.warning(self, "No project",
                                "Load a project first.")
            return

        chapter_ids = self._selected_chapter_ids()
        character_ids = self._checked_ids_in(self.character_list)
        wb_ids = self._checked_ids_in(self.worldbuilding_list)
        if not chapter_ids and not character_ids and not wb_ids:
            QMessageBox.information(
                self, "Nothing selected",
                "Tick at least one chapter, character, or worldbuilding "
                "entry across the three tabs.")
            return

        voice = self.voice_edit.text().strip()
        genres = self._selected_genres()
        genre_str = ",".join(genres)

        db = RephraseDatabase(self.db_path)
        project_dir = (self._project_path.parent
                       if self._project_path else None)
        project_label = (self._project.name or
                         (self._project_path.stem if self._project_path
                          else "project"))
        notes_base = f"project_source={project_label}"

        # 1. Chapters → corpus rows
        chapters_by_id = {ch.id: ch
                          for ch in self._project.manuscript.chapters}
        passages_done = 0
        chapters_done = 0
        for cid in chapter_ids:
            ch = chapters_by_id.get(cid)
            if ch is None:
                continue
            text = self._chapter_text(ch, project_dir)
            if not text or len(text.split()) < 50:
                continue
            title = (f"{project_label} — Ch {ch.number}: "
                     f"{ch.title or 'untitled'}")
            n = self._ingest_chapter_text(
                db, text, title=title,
                voice=voice, genre=genre_str,
                project_source=project_label)
            passages_done += n
            chapters_done += 1

        # 2. Characters → SOURCE_CHARACTER rows
        characters_by_id = {c.id: c
                            for c in (getattr(self._project, "characters", [])
                                      or [])}
        chars_done = 0
        for cid in character_ids:
            c = characters_by_id.get(cid)
            if c is None:
                continue
            prompt, completion = self._character_to_pair(c)
            if not completion or len(completion) < 80:
                continue
            db.log_character(
                prompt=prompt, completion=completion,
                character_name=c.name,
                voice=voice, genre=genre_str,
                notes=notes_base)
            chars_done += 1

        # 3. Worldbuilding → SOURCE_WORLDBUILDING rows
        wb_entries = self._collect_worldbuilding(self._project)
        wb_by_id = {e["id"]: e for e in wb_entries}
        wb_done = 0
        for wid in wb_ids:
            entry = wb_by_id.get(wid)
            if entry is None:
                continue
            db.log_worldbuilding(
                prompt=entry["prompt"],
                completion=entry["completion"],
                element_type=entry["kind"],
                voice=voice, genre=genre_str,
                notes=notes_base)
            wb_done += 1

        # Surface a per-tab summary so the user can confirm the right
        # rows landed in each source-type bucket.
        self.import_log.setVisible(True)
        lines = [f"✓ Imported from <b>{project_label}</b>:"]
        if chapters_done:
            lines.append(f"  • {chapters_done} chapter(s) → "
                         f"<b>{passages_done}</b> corpus passages")
        if chars_done:
            lines.append(f"  • {chars_done} character(s) → "
                         f"<b>{chars_done}</b> character training rows")
        if wb_done:
            lines.append(f"  • {wb_done} worldbuilding entry(ies) → "
                         f"<b>{wb_done}</b> worldbuilding training rows")
        lines.append(
            f"Tagged voice=<code>{voice or '(none)'}</code>, "
            f"genre=<code>{genre_str or '(none)'}</code>.")
        self.import_log.setText("<br>".join(lines))

    @staticmethod
    def _ingest_chapter_text(db: RephraseDatabase, text: str, *,
                             title: str,
                             voice: str = "",
                             genre: str = "",
                             project_source: str = "") -> int:
        """Split chapter text into passages and log as corpus rows.

        Runs every paragraph through the shared text_cleaner before
        logging — strips PG-style boilerplate, AI refusal templates,
        tool-call JSON, page numbers, and section headings. The
        cleaner is conservative: real prose passes through unchanged,
        and the format hint is "plain" since chapters from the
        writing tool are user-authored markdown / plain text without
        Gutenberg-specific artifacts.
        """
        import re
        from src.data.text_cleaner import clean_passages
        from src.data.corpus_downloader import _split_paragraph_for_training
        paragraphs = [p.strip()
                      for p in re.split(r'\n\s*\n+', text)
                      if p.strip()]
        # First-pass: drop the markdown structural lines (headings,
        # list items, blockquotes) before running the cleaner.
        prose_paragraphs = [p for p in paragraphs
                            if p.lstrip()[:1] not in '#-*•>']
        cleaned, _stats = clean_passages(
            prose_paragraphs, format_hint="plain")
        n = 0
        notes_extra = (f"project_source={project_source}"
                       if project_source else "")
        for para in cleaned:
            opener, rest = _split_paragraph_for_training(para)
            if opener is None:
                continue
            db.log_corpus_pair(
                prompt=opener, completion=rest, title=title,
                voice=voice, genre=genre,
                notes=notes_extra)
            n += 1
        return n


# ── Trained-models manager ────────────────────────────────────


# ── Variability prune dialog ──────────────────────────────────

class _VariabilityAuditWorker(QThread):
    """Run the audit off the UI thread.

    The SQL-only phase finishes in ~4s on a typical 800K-row DB,
    but the per-row compression + TTR pass adds another ~15s. The
    ``progress`` signal carries ``(current, total, label)`` —
    same shape as the corpus downloader — so the dialog can show
    a real progress bar instead of a spinner.
    """
    finished_ok = pyqtSignal(object)  # VariabilityReport
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path):
        super().__init__()
        self.db_path = db_path

    def run(self):
        try:
            from src.ai.corpus_variability import audit_variability
            db = RephraseDatabase(self.db_path)
            report = audit_variability(
                db,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(report)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(str(e))


class _TopicAnalysisWorker(QThread):
    """Run the TF-IDF + KMeans topic clustering on demand.

    Slow (~25–60 s on 800K rows) and memory-hungry (TF-IDF matrix
    + dense SVD output add up to ~200 MB on top of sklearn's
    overhead). If a local LLM is currently loaded in the
    LoadedModelCache it can occupy 5–15 GB of RAM by itself, and
    running clustering on top can OOM the process. We force-evict
    the cache before starting; the model will load again on next
    use (model loading is idempotent and the cache is rebuilt
    lazily).
    """
    finished_ok = pyqtSignal(object)  # TopicAnalysis
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path):
        super().__init__()
        self.db_path = db_path

    def run(self):
        try:
            # Evict any loaded LLMs before sklearn allocates. The
            # eviction path is: drop strong refs to the model
            # tensors → run gc → clear CUDA cache (if available).
            # We surface it via the progress signal so the user
            # sees what's happening and isn't surprised when their
            # next chat call has to reload the model.
            try:
                from src.ai.model_cache import get_default_cache
                cache = get_default_cache()
                loaded = cache.loaded_summary()
                if loaded:
                    ram = cache.current_ram_gb()
                    self.progress.emit(
                        0, 0,
                        f"freeing {len(loaded)} loaded model"
                        f"{'s' if len(loaded) != 1 else ''} "
                        f"(~{ram:.1f} GB) for k-means")
                    cache.clear()
                    import gc
                    gc.collect()
                    try:
                        import torch
                        if torch.cuda.is_available():
                            torch.cuda.empty_cache()
                        if hasattr(torch, "mps") and \
                                torch.backends.mps.is_available():
                            torch.mps.empty_cache()
                    except ImportError:
                        pass
            except Exception as ex:
                # Eviction is best-effort. If the cache module
                # doesn't import for some reason we still try to
                # run the analysis — sklearn might fit anyway.
                self.progress.emit(
                    0, 0,
                    f"could not pre-evict model cache ({ex}); "
                    f"continuing")

            from src.ai.corpus_variability import (
                analyze_topic_distribution,
            )
            db = RephraseDatabase(self.db_path)
            analysis = analyze_topic_distribution(
                db,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(analysis)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(str(e))


class _PruneApplyWorker(QThread):
    """Run ``collect_ids_to_drop`` + ``apply_pruning`` off the UI
    thread so the dialog stays responsive during the multi-second
    delete phase. Backup-write happens inline on the worker too;
    we hand the result back to the UI for a single confirmation.
    """
    finished_ok = pyqtSignal(int, str)  # (n_deleted, backup_path)
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path, plan, *,
                 backup_path: Path):
        super().__init__()
        self.db_path = db_path
        self.plan = plan
        self.backup_path = backup_path

    def run(self):
        try:
            from src.ai.corpus_variability import (
                collect_ids_to_drop, apply_pruning,
            )
            db = RephraseDatabase(self.db_path)
            self.progress.emit(0, 0, "computing IDs to drop")
            ids = collect_ids_to_drop(db, self.plan)
            total = sum(len(v) for v in ids.values())
            if total == 0:
                self.finished_ok.emit(0, "")
                return
            # Backup phase — write rows-to-be-deleted as JSONL with
            # the category they're being dropped under.
            import json as _json
            self.progress.emit(0, total, "writing backup")
            wrote = 0
            with open(self.backup_path, "w", encoding="utf-8") as f:
                for category, id_list in ids.items():
                    if not id_list:
                        continue
                    CHUNK = 500
                    for i in range(0, len(id_list), CHUNK):
                        chunk = id_list[i:i + CHUNK]
                        placeholders = ",".join("?" * len(chunk))
                        cur = db._conn().execute(
                            f"SELECT * FROM rephrases "
                            f"WHERE id IN ({placeholders})",
                            chunk)
                        rid_to_cat = {rid: category for rid in chunk}
                        for row in cur:
                            d = dict(row)
                            d["_prune_category"] = rid_to_cat.get(
                                int(d["id"]), category)
                            f.write(_json.dumps(d, default=str) + "\n")
                            wrote += 1
                            if wrote % 1000 == 0:
                                self.progress.emit(
                                    wrote, total, "writing backup")
            self.progress.emit(total, total, "writing backup")
            # Delete phase.
            self.progress.emit(0, total, "deleting rows")
            n_deleted = apply_pruning(db, ids)
            self.progress.emit(total, total, "deleting rows")
            self.finished_ok.emit(n_deleted, str(self.backup_path))
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(str(e))


class _GenreScopeApplyWorker(QThread):
    """Runs the read-only :func:`plan_scope_filter` off the UI thread.

    The scan walks every accepted row and per-row classifies kind
    when the hard-genre filter would drop the row, so it's
    proportional to DB size — keep it off the UI thread to avoid
    freezing the dialog during a few-second scan on large DBs.
    """
    finished_ok = pyqtSignal(object)  # ScopeFilterPlan
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path, *, wanted_genres,
                 drop_untagged: bool):
        super().__init__()
        self.db_path = db_path
        self.wanted_genres = wanted_genres
        self.drop_untagged = drop_untagged

    def run(self):
        try:
            from src.data.genre_scope_apply import plan_scope_filter
            db = RephraseDatabase(self.db_path)
            plan = plan_scope_filter(
                db,
                self.wanted_genres,
                drop_untagged=self.drop_untagged,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(plan)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.failed.emit(str(e))


class _GenreScopeApplyDialog(QDialog):
    """Preview + apply the genre scope filter to the DB.

    Two-step UX:

      1. **Plan phase** — kicks the worker, shows progress, then
         renders a summary: total scanned, kept count, drop count
         (with reason breakdown), and up to 8 sample drop rows so
         the user can sanity-check before pulling the trigger.
      2. **Apply phase** — destructive deletion. The Apply button
         is disabled until the plan is ready; the user confirms
         once via a QMessageBox before any rows go.

    Mirrors the audit dialog's pattern: scope is inherited from the
    Fix Data picker (which itself reads Step 1) and shown read-only
    here. Sibling/ancillary genre expansion is applied automatically
    via :func:`expand_with_ancillaries`. Craft / theory / instructional
    rows are kept regardless of genre via the kind classifier.

    The "Also drop untagged rows" checkbox is the only knob the
    user has in this dialog. Default off (matches the export
    pipeline's "untagged is universal context" convention); flip
    on for a stricter purge.
    """

    def __init__(self, db_path: Path, *,
                 initial_genres=None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Apply genre scope (drop unrelated rows)")
        self.setMinimumSize(820, 640)
        self._scope = list(initial_genres or [])
        self._plan = None
        self._build_ui()
        scroll_dialog(self, 820, 640)          # fits a small screen (U.3b)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel(
            "<b>Apply genre scope (drop unrelated rows)</b>")
        f = title.font(); f.setPointSize(13); title.setFont(f)
        layout.addWidget(title)
        intro = QLabel(
            "Walks the DB and drops rows whose genre tag doesn't "
            "match the scope. <b>Sibling genres auto-include</b> "
            "(western pulls in frontier, horror pulls in gothic, "
            "etc.). <b>Craft / theory / instructional documents "
            "are kept regardless of genre tag</b> via the auto-"
            "kind classifier — they teach structure across genres."
            "<br><br>"
            "Click Plan to scan and preview; nothing is deleted "
            "until you click Apply.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
        layout.addWidget(intro)

        # Scope summary (read-only — inherited from Fix Data picker)
        from src.data.genres import (
            display_name, expand_with_ancillaries,
        )
        if self._scope:
            expanded = sorted(expand_with_ancillaries(set(self._scope)))
            added = [g for g in expanded if g not in self._scope]
            names = ", ".join(display_name(g)
                              for g in sorted(self._scope))
            summary_text = f"<b>Scope:</b> {names}"
            if added:
                added_names = ", ".join(display_name(g) for g in added)
                summary_text += (
                    f"<br><span style='color:{PALETTE['ink_soft']};'>"
                    f"+ auto-included sibling genres: "
                    f"{added_names}</span>")
            summary_text += (
                f"<br><span style='color:{PALETTE['ink_soft']};'>"
                f"+ craft / theory / instructional documents kept "
                f"regardless of genre tag</span>")
        else:
            summary_text = (
                "<b>⚠ No scope set on the main page.</b> "
                "Without a genre scope, this tool would drop "
                "nothing. Cancel and pick at least one genre on "
                "the main page first.")
        scope_label = QLabel(summary_text)
        scope_label.setWordWrap(True)
        scope_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;"
            f"padding:8px 10px;color:{PALETTE['ink']};font-size:11px;")
        layout.addWidget(scope_label)

        self.drop_untagged_cb = QCheckBox(
            "Also drop untagged rows (genre column empty)")
        self.drop_untagged_cb.setToolTip(
            "Off by default — matches the training pipeline's "
            "convention that untagged rows are universal context. "
            "Flip on for a stricter purge that removes everything "
            "without an explicit genre tag.")
        layout.addWidget(self.drop_untagged_cb)

        # Status / progress.
        self.status_label = QLabel(
            "Click Plan to scan the DB.")
        self.status_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;padding:8px;"
            "font-family:monospace;font-size:11px;")
        layout.addWidget(self.status_label)
        self.scan_bar = QProgressBar()
        self.scan_bar.setVisible(False)
        layout.addWidget(self.scan_bar)

        # Per-genre review section (populated after Plan runs).
        # Each row is one unique unmatched genre tag with a
        # checkbox (default checked = drop). Unchecking keeps that
        # genre's rows in the DB. Apply count updates live.
        from PyQt6.QtWidgets import QFrame
        review_intro = QLabel(
            "<b>Unmatched genres</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "(uncheck a genre to <i>keep</i> its rows; "
            "the Apply count updates live)</span>")
        review_intro.setWordWrap(True)
        review_intro.setVisible(False)
        self._review_intro = review_intro
        layout.addWidget(review_intro)

        # Scroll-wrapped frame so a long list of unmatched genres
        # doesn't push Apply off the dialog.
        self._review_scroll = QScrollArea()
        self._review_scroll.setWidgetResizable(True)
        self._review_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._review_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._review_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._review_scroll.setVisible(False)
        self._review_inner = QWidget()
        self._review_layout = QVBoxLayout(self._review_inner)
        self._review_layout.setContentsMargins(0, 0, 6, 0)
        self._review_layout.setSpacing(2)
        self._review_layout.addStretch()
        self._review_scroll.setWidget(self._review_inner)
        layout.addWidget(self._review_scroll, 1)

        # Per-genre checkbox state — populated by ``_render_review``.
        # ``genre_label → QCheckBox``; readers query ``isChecked``
        # to decide which row ids to delete on Apply.
        self._genre_drop_checkboxes: dict = {}

        # Action row.
        actions = QHBoxLayout()
        self.plan_btn = QPushButton("🔍 Plan (preview drops)")
        make_main(self.plan_btn, pad="6px 14px", bold=True)
        self.plan_btn.clicked.connect(self._on_plan)
        if not self._scope:
            self.plan_btn.setEnabled(False)
        actions.addWidget(self.plan_btn)
        actions.addStretch()
        self.cancel_btn = QPushButton("Close")
        self.cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self.cancel_btn)
        self.apply_btn = QPushButton("✓ Apply (delete planned rows)")
        make_remove(self.apply_btn, bold=True)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply)
        actions.addWidget(self.apply_btn)
        layout.addLayout(actions)

    def _on_plan(self):
        # Disable controls during scan; Apply stays disabled until
        # the plan returns and we re-render the per-genre review.
        self.plan_btn.setEnabled(False)
        self.apply_btn.setEnabled(False)
        self.drop_untagged_cb.setEnabled(False)
        self.scan_bar.setVisible(True)
        self.scan_bar.setRange(0, 0)
        self.status_label.setText("Scanning DB…")
        # Wipe any prior review (e.g. on re-Plan) so stale rows
        # don't linger underneath the new plan's results.
        self._genre_drop_checkboxes = {}
        self._review_intro.setVisible(False)
        self._review_scroll.setVisible(False)
        while self._review_layout.count():
            item = self._review_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._review_layout.addStretch()

        self._worker = _GenreScopeApplyWorker(
            self.db_path,
            wanted_genres=self._scope,
            drop_untagged=self.drop_untagged_cb.isChecked())
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_planned)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, done, total, msg):
        self.status_label.setText(msg)
        if total > 0:
            self.scan_bar.setRange(0, total)
            self.scan_bar.setValue(done)
        else:
            self.scan_bar.setRange(0, 0)

    def _on_failed(self, msg):
        self.scan_bar.setVisible(False)
        self.status_label.setText(f"⚠ Plan failed: {msg}")
        self._reenable_inputs()

    def _on_planned(self, plan):
        self._plan = plan
        self.scan_bar.setVisible(False)
        self._reenable_inputs()
        if not plan.drop_ids:
            self.status_label.setText(
                f"Scanned {plan.total_scanned:,} row(s) in "
                f"{plan.elapsed_seconds:.1f}s. <b>Nothing to "
                f"drop</b> — every row already matches the scope "
                f"(or is craft / theory / untagged-and-kept).")
            return
        reason_str = ", ".join(
            f"{n:,} {r}" for r, n in plan.by_reason.items())
        self.status_label.setText(
            f"Scanned {plan.total_scanned:,} row(s) in "
            f"{plan.elapsed_seconds:.1f}s. "
            f"<b>{plan.kept_count:,}</b> would be kept; "
            f"<b>{len(plan.drop_ids):,}</b> would be dropped "
            f"({reason_str}). Review per-genre below.")
        self._render_review(plan)
        self._refresh_apply_count()
        self.apply_btn.setEnabled(True)

    def _render_review(self, plan):
        """Build a per-genre checkbox row for every unique
        unmatched genre tag. Each row = checkbox + genre name +
        count + first sample preview."""
        from PyQt6.QtWidgets import QFrame
        # Wipe any previous rows (re-Plan rebuilds the list).
        while self._review_layout.count():
            item = self._review_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._genre_drop_checkboxes = {}

        # Sort genres by drop count descending so the biggest
        # offenders are at the top.
        sorted_genres = sorted(
            plan.drops_by_genre.items(),
            key=lambda kv: -len(kv[1]))
        for genre_label, ids in sorted_genres:
            row = QFrame()
            row.setStyleSheet(
                f"QFrame {{ background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};"
                " border-radius:4px; padding:6px 8px; }")
            row_lay = QVBoxLayout(row)
            row_lay.setContentsMargins(6, 4, 6, 4)
            row_lay.setSpacing(2)
            cb = QCheckBox(
                f"{genre_label}  ({len(ids):,} rows)")
            cb.setChecked(True)  # default: drop
            cb.setStyleSheet(f"font-weight: bold; color:{word_ink('error_ink')};")
            cb.toggled.connect(
                lambda _checked: self._refresh_apply_count())
            self._genre_drop_checkboxes[genre_label] = cb
            row_lay.addWidget(cb)
            sample = plan.first_samples_by_genre.get(genre_label, "")
            if sample:
                lbl = QLabel(
                    f"<span style='color:{PALETTE['ink_soft']};font-size:10px;'>"
                    f"e.g.: {_html_escape(sample)}</span>")
                lbl.setWordWrap(True)
                lbl.setStyleSheet("padding-left: 22px;")
                row_lay.addWidget(lbl)
            self._review_layout.addWidget(row)
        self._review_layout.addStretch()
        self._review_intro.setVisible(True)
        self._review_scroll.setVisible(True)

    def _refresh_apply_count(self):
        """Tally row ids across all checked genres and update the
        Apply button label so the user always sees the live count
        as they uncheck genres to keep."""
        if not self._plan:
            return
        total = 0
        for genre_label, cb in self._genre_drop_checkboxes.items():
            if cb.isChecked():
                total += len(self._plan.drops_by_genre.get(
                    genre_label, []))
        self.apply_btn.setText(
            f"✓ Apply (drop {total:,} rows)" if total
            else "✓ Apply (no genres checked)")
        self.apply_btn.setEnabled(total > 0)

    def _reenable_inputs(self):
        self.plan_btn.setEnabled(bool(self._scope))
        self.drop_untagged_cb.setEnabled(True)

    def _on_apply(self):
        if not self._plan:
            return
        # Collect ids only from genres the user left checked.
        # Unchecked genres = "keep these rows".
        ids_to_drop: list = []
        kept_genres: list = []
        for genre_label, cb in self._genre_drop_checkboxes.items():
            if cb.isChecked():
                ids_to_drop.extend(
                    self._plan.drops_by_genre.get(genre_label, []))
            else:
                kept_genres.append(genre_label)
        if not ids_to_drop:
            QMessageBox.information(
                self, "Nothing to drop",
                "All unmatched genres are unchecked — no rows "
                "would be deleted. Check at least one genre to "
                "drop, or close this dialog.")
            return
        kept_note = ""
        if kept_genres:
            kept_note = (
                f"\n\nUnchecked genres (kept in DB): "
                f"{', '.join(sorted(kept_genres))}")
        confirm = QMessageBox.question(
            self, "Apply genre scope filter?",
            f"Delete <b>{len(ids_to_drop):,}</b> row(s) from the "
            f"training DB across "
            f"<b>{sum(1 for cb in self._genre_drop_checkboxes.values() if cb.isChecked()):,}</b>"
            f" checked genres?\n\n"
            f"This is destructive — there is no built-in undo "
            f"(though existing JSONL exports are unaffected)."
            f"{kept_note}",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            from src.data.genre_scope_apply import apply_drops
            db = RephraseDatabase(self.db_path)
            n = apply_drops(db, ids_to_drop)
        except Exception as e:
            QMessageBox.warning(self, "Delete failed", str(e))
            return
        QMessageBox.information(
            self, "Rows dropped",
            f"Deleted {n:,} row(s).")
        self.accept()


class _PromptFitAuditWorker(QThread):
    """Run the prompt-fit cluster audit off the UI thread.

    The audit walks the DB, buckets rows by (source_type, shape),
    and TF-IDF/MiniBatchKMeans-clusters each bucket to surface
    outlier clusters. Same evict-LLM-cache-first pattern as
    :class:`_TopicAnalysisWorker` since clustering on a large DB
    can OOM if a model is loaded alongside.

    ``genre_filter`` (optional) scopes the audit to rows whose genre
    overlaps the supplied set; sibling genres expand automatically
    (western↔frontier, horror↔gothic) via the genres taxonomy.
    """
    finished_ok = pyqtSignal(object)  # AuditReport
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path, *,
                 genre_filter=None):
        super().__init__()
        self.db_path = db_path
        self.genre_filter = genre_filter

    def run(self):
        try:
            try:
                from src.ai.model_cache import get_default_cache
                cache = get_default_cache()
                if cache.loaded_summary():
                    self.progress.emit(
                        0, 0,
                        "freeing loaded models for clustering")
                    cache.clear()
                    import gc; gc.collect()
            except Exception:
                pass
            from src.data.prompt_fit_audit import audit
            db = RephraseDatabase(self.db_path)
            report = audit(
                db,
                genre_filter=self.genre_filter,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(report)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.failed.emit(str(e))


class _PromptFitAuditDialog(QDialog):
    """Cluster-based audit of (source_type × shape) buckets.

    Surfaces *outlier* clusters within each bucket so the user can
    drop systematic mis-fits the heuristic gate can't catch.
    Companion to the always-on heuristic gate in
    :mod:`prompt_fit_gate`: the gate handles obvious broken pairs
    automatically; this dialog handles drift that needs human
    review.

    Layout:
      * Status / progress bar while the audit runs.
      * One collapsible card per bucket with at least one outlier
        cluster. Each card lists the bucket's (source_type, shape),
        total rows, and clusters; outlier clusters are checkboxed
        with a sample row preview underneath.
      * Apply button at the bottom — drops only the *previewed*
        sample rows of each checked cluster (conservative v1).
    """

    def __init__(self, db_path: Path, *, parent=None,
                 initial_genres: Optional[list] = None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Audit prompt fit")
        self.setMinimumSize(820, 720)
        self._report = None
        self._cluster_checkboxes: list = []  # (cluster, QCheckBox)
        # Inherits scope from Fix Data picker (which itself reads
        # Step 1). Refinable inline via the scope widget's Refine
        # button so power users can audit a different slice without
        # leaving the dialog.
        self._scope_widget: Optional[_GenreScopeWidget] = None
        self._initial_genres = list(initial_genres or [])
        self._build_ui()
        scroll_dialog(self, 820, 720)          # fits a small screen (U.3b)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("<b>Audit prompt fit (cluster review)</b>")
        f = title.font(); f.setPointSize(13); title.setFont(f)
        layout.addWidget(title)
        intro = QLabel(
            "Groups every accepted row by <i>source_type × data "
            "shape</i> (the same buckets the export pipeline uses), "
            "then clusters each bucket and surfaces any clusters "
            "that look like systematic mis-fits — content that "
            "drifted off-purpose. Review the samples and approve "
            "the ones to drop. <b>Conservative v1:</b> only the "
            "previewed sample rows of each checked cluster are "
            "deleted, not the whole cluster.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
        layout.addWidget(intro)

        # Inherited-scope summary with collapsible Refine grid.
        # Pre-checked from initial_genres (which came from Step 1
        # via the Fix Data picker); user can refine inline if they
        # want to audit a different slice for this run.
        self._scope_widget = _GenreScopeWidget(
            initial_scope=self._initial_genres, parent=self)
        layout.addWidget(self._scope_widget)

        run_row = QHBoxLayout()
        run_row.addStretch()
        self.run_btn = QPushButton("▶ Run audit")
        make_main(self.run_btn, pad="6px 14px", bold=True)
        self.run_btn.clicked.connect(self._kick_off)
        run_row.addWidget(self.run_btn)
        layout.addLayout(run_row)

        self.status_label = QLabel("Click Run audit to start.")
        self.status_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;padding:8px;"
            "font-family:monospace;font-size:11px;")
        layout.addWidget(self.status_label)


        self.audit_bar = QProgressBar()
        self.audit_bar.setRange(0, 1)
        self.audit_bar.setValue(0)
        self.audit_bar.setVisible(True)
        layout.addWidget(self.audit_bar)

        # Scrollable area for bucket cards (one per bucket with
        # outliers). Shown empty until the audit completes.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        self._cards_holder = QWidget()
        self._cards_layout = QVBoxLayout(self._cards_holder)
        self._cards_layout.setContentsMargins(0, 0, 4, 0)
        self._cards_layout.setSpacing(8)
        self._cards_layout.addStretch()
        scroll.setWidget(self._cards_holder)
        layout.addWidget(scroll, 1)

        # Action row.
        actions = QHBoxLayout()
        actions.addStretch()
        self.close_btn = stay_plain(QPushButton("Close"))
        self.close_btn.clicked.connect(self.reject)
        actions.addWidget(self.close_btn)
        self.apply_btn = QPushButton("✓ Drop checked clusters")
        make_remove(self.apply_btn, bold=True)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply)
        actions.addWidget(self.apply_btn)
        layout.addLayout(actions)

    def _reenable_scope_controls(self):
        """Re-enable the run button after a run ends. (Genre picker
        was removed — scope is inherited and read-only here.)"""
        self.run_btn.setEnabled(True)

    def _kick_off(self):
        # Scope is inherited from the Fix Data picker (which itself
        # read it from Step 1) and may have been refined inline via
        # the scope widget's Refine button. Empty list = audit all
        # rows.
        selected = (self._scope_widget.current_scope()
                    if self._scope_widget else [])
        # Disable the run button while running so the user can't
        # kick a second audit on top of the first.
        self.run_btn.setEnabled(False)
        # Reset cluster-cards holder for re-runs.
        self._cluster_checkboxes = []
        if hasattr(self, "_cards_layout"):
            while self._cards_layout.count():
                item = self._cards_layout.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.deleteLater()
            self._cards_layout.addStretch()
        self.audit_bar.setVisible(True)
        self.audit_bar.setRange(0, 0)
        scope_msg = (f"scope: {', '.join(sorted(selected))} "
                     f"(+ ancillaries)" if selected
                     else "scope: all genres")
        self.status_label.setText(f"Scanning… ({scope_msg})")
        self._worker = _PromptFitAuditWorker(
            self.db_path,
            genre_filter=selected if selected else None)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, done: int, total: int, msg: str):
        self.status_label.setText(msg)
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(done)
        else:
            self.audit_bar.setRange(0, 0)  # indeterminate

    def _on_failed(self, msg: str):
        self.audit_bar.setVisible(False)
        self.status_label.setText(f"⚠ Audit failed: {msg}")
        self._reenable_scope_controls()

    def _on_finished(self, report):
        self._report = report
        self.audit_bar.setVisible(False)
        self._reenable_scope_controls()
        if not report.available:
            self.status_label.setText(f"⚠ {report.error}")
            return
        if not report.buckets:
            self.status_label.setText(
                report.error or "No buckets large enough to audit.")
            return
        n_outliers = sum(len(b.outlier_clusters) for b in report.buckets)
        if n_outliers == 0:
            self.status_label.setText(
                f"Scanned {report.total_rows_scanned:,} rows in "
                f"{report.elapsed_seconds:.1f}s across "
                f"{len(report.buckets)} bucket(s). "
                f"<b>No outlier clusters found.</b>")
            return
        self.status_label.setText(
            f"Scanned {report.total_rows_scanned:,} rows in "
            f"{report.elapsed_seconds:.1f}s. Found "
            f"<b>{n_outliers}</b> outlier cluster(s) across "
            f"{sum(1 for b in report.buckets if b.outlier_clusters)} "
            f"bucket(s). Tick the clusters whose samples don't fit "
            f"the bucket's purpose, then click Apply.")
        self._render_bucket_cards(report)
        self.apply_btn.setEnabled(True)

    def _render_bucket_cards(self, report):
        from src.data.prompt_fit_audit import shape_label
        # Drop the trailing stretch so cards insert before it.
        # We re-add the stretch at the end so the cards collect at
        # the top of the scroll area.
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        from PyQt6.QtWidgets import QFrame
        for bucket in report.buckets:
            if not bucket.outlier_clusters:
                continue
            st, shape = bucket.bucket_key
            card = QFrame()
            card.setStyleSheet(
                f"QFrame {{ background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};"
                " border-radius:6px; padding:10px; }")
            card_lay = QVBoxLayout(card)
            card_lay.setContentsMargins(10, 8, 10, 8)
            card_lay.setSpacing(6)
            head = QLabel(
                f"<b>{st}</b> · <i>{shape_label(shape)}</i> &nbsp;—&nbsp; "
                f"{bucket.total_rows:,} rows in {bucket.n_clusters} clusters; "
                f"<b>{len(bucket.outlier_clusters)}</b> flagged as outliers")
            head.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
            card_lay.addWidget(head)

            for cluster in bucket.outlier_clusters:
                cb_label = (
                    f"Cluster #{cluster.cluster_id} · "
                    f"{cluster.size:,} rows · "
                    f"typicality {cluster.typicality:.2f} · "
                    f"top terms: "
                    f"{', '.join(cluster.top_terms[:3]) or '—'}")
                cb = QCheckBox(cb_label)
                cb.setStyleSheet(
                    f"QCheckBox {{ color:{word_ink('error_ink')}; font-weight:bold; }}")
                card_lay.addWidget(cb)
                self._cluster_checkboxes.append((cluster, cb))

                # Sample rows (input → output), each truncated.
                for in_text, out_text in zip(
                        cluster.sample_inputs, cluster.sample_outputs):
                    row = QLabel(
                        f"<span style='color:{PALETTE['ink_soft']};'>in:</span> "
                        f"{_html_escape(in_text)}<br>"
                        f"<span style='color:{PALETTE['ink_soft']};'>out:</span> "
                        f"{_html_escape(out_text)}")
                    row.setWordWrap(True)
                    row.setStyleSheet(
                        f"background:{PALETTE['surface_soft']};border-left:3px solid {PALETTE['error_border']};"
                        "border-radius:3px;padding:6px 8px;"
                        f"font-size:11px;color:{PALETTE['ink']};margin-left:18px;")
                    card_lay.addWidget(row)

            self._cards_layout.addWidget(card)
        self._cards_layout.addStretch()

    def _on_apply(self):
        checked = [c for c, cb in self._cluster_checkboxes
                   if cb.isChecked()]
        if not checked:
            QMessageBox.information(
                self, "Nothing checked",
                "Tick at least one cluster's checkbox before "
                "applying.")
            return
        ids = []
        for c in checked:
            ids.extend(c.sample_row_ids)
        ids = list(set(ids))
        confirm = QMessageBox.question(
            self, "Drop previewed rows?",
            f"Delete {len(ids):,} row(s) from the training DB?\n\n"
            f"This drops only the rows shown in the previews of "
            f"the checked clusters — not the entire clusters.\n\n"
            f"There is no built-in undo — the rows are removed "
            f"from the DB. Existing JSONL exports are unaffected.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if confirm != QMessageBox.StandardButton.Yes:
            return
        from src.data.prompt_fit_audit import delete_rows_by_id
        try:
            db = RephraseDatabase(self.db_path)
            n = delete_rows_by_id(db, ids)
        except Exception as e:
            QMessageBox.warning(
                self, "Delete failed", str(e))
            return
        QMessageBox.information(
            self, "Rows dropped",
            f"Deleted {n:,} row(s). Re-run the audit to refresh "
            f"the cluster view.")
        self.accept()


def _html_escape(s: str) -> str:
    """Minimal HTML escape for the QLabel sample previews."""
    return (s or "").replace("&", "&amp;").replace("<", "&lt;") \
                    .replace(">", "&gt;")


class _VariabilityPruneDialog(QDialog):
    """Audit + prune the corpus for variability.

    Three categories the user toggles independently:

      * **Exact duplicates** — rows whose ``output_text`` is byte-
        for-byte identical to another row. Drops all but the
        oldest copy. Always safe; the model learned nothing from
        the duplicates.
      * **Repeated openers** — rows whose first 80 chars match
        another row's, capped at 5 distinct outputs per opener.
        Catches templated boilerplate that escaped exact-dedup.
      * **Source dominance** — any source with more than 40% of
        rows is randomly sampled down to 40%. Prevents one corpus
        from drowning out the others.

    Shown stats include per-category drop counts (computed as if
    each category were applied alone) and a few example groups so
    the user can sanity-check what's being removed before
    approving. Approving multiple categories applies them in order
    — exact → opener → source-dominance — with later categories
    only acting on rows the earlier ones haven't already marked.
    """

    def __init__(self, db_path: Path, *, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._report = None  # set by worker
        self._worker: Optional[_VariabilityAuditWorker] = None

        self.setWindowTitle("Prune corpus for variability")
        self.setMinimumSize(720, 600)
        self._build_ui()
        scroll_dialog(self, 720, 600)          # fits a small screen (U.3b)
        self._kick_off_audit()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("<b>Prune corpus for variability</b>")
        f = title.font(); f.setPointSize(13); title.setFont(f)
        layout.addWidget(title)

        intro = QLabel(
            "Looks for rows that hurt corpus diversity — exact "
            "duplicates, oversampled openers, and dominant "
            "sources — and lets you approve each category before "
            "anything is dropped. Separate from <i>Clean junk "
            "rows</i>: this drops <b>redundant</b> rows, not "
            "<b>bad</b> ones.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
        layout.addWidget(intro)

        # Status / scanning indicator.
        self.status_label = QLabel("Scanning DB…")
        self.status_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;padding:8px;"
            "font-family:monospace;font-size:11px;")
        layout.addWidget(self.status_label)

        # Progress bar shown during the per-row compression + TTR
        # pass (~15s on 800K rows). Hidden once the audit completes.
        self.audit_bar = QProgressBar()
        self.audit_bar.setRange(0, 1)
        self.audit_bar.setValue(0)
        self.audit_bar.setFormat("%p%")
        self.audit_bar.setVisible(False)
        layout.addWidget(self.audit_bar)

        # ── Per-category checkbox blocks. Built once, rendered
        # empty until the audit completes.
        # Wrapped in a QScrollArea because the five cards together
        # — each with a wrapped description, a stats line, and up
        # to six wrapped example lines — easily exceed any
        # reasonable dialog height. Without scrolling, the bottom
        # cards (and the summary + Apply button below them) get
        # pushed off-screen on a typical laptop display.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        scroll_inner = QWidget()
        cards_layout = QVBoxLayout(scroll_inner)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(8)

        self.exact_box = self._build_category_box(
            title="Exact duplicates",
            desc=("Same output_text as another row, byte-for-"
                  "byte. Always safe to drop — keeps the oldest "
                  "copy of each."),
            color_bg=TINTS["red"][0], color_border=TINTS["red"][1],
            color_text=TINTS["red"][2])
        cards_layout.addWidget(self.exact_box["frame"])

        self.opener_box = self._build_category_box(
            title="Repeated openers",
            desc=("Different bodies but identical first 80 "
                  "characters of output. Caps each opener at 5 "
                  "rows — beyond that we're oversampling the "
                  "same starting cadence."),
            color_bg=TINTS["yellow"][0], color_border=TINTS["yellow"][1],
            color_text=TINTS["yellow"][2])
        cards_layout.addWidget(self.opener_box["frame"])

        self.source_box = self._build_category_box(
            title="Source dominance",
            desc=("Sources with more than 40% of total rows get "
                  "randomly sampled down to 40%. Prevents one "
                  "corpus from drowning out the others. Applied "
                  "AFTER dedup — recomputed on what survives."),
            color_bg=TINTS["blue"][0], color_border=TINTS["blue"][1],
            color_text=TINTS["blue"][2])
        cards_layout.addWidget(self.source_box["frame"])

        self.repetitive_box = self._build_category_box(
            title="Repetitive rows (compression ratio)",
            desc=("Long rows whose output_text compresses to < 25% "
                  "of its size. Catches dialogue-tag spam, list "
                  "outputs, and repeated tokens that surface-byte "
                  "dedup misses. Lower compression = more "
                  "repetitive."),
            color_bg=TINTS["pink"][0], color_border=TINTS["pink"][1],
            color_text=TINTS["pink"][2])
        cards_layout.addWidget(self.repetitive_box["frame"])

        self.low_div_box = self._build_category_box(
            title="Low-diversity rows (type-token ratio)",
            desc=("Rows with a unique-words ratio below 0.35 over "
                  "≥50 words. Flags shallow content even when "
                  "compression looks fine — e.g. \"Alice said. "
                  "Bob said. Carol said.\" has decent compression "
                  "but very low TTR."),
            color_bg=TINTS["green"][0], color_border=TINTS["green"][1],
            color_text=TINTS["green"][2])
        cards_layout.addWidget(self.low_div_box["frame"])

        self.near_dup_box = self._build_category_box(
            title="Near-duplicates (MinHash + LSH)",
            desc=("Rows whose 5-word shingles have ≥85% Jaccard "
                  "overlap with another row. Catches paraphrased "
                  "/ lightly-edited duplicates exact-dedup misses. "
                  "Drops all but the oldest in each cluster."),
            color_bg=TINTS["orange"][0], color_border=TINTS["orange"][1],
            color_text=TINTS["orange"][2])
        cards_layout.addWidget(self.near_dup_box["frame"])

        self.lang_box = self._build_category_box(
            title="Non-English rows (language detection)",
            desc=("Rows whose detected language is not English. "
                  "HuggingFace datasets sometimes include "
                  "non-English content in supposedly-English "
                  "splits. Requires the `langdetect` package — "
                  "the audit notes when it's missing."),
            color_bg=TINTS["violet"][0], color_border=TINTS["violet"][1],
            color_text=TINTS["violet"][2])
        cards_layout.addWidget(self.lang_box["frame"])

        # Topic-clustering card has an extra "Analyze topics" button
        # because the analysis is slow (2-3 min) and pulls in
        # scikit-learn — we only run it when the user opts in. Until
        # they click, the checkbox stays disabled.
        self.topic_box = self._build_topic_card()
        cards_layout.addWidget(self.topic_box["frame"])

        # Trailing stretch keeps the cards anchored at the top of
        # the scroll viewport so empty space (when there's only
        # one populated category) appears below the cards rather
        # than expanding them.
        cards_layout.addStretch()
        scroll.setWidget(scroll_inner)
        # ``stretch=1`` makes the scroll area absorb the dialog's
        # spare vertical space; the header above and footer below
        # stay at their natural heights.
        layout.addWidget(scroll, 1)

        # Footer summary + actions.
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet(
            f"padding:8px;background:{PALETTE['surface_soft']};border-radius:4px;"
            f"color:{PALETTE['ink']};")
        layout.addWidget(self.summary_label)

        actions = QHBoxLayout()
        self.cancel_btn = stay_plain(QPushButton("Close"))
        self.cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self.cancel_btn)
        actions.addStretch()
        self.apply_btn = QPushButton("✓ Apply approved categories")
        make_main(self.apply_btn, pad="6px 14px", bold=True)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply_clicked)
        actions.addWidget(self.apply_btn)
        layout.addLayout(actions)

    def _build_category_box(self, *, title: str, desc: str,
                            color_bg: str, color_border: str,
                            color_text: str) -> Dict[str, Any]:
        """Build a labelled bordered group with a checkbox + text.

        Returns the widgets the audit-render step will populate
        with concrete numbers + sample groups once the report
        comes back.
        """
        frame = QGroupBox(title)
        frame.setStyleSheet(
            f"QGroupBox {{ background:{color_bg}; "
            f"border:1px solid {color_border}; "
            f"border-radius:6px; padding-top:18px; margin-top:6px; "
            f"font-weight:bold; color:{word_ink(color_text, color_bg)}; }}")
        v = QVBoxLayout(frame)

        desc_lbl = QLabel(desc)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(
            f"color:{word_ink(color_text, color_bg)}; font-size:11px; font-weight:normal;")
        v.addWidget(desc_lbl)

        cb = QCheckBox("Drop these rows")
        cb.setEnabled(False)
        cb.toggled.connect(self._update_summary)
        v.addWidget(cb)

        stats_lbl = QLabel("")
        stats_lbl.setWordWrap(True)
        stats_lbl.setStyleSheet(
            f"color:{PALETTE['ink']}; font-size:11px; font-weight:normal;")
        v.addWidget(stats_lbl)

        examples_lbl = QLabel("")
        examples_lbl.setWordWrap(True)
        examples_lbl.setTextFormat(Qt.TextFormat.RichText)
        examples_lbl.setStyleSheet(
            f"color:{PALETTE['ink']}; font-size:10px; font-weight:normal; "
            "font-family:monospace; padding-top:4px;")
        v.addWidget(examples_lbl)

        return {
            "frame": frame, "checkbox": cb,
            "stats": stats_lbl, "examples": examples_lbl,
        }

    def _build_topic_card(self) -> Dict[str, Any]:
        """Special card for the topic-clustering category.

        Differs from the standard cards because clustering is slow
        and opt-in: we don't fire it during the initial audit.
        Instead the card shows an "Analyze topics" button up front;
        the rest of the card (checkbox, stats, examples) stays
        empty until the user clicks the button and the analysis
        finishes.
        """
        frame = QGroupBox("Topic over-representation (TF-IDF + KMeans)")
        frame.setStyleSheet(
            f"QGroupBox {{ background:{PALETTE['info_tint']}; border:1px solid {PALETTE['info_border']}; "
            "border-radius:6px; padding-top:18px; margin-top:6px; "
            f"font-weight:bold; color:{PALETTE['info_ink']}; }}")
        v = QVBoxLayout(frame)

        desc_lbl = QLabel(
            "Clusters rows by content similarity (50 topics) and "
            "caps any cluster bigger than 5% of the corpus. Catches "
            "subject-matter over-representation that surface "
            "measures miss — e.g. lots of \"swords and dragons\" "
            "rows that all read differently. Slow (~2-3 min on a "
            "large DB) and requires <code>scikit-learn</code>, so "
            "it runs only when you click the button below.")
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(
            f"color:{PALETTE['info_ink']}; font-size:11px; font-weight:normal;")
        v.addWidget(desc_lbl)

        # The "compute" button itself + a status-on-click line.
        btn_row = QHBoxLayout()
        analyze_btn = QPushButton("🔬 Analyze topics")
        plain(analyze_btn, 13, "5px 12px")
        analyze_btn.clicked.connect(self._on_analyze_topics_clicked)
        btn_row.addWidget(analyze_btn)
        btn_row.addStretch()
        v.addLayout(btn_row)

        cb = QCheckBox("Drop these rows")
        cb.setEnabled(False)
        cb.toggled.connect(self._update_summary)
        v.addWidget(cb)

        stats_lbl = QLabel(
            "<i>Click <b>Analyze topics</b> to run TF-IDF + "
            "KMeans clustering. This typically takes 2-3 minutes "
            "on a large corpus.</i>")
        stats_lbl.setWordWrap(True)
        stats_lbl.setStyleSheet(
            f"color:{PALETTE['info_ink']}; font-size:11px; font-weight:normal;")
        v.addWidget(stats_lbl)

        examples_lbl = QLabel("")
        examples_lbl.setWordWrap(True)
        examples_lbl.setTextFormat(Qt.TextFormat.RichText)
        examples_lbl.setStyleSheet(
            f"color:{PALETTE['ink']}; font-size:10px; font-weight:normal; "
            "font-family:monospace; padding-top:4px;")
        v.addWidget(examples_lbl)

        return {
            "frame": frame, "checkbox": cb,
            "stats": stats_lbl, "examples": examples_lbl,
            "analyze_btn": analyze_btn,
            "analysis": None,  # holds the TopicAnalysis once done
        }

    # ── Topic clustering — on-demand ──────────────────────

    def _on_analyze_topics_clicked(self):
        """Kick off TF-IDF + KMeans on a worker thread.

        Reuses the dialog's existing ``audit_bar`` so the user
        gets a unified progress experience whether the bar is
        showing the initial audit, the topic compute, or the
        apply-phase. Disables the Apply button while we work so
        the user can't fire two operations against the same DB.
        """
        self.topic_box["analyze_btn"].setEnabled(False)
        self.topic_box["analyze_btn"].setText("Analyzing…")
        self.audit_bar.setVisible(True)
        self.audit_bar.setRange(0, 0)
        self.audit_bar.setFormat("starting topic analysis")
        self.apply_btn.setEnabled(False)
        self._topic_worker = _TopicAnalysisWorker(self.db_path)
        self._topic_worker.progress.connect(self._on_topic_progress)
        self._topic_worker.finished_ok.connect(self._on_topics_done)
        self._topic_worker.failed.connect(self._on_topics_failed)
        self._topic_worker.start()

    def _on_topic_progress(self, current: int, total: int, label: str):
        # Same shape as ``_on_audit_progress`` but updates the
        # status line to mention k-means / TF-IDF specifically so
        # the user knows what's running.
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(current)
            self.audit_bar.setFormat(f"{label} — %p%")
        else:
            self.audit_bar.setRange(0, 0)
            self.audit_bar.setFormat(label)
        self.status_label.setText(
            f"Topic analysis: <b>{label}</b>")

    def _on_topics_done(self, analysis):
        self.topic_box["analysis"] = analysis
        self.topic_box["analyze_btn"].setEnabled(True)
        self.topic_box["analyze_btn"].setText("🔬 Re-analyze")
        self.audit_bar.setVisible(False)
        self.apply_btn.setEnabled(True)
        if not analysis.available:
            self.topic_box["stats"].setText(
                f"<span style='color:{word_ink('error_ink')};'>"
                f"{analysis.error}</span>")
            return
        if analysis.error:
            self.topic_box["stats"].setText(
                f"<span style='color:{word_ink('error_ink')};'>"
                f"{analysis.error}</span>")
            return
        if analysis.total_drops == 0:
            self.topic_box["stats"].setText(
                f"Clustered {analysis.total_rows:,} rows into "
                f"{analysis.n_clusters} topics. None exceeds the "
                f"5% cap — no over-representation detected.")
            return
        cb = self.topic_box["checkbox"]
        cb.setEnabled(True)
        cb.setChecked(False)
        self.topic_box["stats"].setText(
            f"Clustered {analysis.total_rows:,} rows into "
            f"{analysis.n_clusters} topics. "
            f"<b>{len(analysis.over_cap_clusters):,}</b> "
            f"exceed the 5% cap · would drop "
            f"<b>{analysis.total_drops:,}</b> rows.")
        lines = ["<i>Largest over-cap clusters:</i><br>"]
        for c in analysis.over_cap_clusters[:6]:
            terms = ", ".join(c.top_terms[:6]) if c.top_terms else "—"
            preview = (c.sample_text[:90].replace("<", "&lt;")
                       .replace(">", "&gt;"))
            lines.append(
                f"&nbsp;&nbsp;<b>cluster {c.cluster_id}</b>: "
                f"{c.rows:,} rows ({c.pct_of_total:.1f}%) → "
                f"cap {c.target_rows:,} (drop {c.drops:,})<br>"
                f"&nbsp;&nbsp;&nbsp;&nbsp;<i>terms:</i> {terms}<br>"
                f"&nbsp;&nbsp;&nbsp;&nbsp;<i>sample:</i> "
                f"{preview}…")
        self.topic_box["examples"].setText("<br>".join(lines))
        self._update_summary()

    def _on_topics_failed(self, msg: str):
        self.topic_box["analyze_btn"].setEnabled(True)
        self.topic_box["analyze_btn"].setText("🔬 Analyze topics")
        self.audit_bar.setVisible(False)
        self.apply_btn.setEnabled(True)
        self.topic_box["stats"].setText(
            f"<span style='color:{word_ink('error_ink')};'>"
            f"Topic analysis failed: {msg}</span>")

    # ── Audit ─────────────────────────────────────────────

    def _kick_off_audit(self):
        self.audit_bar.setVisible(True)
        self._worker = _VariabilityAuditWorker(self.db_path)
        self._worker.progress.connect(self._on_audit_progress)
        self._worker.finished_ok.connect(self._on_audit_done)
        self._worker.failed.connect(self._on_audit_failed)
        self._worker.start()

    def _on_audit_progress(self, current: int, total: int, label: str):
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(current)
            self.audit_bar.setFormat(f"{label} — %p%")
        else:
            self.audit_bar.setRange(0, 0)
            self.audit_bar.setFormat(label)
        self.status_label.setText(
            f"{label}: {current:,} of {total:,}")

    def _on_audit_done(self, report):
        self._report = report
        self.audit_bar.setVisible(False)
        self.status_label.setText(
            f"Scanned <b>{report.total_rows:,}</b> accepted rows.")
        self._render_report(report)
        self.apply_btn.setEnabled(True)
        self._update_summary()

    def _on_audit_failed(self, msg: str):
        self.status_label.setText(
            f"<span style='color:{word_ink('error_ink')}'>Audit failed: {msg}</span>")

    def _render_report(self, report):
        # Exact dupes
        cb = self.exact_box["checkbox"]
        if report.exact_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(True)
            self.exact_box["stats"].setText(
                f"<b>{report.exact_groups:,}</b> duplicate groups · "
                f"would drop <b>{report.exact_drops:,}</b> rows.")
            self.exact_box["examples"].setText(
                self._examples_block(report.exact_examples,
                                     "× duplicates"))
        else:
            self.exact_box["stats"].setText(
                "No exact duplicates found.")

        # Opener dupes
        cb = self.opener_box["checkbox"]
        if report.opener_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(False)  # less aggressive default
            self.opener_box["stats"].setText(
                f"<b>{report.opener_groups:,}</b> over-cap opener "
                f"groups · would drop <b>{report.opener_drops:,}"
                f"</b> rows.")
            self.opener_box["examples"].setText(
                self._examples_block(report.opener_examples,
                                     " distinct outputs"))
        else:
            self.opener_box["stats"].setText(
                "No oversampled openers detected.")

        # Source dominance
        cb = self.source_box["checkbox"]
        if report.source_dominance:
            cb.setEnabled(True)
            cb.setChecked(False)
            self.source_box["stats"].setText(
                f"<b>{len(report.source_dominance):,}</b> source(s) "
                f"over the 40% cap · "
                f"would drop up to <b>"
                f"{report.source_dominance_drops:,}</b> rows "
                f"(recomputed against post-dedup state).")
            lines = []
            for s in report.source_dominance:
                lines.append(
                    f"&nbsp;&nbsp;{s.label}: <b>{s.rows:,}</b> rows "
                    f"({s.pct_of_total:.1f}%) → cap "
                    f"{s.target_rows:,} (drop {s.drops:,})")
            self.source_box["examples"].setText("<br>".join(lines))
        else:
            self.source_box["stats"].setText(
                "No source exceeds the 40% cap.")

        # Repetitive rows
        cb = self.repetitive_box["checkbox"]
        if report.repetitive_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(False)
            self.repetitive_box["stats"].setText(
                f"<b>{report.repetitive_drops:,}</b> rows compress "
                f"to < 25% of their size (≥200 chars).")
            lines = ["<i>Most repetitive examples (lowest "
                     "compression ratio first):</i><br>"]
            for ex in report.repetitive_examples[:6]:
                preview = (ex.sample_text[:90].replace("<", "&lt;")
                           .replace(">", "&gt;"))
                lines.append(
                    f"&nbsp;&nbsp;ratio={ex.n_dupes / 100:.2f}: "
                    f"{preview}…")
            self.repetitive_box["examples"].setText(
                "<br>".join(lines))
        else:
            self.repetitive_box["stats"].setText(
                "No highly-repetitive rows detected.")

        # Low-diversity rows
        cb = self.low_div_box["checkbox"]
        if report.low_diversity_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(False)
            self.low_div_box["stats"].setText(
                f"<b>{report.low_diversity_drops:,}</b> rows have "
                f"TTR below 0.35 (≥50 words).")
            lines = ["<i>Lowest-TTR examples first:</i><br>"]
            for ex in report.low_diversity_examples[:6]:
                preview = (ex.sample_text[:90].replace("<", "&lt;")
                           .replace(">", "&gt;"))
                lines.append(
                    f"&nbsp;&nbsp;TTR={ex.n_dupes / 100:.2f}: "
                    f"{preview}…")
            self.low_div_box["examples"].setText(
                "<br>".join(lines))
        else:
            self.low_div_box["stats"].setText(
                "No low-diversity rows detected.")

        # Near-duplicates (MinHash + LSH)
        cb = self.near_dup_box["checkbox"]
        if report.near_dup_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(False)
            self.near_dup_box["stats"].setText(
                f"<b>{report.near_dup_clusters:,}</b> near-duplicate "
                f"clusters · would drop <b>{report.near_dup_drops:,}"
                f"</b> rows (keeping the oldest in each cluster).")
            lines = ["<i>Largest clusters first:</i><br>"]
            for ex in report.near_dup_examples[:6]:
                preview = (ex.sample_text[:90].replace("<", "&lt;")
                           .replace(">", "&gt;"))
                lines.append(
                    f"&nbsp;&nbsp;{ex.n_dupes} similar rows: "
                    f"{preview}…")
            self.near_dup_box["examples"].setText(
                "<br>".join(lines))
        else:
            self.near_dup_box["stats"].setText(
                "No near-duplicate clusters detected.")

        # Language detection
        cb = self.lang_box["checkbox"]
        if not report.langdetect_available:
            cb.setEnabled(False)
            self.lang_box["stats"].setText(
                "<i>langdetect not installed — run "
                "<code>pip install langdetect</code> to enable "
                "this category.</i>")
        elif report.non_target_lang_drops > 0:
            cb.setEnabled(True)
            cb.setChecked(False)
            # Render the breakdown (top 6 by count) so the user can
            # see which languages are actually showing up.
            top_langs = sorted(
                report.lang_breakdown.items(),
                key=lambda kv: -kv[1])[:6]
            breakdown = " · ".join(
                f"<b>{lang}</b>: {n:,}" for lang, n in top_langs)
            self.lang_box["stats"].setText(
                f"<b>{report.non_target_lang_drops:,}</b> rows "
                f"detected as non-English.<br>"
                f"<span style='color:{PALETTE['ink']};font-size:11px;'>"
                f"Detected languages: {breakdown}</span>")
            lines = ["<i>Examples:</i><br>"]
            for ex in report.non_target_lang_examples[:6]:
                preview = (ex.sample_text[:120].replace("<", "&lt;")
                           .replace(">", "&gt;"))
                lines.append(f"&nbsp;&nbsp;{preview}…")
            self.lang_box["examples"].setText(
                "<br>".join(lines))
        else:
            self.lang_box["stats"].setText(
                "All accepted rows detected as English.")

    @staticmethod
    def _examples_block(examples, count_label: str) -> str:
        if not examples:
            return ""
        lines = ["<i>Examples:</i><br>"]
        for ex in examples[:6]:
            preview = (ex.sample_text[:90].replace("<", "&lt;")
                       .replace(">", "&gt;"))
            lines.append(
                f"&nbsp;&nbsp;{ex.n_dupes}{count_label}: "
                f"{preview}…")
        return "<br>".join(lines)

    # ── Live summary ──────────────────────────────────────

    def _update_summary(self):
        if not self._report:
            return
        # Worst-case drop count (each category counted as if applied
        # alone). Actual joint apply will be lower because the
        # categories overlap; we say so in the label.
        approved = []
        upper = 0
        if self.exact_box["checkbox"].isChecked():
            approved.append("exact dupes")
            upper += self._report.exact_drops
        if self.opener_box["checkbox"].isChecked():
            approved.append("repeated openers")
            upper += self._report.opener_drops
        if self.source_box["checkbox"].isChecked():
            approved.append("source dominance")
            upper += self._report.source_dominance_drops
        if self.repetitive_box["checkbox"].isChecked():
            approved.append("repetitive rows")
            upper += self._report.repetitive_drops
        if self.low_div_box["checkbox"].isChecked():
            approved.append("low-diversity rows")
            upper += self._report.low_diversity_drops
        if self.near_dup_box["checkbox"].isChecked():
            approved.append("near-duplicates")
            upper += self._report.near_dup_drops
        if self.lang_box["checkbox"].isChecked():
            approved.append("non-English rows")
            upper += self._report.non_target_lang_drops
        analysis = self.topic_box.get("analysis")
        if (analysis is not None and analysis.available
                and self.topic_box["checkbox"].isChecked()):
            approved.append("topic over-representation")
            upper += analysis.total_drops

        if not approved:
            self.summary_label.setText(
                "<i>Nothing approved yet — pick at least one "
                "category above to enable Apply.</i>")
            return
        worst_remaining = self._report.total_rows - upper
        self.summary_label.setText(
            f"Approved: <b>{', '.join(approved)}</b>.<br>"
            f"Up to <b>{upper:,}</b> rows would be dropped — "
            f"remaining ≥ <b>{worst_remaining:,}</b> rows. "
            f"Joint apply de-duplicates overlap, so the actual "
            f"drop count is usually lower.")

    # ── Apply ─────────────────────────────────────────────

    def _on_apply_clicked(self):
        if not self._report:
            return
        from src.ai.corpus_variability import PruningPlan
        analysis = self.topic_box.get("analysis")
        plan = PruningPlan(
            apply_exact=self.exact_box["checkbox"].isChecked(),
            apply_opener=self.opener_box["checkbox"].isChecked(),
            apply_source_dominance=(
                self.source_box["checkbox"].isChecked()),
            apply_repetitive=(
                self.repetitive_box["checkbox"].isChecked()),
            apply_low_diversity=(
                self.low_div_box["checkbox"].isChecked()),
            apply_near_dup=(
                self.near_dup_box["checkbox"].isChecked()),
            apply_non_target_lang=(
                self.lang_box["checkbox"].isChecked()),
            apply_topic_clustering=(
                analysis is not None
                and analysis.available
                and self.topic_box["checkbox"].isChecked()),
            topic_ids_override=(
                analysis.ids_to_drop
                if (analysis is not None and analysis.available
                    and self.topic_box["checkbox"].isChecked())
                else None),
        )
        if not any([plan.apply_exact, plan.apply_opener,
                    plan.apply_source_dominance,
                    plan.apply_repetitive,
                    plan.apply_low_diversity,
                    plan.apply_near_dup,
                    plan.apply_non_target_lang,
                    plan.apply_topic_clustering]):
            return

        # Best-effort estimate up-front so the user can see what
        # they're about to delete *before* the apply worker
        # finalises the per-category disjoint ID list. Joint
        # apply numbers shrink because of overlap, so we surface
        # the audit's worst-case category counts in the prompt.
        upper = 0
        breakdown_lines = []
        if plan.apply_exact:
            upper += self._report.exact_drops
            breakdown_lines.append(
                f"  • exact: up to {self._report.exact_drops:,}")
        if plan.apply_opener:
            upper += self._report.opener_drops
            breakdown_lines.append(
                f"  • opener: up to {self._report.opener_drops:,}")
        if plan.apply_source_dominance:
            upper += self._report.source_dominance_drops
            breakdown_lines.append(
                f"  • source dominance: up to "
                f"{self._report.source_dominance_drops:,}")
        if plan.apply_repetitive:
            upper += self._report.repetitive_drops
            breakdown_lines.append(
                f"  • repetitive: {self._report.repetitive_drops:,}")
        if plan.apply_low_diversity:
            upper += self._report.low_diversity_drops
            breakdown_lines.append(
                f"  • low diversity: "
                f"{self._report.low_diversity_drops:,}")
        if plan.apply_near_dup:
            upper += self._report.near_dup_drops
            breakdown_lines.append(
                f"  • near-dup: {self._report.near_dup_drops:,}")
        if plan.apply_non_target_lang:
            upper += self._report.non_target_lang_drops
            breakdown_lines.append(
                f"  • non-English: "
                f"{self._report.non_target_lang_drops:,}")
        if plan.apply_topic_clustering and analysis:
            upper += analysis.total_drops
            breakdown_lines.append(
                f"  • topic over-rep: {analysis.total_drops:,}")
        breakdown = "\n".join(breakdown_lines)
        confirm = QMessageBox(self)
        confirm.setIcon(QMessageBox.Icon.Warning)
        confirm.setWindowTitle("Confirm prune")
        confirm.setText(
            f"Drop up to <b>{upper:,}</b> rows? "
            f"(Joint apply de-duplicates across categories so the "
            f"actual count will be ≤ this.)\n\n{breakdown}\n\n"
            f"Backups go to ~/.creativeos/cleanup_backup/. "
            f"Irreversible from inside the app, but you can restore "
            f"from the backup JSONL.")
        confirm.setStandardButtons(
            QMessageBox.StandardButton.Cancel
            | QMessageBox.StandardButton.Yes)
        confirm.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return

        # Pre-compute backup path so we can show it in the failure
        # dialog if the worker dies mid-flight.
        from datetime import datetime as _dt
        backup_dir = Path.home() / ".creativeos" / "cleanup_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = _dt.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"prune-{ts}.jsonl"

        # Disable the dialog buttons + show the bar. The worker
        # emits progress for ``computing IDs to drop`` (15s+),
        # ``writing backup`` (proportional to row count), and
        # ``deleting rows`` (chunked DELETEs).
        self.apply_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.audit_bar.setVisible(True)
        self.audit_bar.setRange(0, 0)
        self.audit_bar.setFormat("starting prune")
        self.status_label.setText("Applying prune…")

        self._apply_worker = _PruneApplyWorker(
            self.db_path, plan, backup_path=backup_path)
        self._apply_worker.progress.connect(self._on_apply_progress)
        self._apply_worker.finished_ok.connect(self._on_apply_done)
        self._apply_worker.failed.connect(self._on_apply_failed)
        self._apply_worker.start()

    def _on_apply_progress(self, current: int, total: int, label: str):
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(current)
            self.audit_bar.setFormat(f"{label} — %p%")
        else:
            self.audit_bar.setRange(0, 0)
            self.audit_bar.setFormat(label)
        self.status_label.setText(f"Prune: <b>{label}</b>")

    def _on_apply_done(self, n_deleted: int, backup_path: str):
        self.audit_bar.setVisible(False)
        if n_deleted == 0:
            QMessageBox.information(
                self, "Nothing to drop",
                "After de-duplicating across categories, no rows "
                "would be removed.")
            self.apply_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)
            return
        QMessageBox.information(
            self, "Prune complete",
            f"Deleted {n_deleted:,} rows. Backup saved to:\n"
            f"{backup_path}")
        self.accept()

    def _on_apply_failed(self, msg: str):
        self.audit_bar.setVisible(False)
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        QMessageBox.warning(
            self, "Prune failed",
            f"Apply failed: {msg}")


# ── Row scrubber dialog ───────────────────────────────────────

class _RowScrubberAuditWorker(QThread):
    """Run the per-row scrub audit off the UI thread.

    Iterates every accepted row applying every issue detector,
    collecting per-issue counts and a few before/after example
    pairs for the dialog. ~12s on 250K rows on a typical SSD.
    """
    finished_ok = pyqtSignal(object)  # ScrubReport
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path):
        super().__init__()
        self.db_path = db_path

    def run(self):
        try:
            from src.data.row_scrubber import audit_scrub_candidates
            db = RephraseDatabase(self.db_path)
            report = audit_scrub_candidates(
                db,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(report)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(str(e))


class _RowScrubberApplyWorker(QThread):
    """Apply approved scrub flags to the DB on a worker thread."""
    # (rows_updated, rows_deleted, backup_path)
    finished_ok = pyqtSignal(int, int, str)
    progress = pyqtSignal(int, int, str)
    failed = pyqtSignal(str)

    def __init__(self, db_path: Path, plan, *,
                 backup_path: Path):
        super().__init__()
        self.db_path = db_path
        self.plan = plan
        self.backup_path = backup_path

    def run(self):
        try:
            from src.data.row_scrubber import apply_scrub
            db = RephraseDatabase(self.db_path)
            stats = apply_scrub(
                db, self.plan,
                backup_path=self.backup_path,
                on_progress=lambda c, t, lbl:
                    self.progress.emit(c, t, lbl))
            self.finished_ok.emit(
                stats["rows_updated"],
                stats["rows_deleted"],
                str(self.backup_path))
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.failed.emit(str(e))


class _RowScrubberDialog(QDialog):
    """Per-row content scrubber.

    Mutates rows in place to remove inline garbage that the model
    would otherwise reproduce: repeated-word runs, mojibake,
    undecoded HTML entities, control characters, weird whitespace.
    Distinct from Clean (which drops whole rows) and Prune for
    variability (which drops redundant rows): these rows stay,
    their content gets fixed.

    Per-issue checkboxes so the user can apply only the fixes
    they trust on this corpus — e.g. fix mojibake but skip
    char-repetition collapse if their corpus is poetry-heavy.
    """

    # (issue_tag, title, description, accent_bg, accent_border,
    #  accent_text)
    _ISSUE_CARDS = [
        ("word_repetition",
         "Repeated words",
         "Collapse 4+ consecutive identical words to one. "
         "Catches \"the the the the\" / \"said said said\" / "
         "tokenizer-spam without affecting legitimate emphasis "
         "(\"no, no, no\" — different words, kept).",
         *TINTS["yellow"]),
        ("char_repetition",
         "Repeated characters",
         "Cap 7+ consecutive identical chars at 3. Preserves "
         "emphasis (\"wow!!!\", \"ohhh\") while killing garbage "
         "(\"aaaaaaaaa\", \"!!!!!!!!!!!!\").",
         *TINTS["pink"]),
        ("html_entity",
         "Undecoded HTML entities",
         "Replace <code>&amp;amp;</code>, <code>&amp;quot;</code>, "
         "<code>&amp;#39;</code> etc. with their actual characters. "
         "These leak in from web-scraped corpora and confuse the "
         "tokenizer.",
         *TINTS["blue"]),
        ("mojibake",
         "Mojibake (encoding artifacts)",
         "Fix UTF-8 bytes round-tripped through Latin-1 — "
         "<code>â€™</code> → <code>’</code>, "
         "<code>Ã©</code> → <code>é</code>. Caused by tools that "
         "guessed the wrong encoding when scraping.",
         *TINTS["orange"]),
        ("control_char",
         "Control characters",
         "Strip non-printable bytes (\\x00–\\x1f and the C1 "
         "control range) except tab / newline / carriage "
         "return. Almost always indicates corruption.",
         *TINTS["red"]),
        ("whitespace",
         "Excess whitespace",
         "Collapse runs of multiple spaces to one, runs of 3+ "
         "blank lines to two, and replace exotic Unicode "
         "whitespace (NBSP, thin space, ideographic space) "
         "with regular space.",
         *TINTS["green"]),
        ("copyright_notice",
         "Copyright / license notices",
         "Strip Project Gutenberg markers, license preambles, "
         "<code>Copyright (c) YYYY</code> lines, "
         "<code>Produced by …</code> attributions, HathiTrust / "
         "Internet Archive provenance, and similar legal / "
         "metadata boilerplate. <b>Rows whose entire content is "
         "a notice will be DELETED</b> — the audit reports the "
         "delete count separately from the update count so you "
         "see exactly what's leaving the DB.",
         *TINTS["indigo"]),
    ]

    def __init__(self, db_path: Path, *, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._report = None
        self._worker = None
        self._apply_worker = None

        self.setWindowTitle("Scrub records (per-row content cleanup)")
        self.setMinimumSize(820, 640)
        self._build_ui()
        scroll_dialog(self, 820, 640)          # fits a small screen (U.3b)
        self._kick_off_audit()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("<b>Scrub records — fix garbage inside rows</b>")
        f = title.font(); f.setPointSize(13); title.setFont(f)
        layout.addWidget(title)

        intro = QLabel(
            "Mutates rows in place — different from <i>Clean</i> "
            "(drops whole rows) and <i>Prune for variability</i> "
            "(drops redundant rows). Each issue category is "
            "approved separately and shown with before/after "
            "examples first.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
        layout.addWidget(intro)

        self.status_label = QLabel("Scanning DB…")
        self.status_label.setStyleSheet(
            f"background:{PALETTE['surface_muted']};border-radius:4px;padding:8px;"
            "font-family:monospace;font-size:11px;")
        layout.addWidget(self.status_label)

        self.audit_bar = QProgressBar()
        self.audit_bar.setRange(0, 1)
        self.audit_bar.setValue(0)
        self.audit_bar.setFormat("%p%")
        self.audit_bar.setVisible(True)
        layout.addWidget(self.audit_bar)

        # Scrollable card list — same pattern as the prune dialog.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("QScrollArea { border: none; }")
        scroll_inner = QWidget()
        cards_layout = QVBoxLayout(scroll_inner)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(8)

        self._issue_boxes: Dict[str, Dict[str, Any]] = {}
        for issue, t, d, bg, br, tx in self._ISSUE_CARDS:
            box = self._build_issue_card(t, d, bg, br, tx)
            self._issue_boxes[issue] = box
            cards_layout.addWidget(box["frame"])
        cards_layout.addStretch()
        scroll.setWidget(scroll_inner)
        layout.addWidget(scroll, 1)

        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet(
            f"padding:8px;background:{PALETTE['surface_soft']};border-radius:4px;"
            f"color:{PALETTE['ink']};")
        layout.addWidget(self.summary_label)

        actions = QHBoxLayout()
        self.cancel_btn = stay_plain(QPushButton("Close"))
        self.cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self.cancel_btn)
        actions.addStretch()
        self.apply_btn = QPushButton("✓ Apply approved fixes")
        make_main(self.apply_btn, pad="6px 14px", bold=True)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply_clicked)
        actions.addWidget(self.apply_btn)
        layout.addLayout(actions)

    def _build_issue_card(self, title: str, desc: str,
                          bg: str, border: str, text: str) -> Dict[str, Any]:
        frame = QGroupBox(title)
        frame.setStyleSheet(
            f"QGroupBox {{ background:{bg}; border:1px solid {border}; "
            f"border-radius:6px; padding-top:18px; margin-top:6px; "
            f"font-weight:bold; color:{word_ink(text, bg)}; }}")
        v = QVBoxLayout(frame)
        desc_lbl = QLabel(desc)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(
            f"color:{word_ink(text, bg)}; font-size:11px; font-weight:normal;")
        v.addWidget(desc_lbl)
        cb = QCheckBox("Apply this fix")
        cb.setEnabled(False)
        cb.toggled.connect(self._update_summary)
        v.addWidget(cb)
        stats_lbl = QLabel("")
        stats_lbl.setWordWrap(True)
        stats_lbl.setStyleSheet(
            f"color:{PALETTE['ink']}; font-size:11px; font-weight:normal;")
        v.addWidget(stats_lbl)
        diffs_lbl = QLabel("")
        diffs_lbl.setWordWrap(True)
        diffs_lbl.setTextFormat(Qt.TextFormat.RichText)
        diffs_lbl.setStyleSheet(
            f"color:{PALETTE['ink']}; font-size:10px; font-weight:normal; "
            "font-family:monospace; padding-top:4px;")
        v.addWidget(diffs_lbl)
        return {"frame": frame, "checkbox": cb,
                "stats": stats_lbl, "diffs": diffs_lbl}

    # ── Audit ─────────────────────────────────────────────

    def _kick_off_audit(self):
        self._worker = _RowScrubberAuditWorker(self.db_path)
        self._worker.progress.connect(self._on_audit_progress)
        self._worker.finished_ok.connect(self._on_audit_done)
        self._worker.failed.connect(self._on_audit_failed)
        self._worker.start()

    def _on_audit_progress(self, current: int, total: int, label: str):
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(current)
            self.audit_bar.setFormat(f"{label} — %p%")
        else:
            self.audit_bar.setRange(0, 0)
            self.audit_bar.setFormat(label)
        self.status_label.setText(f"{label}: {current:,} / {total:,}")

    def _on_audit_done(self, report):
        self._report = report
        self.audit_bar.setVisible(False)
        # Mention emptied-rows count separately when nonzero so
        # users know rows will be deleted, not just updated.
        empty_clause = (
            f" — <b>{report.rows_emptied:,}</b> would empty out "
            f"and be deleted"
            if report.rows_emptied else "")
        self.status_label.setText(
            f"Scanned <b>{report.total_rows:,}</b> rows. "
            f"<b>{report.rows_changed:,}</b> would change "
            f"under at least one fix{empty_clause}.")
        self._render_report(report)
        self.apply_btn.setEnabled(True)
        self._update_summary()

    def _on_audit_failed(self, msg: str):
        self.audit_bar.setVisible(False)
        self.status_label.setText(
            f"<span style='color:{word_ink('error_ink')}'>Audit failed: {msg}</span>")

    def _render_report(self, report):
        for issue, _, _, _, _, _ in self._ISSUE_CARDS:
            box = self._issue_boxes[issue]
            n = report.per_issue_rows.get(issue, 0)
            cb = box["checkbox"]
            if n == 0:
                cb.setEnabled(False)
                box["stats"].setText("No rows would change.")
                box["diffs"].setText("")
                continue
            cb.setEnabled(True)
            cb.setChecked(True)  # default-on; user opts out per category
            # Notice category special-cases its stats line to
            # surface the delete-vs-update split (the audit's
            # ``rows_emptied`` is global, but in practice the only
            # source of empty-after-scrub is the notice category).
            if issue == "copyright_notice" and report.rows_emptied:
                box["stats"].setText(
                    f"<b>{n:,}</b> rows match notice patterns. "
                    f"<b>{report.rows_emptied:,}</b> of them are "
                    f"<i>pure</i> notice and would be DELETED; "
                    f"the rest get the notice excised in place.")
            else:
                box["stats"].setText(
                    f"<b>{n:,}</b> rows would change.")
            examples = report.examples.get(issue, [])
            lines = []
            for ex in examples[:4]:
                # Render before / after pair. Escape HTML so the
                # actual chars in the row don't break our markup.
                def esc(s: str) -> str:
                    return (s.replace("&", "&amp;")
                             .replace("<", "&lt;")
                             .replace(">", "&gt;"))
                before_short = esc(ex.before[:200]).replace(
                    "\n", "↵")
                after_short = esc(ex.after[:200]).replace(
                    "\n", "↵")
                # If the after text is empty, label it so the user
                # sees this row would be deleted rather than just
                # silently rendering an empty "+" line.
                if not ex.after.strip():
                    after_short = "<i>(empty — row would be deleted)</i>"
                lines.append(
                    f"<i>id={ex.row_id}</i><br>"
                    f"&nbsp;&nbsp;<span style='color:{word_ink('error_ink')}'>"
                    f"−</span> {before_short}<br>"
                    f"&nbsp;&nbsp;<span style='color:{word_ink('success_ink')}'>"
                    f"+</span> {after_short}")
            box["diffs"].setText("<br><br>".join(lines))

    # ── Live summary ──────────────────────────────────────

    def _update_summary(self):
        if not self._report:
            return
        approved = []
        # We can't simply sum per-issue counts (rows hit by multiple
        # fixes would be double-counted). Floor: max single-issue
        # count. Ceiling: sum. Show both as a range.
        per_issue = self._report.per_issue_rows
        approved_counts = []
        for issue, t, _, _, _, _ in self._ISSUE_CARDS:
            cb = self._issue_boxes[issue]["checkbox"]
            if cb.isChecked():
                approved.append(t.lower())
                approved_counts.append(per_issue.get(issue, 0))
        if not approved:
            self.summary_label.setText(
                "<i>Nothing approved yet — pick at least one "
                "fix above to enable Apply.</i>")
            self.apply_btn.setEnabled(False)
            return
        floor = max(approved_counts) if approved_counts else 0
        ceiling = sum(approved_counts)
        self.summary_label.setText(
            f"Approved: <b>{', '.join(approved)}</b>.<br>"
            f"Will mutate between <b>{floor:,}</b> and "
            f"<b>{ceiling:,}</b> rows (rows hit by multiple "
            f"fixes count once in the actual update).")
        self.apply_btn.setEnabled(True)

    # ── Apply ─────────────────────────────────────────────

    def _on_apply_clicked(self):
        from src.data.row_scrubber import ScrubPlan
        plan = ScrubPlan(
            fix_word_rep=self._issue_boxes["word_repetition"]
                ["checkbox"].isChecked(),
            fix_char_rep=self._issue_boxes["char_repetition"]
                ["checkbox"].isChecked(),
            fix_html_ent=self._issue_boxes["html_entity"]
                ["checkbox"].isChecked(),
            fix_mojibake=self._issue_boxes["mojibake"]
                ["checkbox"].isChecked(),
            fix_ctrl=self._issue_boxes["control_char"]
                ["checkbox"].isChecked(),
            fix_whitespace=self._issue_boxes["whitespace"]
                ["checkbox"].isChecked(),
            fix_notices=self._issue_boxes["copyright_notice"]
                ["checkbox"].isChecked(),
        )
        if not plan.has_any:
            return

        # Confirm before mutation.
        per_issue = self._report.per_issue_rows
        approved_lines = []
        for issue, t, _, _, _, _ in self._ISSUE_CARDS:
            cb = self._issue_boxes[issue]["checkbox"]
            if cb.isChecked():
                approved_lines.append(
                    f"  • {t}: up to {per_issue.get(issue, 0):,} rows")
        # Add a delete-warning when notices are approved AND the
        # audit found any rows that would empty out completely.
        delete_warning = ""
        if (plan.fix_notices and self._report.rows_emptied > 0):
            delete_warning = (
                f"\n\nIMPORTANT: <b>{self._report.rows_emptied:,}"
                f"</b> rows are pure notice content and will be "
                f"DELETED (not just updated) because nothing "
                f"trainable remains after stripping. Backups "
                f"include their full original payload.")
        confirm = QMessageBox(self)
        confirm.setIcon(QMessageBox.Icon.Warning)
        confirm.setWindowTitle("Confirm scrub")
        confirm.setTextFormat(Qt.TextFormat.RichText)
        confirm.setText(
            f"Apply approved fixes to every matching row?\n\n"
            + "\n".join(approved_lines)
            + delete_warning
            + "\n\nBackups (with original output_text per "
            "modified row) go to "
            "~/.creativeos/cleanup_backup/. Mutation is "
            "irreversible from inside the app, but you can "
            "restore from the backup JSONL.")
        confirm.setStandardButtons(
            QMessageBox.StandardButton.Cancel
            | QMessageBox.StandardButton.Yes)
        confirm.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return

        from datetime import datetime as _dt
        backup_dir = Path.home() / ".creativeos" / "cleanup_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = _dt.now().strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"scrub-{ts}.jsonl"

        self.apply_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.audit_bar.setVisible(True)
        self.audit_bar.setRange(0, 0)
        self.audit_bar.setFormat("starting scrub")
        self.status_label.setText("Applying scrub…")

        self._apply_worker = _RowScrubberApplyWorker(
            self.db_path, plan, backup_path=backup_path)
        self._apply_worker.progress.connect(self._on_apply_progress)
        self._apply_worker.finished_ok.connect(self._on_apply_done)
        self._apply_worker.failed.connect(self._on_apply_failed)
        self._apply_worker.start()

    def _on_apply_progress(self, current: int, total: int, label: str):
        if total > 0:
            self.audit_bar.setRange(0, total)
            self.audit_bar.setValue(current)
            self.audit_bar.setFormat(f"{label} — %p%")
        else:
            self.audit_bar.setRange(0, 0)
            self.audit_bar.setFormat(label)
        self.status_label.setText(f"Scrub: <b>{label}</b>")

    def _on_apply_done(self, n_updated: int, n_deleted: int,
                       backup_path: str):
        self.audit_bar.setVisible(False)
        total = n_updated + n_deleted
        if total == 0:
            QMessageBox.information(
                self, "Nothing to scrub",
                "No rows changed under the approved fixes.")
            self.apply_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)
            return
        QMessageBox.information(
            self, "Scrub complete",
            f"Updated {n_updated:,} rows · "
            f"deleted {n_deleted:,} rows.\n"
            f"Backup saved to:\n{backup_path}")
        self.accept()

    def _on_apply_failed(self, msg: str):
        self.audit_bar.setVisible(False)
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        QMessageBox.warning(
            self, "Scrub failed",
            f"Apply failed: {msg}")


# ── Corpus browser dialog ─────────────────────────────────────

class _CorpusBrowserDialog(QDialog):
    """Search + browse rows in the training DB.

    Until this dialog existed, users could only see aggregate counts
    or a 5-row sample from the quality check. With ~377K rows in a
    real DB, that's not enough to answer "is *Frankenstein* actually
    in there?" or "what does my Aubrigale character data look like?".

    The dialog is a thin wrapper over ``RephraseDatabase.search_rows``:
    a search box, source/genre/corpus filters, a paged table of
    matches, and a detail panel showing the full source/output of
    the selected row. Results page in 200 at a time so a query that
    matches 12,000 rows doesn't blow up the UI.
    """

    PAGE_SIZE = 200

    def __init__(self, db_path: Path, *,
                 initial_query: str = "",
                 initial_corpus_id: str = "",
                 parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._offset = 0
        self._total_matches = 0
        self._rows: List[Dict[str, Any]] = []

        self.setWindowTitle("Browse training DB")
        self.setMinimumSize(1000, 640)
        self._build_ui()
        if initial_query:
            self.query_edit.setText(initial_query)
        if initial_corpus_id:
            # Set the corpus filter combo to a matching entry if it
            # exists in the populated list; otherwise type into the
            # query box. The combo is editable so a free-text fallback
            # always works.
            idx = self.corpus_combo.findData(initial_corpus_id)
            if idx >= 0:
                self.corpus_combo.setCurrentIndex(idx)
        self._refresh()

    # ── UI ────────────────────────────────────────────────

    def _build_ui(self):
        outer = QVBoxLayout(self)

        # Title + intro
        outer.addWidget(QLabel(
            "<b>Browse training DB</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "— search by title, free text, or filter by source / "
            "genre / corpus.</span>"))

        # Search row
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Search:"))
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText(
            "type a title, character name, phrase… "
            "matches source / output / corpus tag")
        self.query_edit.returnPressed.connect(self._on_query_changed)
        search_row.addWidget(self.query_edit, 1)
        self.search_btn = QPushButton("🔎 Search")
        self.search_btn.clicked.connect(self._on_query_changed)
        search_row.addWidget(self.search_btn)
        outer.addLayout(search_row)

        # Filter row
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Source:"))
        self.source_combo = QComboBox()
        self.source_combo.addItem("All", "")
        for st in ("corpus", "rephrase", "chat_writing", "chat_general",
                   "agent", "worldbuilding", "character", "plot",
                   "long_form", "draft_revision"):         # A.26: drafts kept from the chat
            self.source_combo.addItem(st, st)
        self.source_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_row.addWidget(self.source_combo)

        filter_row.addWidget(QLabel("Genre:"))
        self.genre_edit = QLineEdit()
        self.genre_edit.setPlaceholderText("any")
        self.genre_edit.setMaximumWidth(120)
        self.genre_edit.editingFinished.connect(self._on_filter_changed)
        filter_row.addWidget(self.genre_edit)

        filter_row.addWidget(QLabel("Corpus:"))
        self.corpus_combo = QComboBox()
        self.corpus_combo.setEditable(False)
        self.corpus_combo.setMinimumWidth(280)
        self.corpus_combo.addItem("All", "")
        # Populate from list_corpus_collections so the user picks
        # from real ingested corpora rather than typing IDs by hand.
        try:
            db = RephraseDatabase(self.db_path)
            for c in db.list_corpus_collections():
                # Only catalog-style entries have a corpus_id we can
                # filter on directly. Project / upload entries get
                # a label-only display item that we'll handle by
                # forwarding to the query box instead.
                if c["kind"] == "catalog":
                    cid = c["key"].split(":", 1)[1]
                    self.corpus_combo.addItem(
                        f"{cid} ({c['row_count']:,} rows)", cid)
        except Exception:
            pass
        self.corpus_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_row.addWidget(self.corpus_combo)

        filter_row.addStretch()
        outer.addLayout(filter_row)

        # Status / paging row
        status_row = QHBoxLayout()
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color:{PALETTE['ink']};font-size:12px;")
        status_row.addWidget(self.status_label, 1)

        self.prev_btn = QPushButton("◀ Prev")
        self.prev_btn.clicked.connect(self._on_prev)
        status_row.addWidget(self.prev_btn)
        self.next_btn = QPushButton("Next ▶")
        self.next_btn.clicked.connect(self._on_next)
        status_row.addWidget(self.next_btn)
        outer.addLayout(status_row)

        # Splitter: results table on top, detail panel on bottom.
        # The user picks a row, the panel shows full source/output.
        splitter = QSplitter()
        splitter.setOrientation(Qt.Orientation.Vertical)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["id", "type", "source / title", "output (preview)",
             "genre", "rating"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setColumnWidth(0, 60)
        self.table.setColumnWidth(1, 90)
        self.table.setColumnWidth(2, 320)
        self.table.setColumnWidth(3, 380)
        self.table.setColumnWidth(4, 110)
        self.table.setColumnWidth(5, 70)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        splitter.addWidget(self.table)

        # Detail panel
        detail_wrap = QWidget()
        detail_layout = QVBoxLayout(detail_wrap)
        detail_layout.setContentsMargins(0, 4, 0, 0)
        detail_layout.addWidget(QLabel(
            "<b>Selected row</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "— full source (prompt) + output (completion)"
            "</span>"))
        self.detail_meta = QLabel("Pick a row to see its full text.")
        self.detail_meta.setStyleSheet(f"color:{PALETTE['ink_soft']};font-size:11px;")
        detail_layout.addWidget(self.detail_meta)
        self.detail_text = QPlainTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setStyleSheet(
            "font-family: monospace; font-size: 11px; "
            f"background-color: {PALETTE['ink']}; color: {PALETTE['border_strong']};")
        detail_layout.addWidget(self.detail_text)
        splitter.addWidget(detail_wrap)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        outer.addWidget(splitter, 1)

        # Footer
        btn_row = QHBoxLayout()
        # Drop-matching action — respects the *current filter set*
        # (source / genre / corpus / query). Lets users sweep an
        # entire category without leaving the dialog: e.g. filter to
        # source=rephrase + genre=horror and drop just those rows.
        # Confirmed once via QMessageBox; deletion goes through the
        # same chunked helper the audit uses.
        self.drop_matching_btn = QPushButton(
            "🗑 Drop matching rows…")
        make_remove(self.drop_matching_btn, bold=True)
        self.drop_matching_btn.setToolTip(
            "Delete every row matching the current filter "
            "(source / genre / corpus / query). Only the matching "
            "rows are affected; nothing else in the DB is touched. "
            "Use this to scope-drop a corpus task — e.g. filter to "
            "source=rephrase + genre=horror and drop just those.")
        self.drop_matching_btn.clicked.connect(self._on_drop_matching)
        btn_row.addWidget(self.drop_matching_btn)
        btn_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        outer.addLayout(btn_row)
        from src.ui import voice_groups_view   # V.5: Source ▸ rated rewrites, by voice
        voice_groups_view.attach(self)

    # ── Drop matching rows ────────────────────────────────

    def _filter_summary(self) -> str:
        """Render the active filter as a human-readable string for
        the confirmation dialog."""
        f = self._filters()
        parts = []
        if f["query"]:
            parts.append(f"query=\"{f['query']}\"")
        if f["source_types"]:
            parts.append(f"source={','.join(f['source_types'])}")
        if f["genre"]:
            parts.append(f"genre={f['genre']}")
        if f["corpus_id"]:
            parts.append(f"corpus_id={f['corpus_id']}")
        return ", ".join(parts) if parts else "(no filters — ALL rows)"

    def _on_drop_matching(self):
        """Compute matching ids, confirm with the user, delete."""
        f = self._filters()
        try:
            db = RephraseDatabase(self.db_path)
            ids = db.search_row_ids(
                query=f["query"],
                source_types=f["source_types"],
                genre=f["genre"],
                corpus_id=f["corpus_id"],
                only_accepted=True)
        except Exception as e:
            QMessageBox.warning(self, "Search failed", str(e))
            return
        if not ids:
            QMessageBox.information(
                self, "Nothing to drop",
                f"No rows match the current filter.\n\n"
                f"Filter: {self._filter_summary()}")
            return
        # Refuse to delete with no filter set — too dangerous
        # ("drop ALL rows" should not be a one-button gesture).
        if (not f["query"] and not f["source_types"]
                and not f["genre"] and not f["corpus_id"]):
            QMessageBox.warning(
                self, "Set a filter first",
                f"Refusing to drop {len(ids):,} row(s) with no "
                f"filter set — that's the whole DB. Apply at least "
                f"one filter (source / genre / corpus / query) "
                f"before clicking Drop.")
            return
        confirm = QMessageBox.question(
            self, "Drop matching rows?",
            f"Delete <b>{len(ids):,}</b> row(s) from the training "
            f"DB?\n\n"
            f"Filter: <code>{self._filter_summary()}</code>\n\n"
            f"This is destructive — there is no built-in undo "
            f"(though existing JSONL exports are unaffected).",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            from src.data.genre_scope_apply import apply_drops
            n = apply_drops(db, ids)
        except Exception as e:
            QMessageBox.warning(self, "Delete failed", str(e))
            return
        QMessageBox.information(
            self, "Rows dropped",
            f"Deleted {n:,} row(s).")
        # Refresh the table so the user sees the post-delete state.
        self._offset = 0
        self._refresh()

    # ── Search / paging ───────────────────────────────────

    def _filters(self) -> Dict[str, Any]:
        sources = []
        st = self.source_combo.currentData()
        if st:
            sources = [st]
        return {
            "query": self.query_edit.text().strip(),
            "source_types": sources or None,
            "genre": self.genre_edit.text().strip(),
            "corpus_id": self.corpus_combo.currentData() or "",
        }

    def _refresh(self):
        from PyQt6.QtWidgets import QApplication
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            db = RephraseDatabase(self.db_path)
            f = self._filters()
            self._total_matches = db.count_search_rows(**f)
            self._rows = db.search_rows(
                **f, limit=self.PAGE_SIZE, offset=self._offset)
            self._render_rows()
            self._render_status()
        except Exception as e:
            self.status_label.setText(
                f"<span style='color:{word_ink('error_ink')};'>Search failed: "
                f"{e}</span>")
        finally:
            QApplication.restoreOverrideCursor()

    def _render_rows(self):
        self.table.setRowCount(len(self._rows))
        for i, row in enumerate(self._rows):
            src = row.get("source_text", "") or ""
            out = row.get("output_text", "") or ""
            # Pull title from notes if present so the most useful
            # column shows the actual book / corpus name rather
            # than the (often short, truncated) source_text.
            title = self._extract_title(row.get("notes", "") or "")
            display_src = title or src
            self.table.setItem(i, 0, QTableWidgetItem(str(row.get("id", ""))))
            self.table.setItem(i, 1, QTableWidgetItem(
                row.get("source_type", "") or ""))
            self.table.setItem(i, 2, QTableWidgetItem(display_src[:200]))
            self.table.setItem(i, 3, QTableWidgetItem(out[:300]))
            self.table.setItem(i, 4, QTableWidgetItem(
                (row.get("genre", "") or "")[:60]))
            self.table.setItem(i, 5, QTableWidgetItem(
                row.get("rating", "") or ""))
        if self._rows:
            self.table.selectRow(0)
        else:
            self.detail_text.clear()
            self.detail_meta.setText(
                "No rows match these filters. "
                "Try broadening the search.")

    def _render_status(self):
        end = min(self._offset + len(self._rows), self._total_matches)
        if self._total_matches == 0:
            text = "No matches."
        else:
            text = (f"Showing rows <b>{self._offset + 1:,}–"
                    f"{end:,}</b> of <b>{self._total_matches:,}</b> "
                    f"matches.")
        self.status_label.setText(text)
        self.prev_btn.setEnabled(self._offset > 0)
        self.next_btn.setEnabled(end < self._total_matches)

    def _on_query_changed(self):
        self._offset = 0
        self._refresh()

    def _on_filter_changed(self):
        self._offset = 0
        self._refresh()

    def _on_prev(self):
        self._offset = max(0, self._offset - self.PAGE_SIZE)
        self._refresh()

    def _on_next(self):
        if self._offset + self.PAGE_SIZE < self._total_matches:
            self._offset += self.PAGE_SIZE
            self._refresh()

    def _on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        i = rows[0].row()
        if i < 0 or i >= len(self._rows):
            return
        row = self._rows[i]
        notes = row.get("notes", "") or ""
        title = self._extract_title(notes)
        meta_parts = [
            f"id={row.get('id', '')}",
            f"type={row.get('source_type', '')}",
        ]
        if title:
            meta_parts.append(f"title={title}")
        if row.get("genre"):
            meta_parts.append(f"genre={row['genre']}")
        if row.get("voice"):
            meta_parts.append(f"voice={row['voice']}")
        if row.get("character_name"):
            meta_parts.append(f"character={row['character_name']}")
        if row.get("rating"):
            meta_parts.append(f"rating={row['rating']}")
        self.detail_meta.setText(" · ".join(meta_parts))
        src = row.get("source_text", "") or ""
        out = row.get("output_text", "") or ""
        self.detail_text.setPlainText(
            f"── PROMPT (source_text) ───────────\n{src}\n\n"
            f"── COMPLETION (output_text) ──────\n{out}\n\n"
            f"── NOTES ──────────────────────────\n{notes}")

    @staticmethod
    def _extract_title(notes: str) -> str:
        """Pull ``corpus_title=...`` value out of a row's notes."""
        import re
        m = re.search(r'corpus_title=(.+?)(?=\s+\w+=|$)',
                      notes, flags=re.DOTALL)
        if m:
            return m.group(1).strip()
        return ""


# ── Per-corpus filter dialog ───────────────────────────────────

class _CorpusFilterDialog(QDialog):
    """Pick which ingested corpus collections feed the next training run.

    Defaults to all-checked. The TrainingToolWindow stores the resulting
    selection on its instance and threads it through ``export_jsonl``
    via the ``corpus_collection_keys`` parameter.
    """

    def __init__(self, db_path: Path, current_selection=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choose corpora for this export")
        self.setMinimumSize(640, 480)
        self._db_path = db_path

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Tick the corpora you want to feed the trainer. Catalog "
            "downloads, your local uploads, and project imports each "
            "show up as a separate collection — you can include some "
            "and exclude others without re-ingesting anything.<br><br>"
            "Default: all collections checked, which matches the "
            "previous behavior of \"every corpus row goes in.\"")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 4px;")
        layout.addWidget(intro)

        # Build the checklist
        from src.data.rephrase_database import RephraseDatabase
        db = RephraseDatabase(db_path)
        self._collections = db.list_corpus_collections()

        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(280)
        layout.addWidget(self.list_widget, 1)
        for c in self._collections:
            kind_emoji = {"catalog": "📚", "upload": "📁",
                          "project": "📖", "unknown": "•"}.get(c["kind"], "•")
            label = (f"{kind_emoji} {c['label']}  "
                     f"({c['row_count']:,} rows)")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, c["key"])
            item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                          | Qt.ItemFlag.ItemIsEnabled
                          | Qt.ItemFlag.ItemIsSelectable)
            # Default-checked unless an explicit current selection
            # excludes this key.
            if current_selection is None or c["key"] in current_selection:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            self.list_widget.addItem(item)

        if not self._collections:
            empty = QListWidgetItem(
                "(no corpus rows yet — upload writing, import a "
                "project, or download from the corpus library first)")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(empty)

        # Quick actions
        btn_row = QHBoxLayout()
        all_btn = QPushButton("Select all")
        all_btn.clicked.connect(lambda: self._set_all(True))
        btn_row.addWidget(all_btn)
        none_btn = QPushButton("Select none")
        none_btn.clicked.connect(lambda: self._set_all(False))
        btn_row.addWidget(none_btn)
        catalog_btn = QPushButton("Catalog only")
        catalog_btn.clicked.connect(self._select_catalog_only)
        btn_row.addWidget(catalog_btn)
        my_btn = QPushButton("My writing only")
        my_btn.clicked.connect(self._select_my_writing)
        btn_row.addWidget(my_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        layout.addWidget(bb)

    def _set_all(self, checked: bool) -> None:
        state = (Qt.CheckState.Checked if checked
                 else Qt.CheckState.Unchecked)
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(state)

    def _select_catalog_only(self) -> None:
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if not (item.flags() & Qt.ItemFlag.ItemIsUserCheckable):
                continue
            key = item.data(Qt.ItemDataRole.UserRole) or ""
            item.setCheckState(
                Qt.CheckState.Checked if key.startswith("catalog:")
                else Qt.CheckState.Unchecked)

    def _select_my_writing(self) -> None:
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if not (item.flags() & Qt.ItemFlag.ItemIsUserCheckable):
                continue
            key = item.data(Qt.ItemDataRole.UserRole) or ""
            item.setCheckState(
                Qt.CheckState.Checked
                if key.startswith("upload:") or key.startswith("project:")
                else Qt.CheckState.Unchecked)

    def selected_keys(self):
        """Return the list of currently-checked collection keys.

        Returns ``None`` when every collection is checked — the caller
        treats that as "no filter, include everything," which matches
        the default-all-checked semantics.
        """
        all_keys = [c["key"] for c in self._collections]
        checked = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if (item.flags() & Qt.ItemFlag.ItemIsUserCheckable
                    and item.checkState() == Qt.CheckState.Checked):
                key = item.data(Qt.ItemDataRole.UserRole)
                if key:
                    checked.append(key)
        # Treat all-checked as "no filter" so a fresh DB import flowing
        # in later doesn't get silently excluded.
        if set(checked) == set(all_keys):
            return None
        return checked


# ── Upload corpus (single file, multi-file, or zip) ────────────

class _UploadCorpusDialog(QDialog):
    """Unified upload flow for local writing corpora.

    Accepts: single text/markdown files, multiple text files, or a
    .zip archive containing texts at any depth. Tags every ingested
    row with shared metadata: voice, genre(s), purpose, free-text
    description, and a collection title.

    Purpose maps to the *source_type* the rows are stored under, so
    the trainer's prompt template treats them appropriately:

        voice/style   → SOURCE_CORPUS         (continue-passage task)
        character     → SOURCE_CHARACTER      (profile generation task)
        worldbuilding → SOURCE_WORLDBUILDING  (typed element generation)
        plot          → SOURCE_PLOT           (outline generation)

    A "western literature through the 20th century" zip with purpose
    = voice/style, genre = literary, would land as corpus rows that
    the genre filter routes to literary fine-tunes — and the per-
    corpus filter offers as a single deletable collection.
    """

    PURPOSE_OPTIONS = [
        ("Voice / style imitation",  "voice",          SOURCE_CORPUS),
        ("Character generation",     "character",      SOURCE_CHARACTER),
        ("Worldbuilding / lore",     "worldbuilding",  SOURCE_WORLDBUILDING),
        ("Plot / outline reference", "plot",           SOURCE_PLOT),
    ]

    def __init__(self, db_path: Path, *,
                 seeded_voice: str = "",
                 seeded_genre: str = "",
                 parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setWindowTitle("Upload corpus")
        self.setMinimumSize(640, 560)
        self._picked_paths: List[Path] = []
        self._init_ui(seeded_voice, seeded_genre)
        scroll_dialog(self, 640, 560)          # fits a small screen (U.3b)

    def _init_ui(self, seeded_voice: str, seeded_genre: str) -> None:
        layout = QVBoxLayout(self)

        intro = QLabel(
            "Upload writing samples — single files, a folder of files, "
            "or a <b>.zip archive</b> containing texts. The dialog tags "
            "every row with the metadata below so the trainer routes "
            "them correctly: genre filter, source-type prompts, and "
            "the per-corpus filter all read these tags.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        # ── File picker ──
        pick_row = QHBoxLayout()
        self.pick_btn = QPushButton("📄 Pick text/markdown file(s)…")
        self.pick_btn.clicked.connect(self._pick_files)
        pick_row.addWidget(self.pick_btn)
        self.pick_zip_btn = QPushButton("🗜 Pick a .zip archive…")
        self.pick_zip_btn.clicked.connect(self._pick_zip)
        pick_row.addWidget(self.pick_zip_btn)
        pick_row.addStretch()
        layout.addLayout(pick_row)

        self.picked_label = QLabel("(no files picked yet)")
        self.picked_label.setWordWrap(True)
        self.picked_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['surface_soft']}; "
            "border-radius: 4px; font-size: 11px;")
        layout.addWidget(self.picked_label)

        # ── Metadata form ──
        form = QFormLayout()

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText(
            "auto-derived from file/zip name; editable")
        form.addRow("Collection title:", self.title_edit)

        self.voice_edit = QLineEdit(seeded_voice)
        self.voice_edit.setPlaceholderText(
            "e.g. \"my-voice\", \"jane-austen\", or your pen name")
        form.addRow("Voice tag:", self.voice_edit)

        # Genre multi-select (matches the Step 1 + project-import dialog
        # so the user has a consistent set to pick from)
        from src.data import genres as _genres
        genre_widget = QWidget()
        genre_layout = QHBoxLayout(genre_widget)
        genre_layout.setContentsMargins(0, 0, 0, 0)
        genre_layout.setSpacing(4)
        col_a = QVBoxLayout(); col_b = QVBoxLayout()
        self._genre_checkboxes: dict = {}
        for i, key in enumerate(_genres.all_keys()):
            cb = QCheckBox(_genres.display_name(key))
            self._genre_checkboxes[key] = cb
            (col_a if i % 2 == 0 else col_b).addWidget(cb)
            # Pre-tick anything matching the seeded genre via fuzzy match
            if seeded_genre:
                if key in _genres.match_genres(seeded_genre):
                    cb.setChecked(True)
        col_a.addStretch(); col_b.addStretch()
        genre_layout.addLayout(col_a)
        genre_layout.addLayout(col_b)
        genre_layout.addStretch()
        form.addRow("Genres:", genre_widget)

        # Purpose: how this corpus should be used at training time.
        self.purpose_combo = QComboBox()
        for label, _key, _src in self.PURPOSE_OPTIONS:
            self.purpose_combo.addItem(label)
        form.addRow("Purpose:", self.purpose_combo)

        # Description — free-text. Goes into row notes for traceability.
        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        self.description_edit.setPlaceholderText(
            "Optional: notes about the corpus, its source, time period, "
            "or how you want it used. Stored alongside each row.")
        form.addRow("Description:", self.description_edit)

        layout.addLayout(form)

        # Status / log
        self.log_label = QLabel("")
        self.log_label.setWordWrap(True)
        self.log_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['success_tint']}; "
            f"border-radius: 4px; color: {word_ink('success_ink')}; font-size: 11px;")
        self.log_label.setVisible(False)
        layout.addWidget(self.log_label)

        # Action buttons
        bb = QHBoxLayout()
        bb.addStretch()
        self.ingest_btn = QPushButton("📥 Ingest into training DB")
        make_main(self.ingest_btn, pad="6px 16px", bold=True)
        self.ingest_btn.setEnabled(False)
        self.ingest_btn.clicked.connect(self._do_ingest)
        bb.addWidget(self.ingest_btn)
        close_btn = stay_plain(QPushButton("Close"))
        close_btn.clicked.connect(self.accept)
        bb.addWidget(close_btn)
        layout.addLayout(bb)

    # ── File picking ──

    def _pick_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Pick writing samples", str(Path.home()),
            "Text and Markdown (*.txt *.md);;All Files (*)")
        if not paths:
            return
        self._picked_paths = [Path(p) for p in paths]
        # Auto-derive title from first file
        if not self.title_edit.text().strip():
            self.title_edit.setText(self._picked_paths[0].stem)
        self._update_picked_label()

    def _pick_zip(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Pick a corpus zip", str(Path.home()),
            "Zip archives (*.zip);;All Files (*)")
        if not path:
            return
        self._picked_paths = [Path(path)]
        if not self.title_edit.text().strip():
            self.title_edit.setText(Path(path).stem)
        self._update_picked_label()

    def _update_picked_label(self) -> None:
        if not self._picked_paths:
            self.picked_label.setText("(no files picked yet)")
            self.ingest_btn.setEnabled(False)
            return
        if len(self._picked_paths) == 1 and \
                self._picked_paths[0].suffix.lower() == ".zip":
            p = self._picked_paths[0]
            try:
                size_mb = p.stat().st_size / (1024 * 1024)
            except Exception:
                size_mb = 0.0
            self.picked_label.setText(
                f"📦 <b>{p.name}</b> ({size_mb:.1f}MB) — texts inside "
                f"will be extracted and ingested.")
        else:
            n = len(self._picked_paths)
            sample = ", ".join(p.name for p in self._picked_paths[:3])
            more = f" + {n - 3} more" if n > 3 else ""
            self.picked_label.setText(
                f"📄 <b>{n}</b> file(s) picked: {sample}{more}")
        self.ingest_btn.setEnabled(True)

    # ── Ingest ──

    def _selected_genres(self) -> List[str]:
        return [k for k, cb in self._genre_checkboxes.items()
                if cb.isChecked()]

    def _selected_purpose(self) -> tuple:
        """Return ``(label, key, source_type)`` for the picked purpose."""
        idx = self.purpose_combo.currentIndex()
        return self.PURPOSE_OPTIONS[idx if idx >= 0 else 0]

    def _do_ingest(self) -> None:
        if not self._picked_paths:
            return

        title = (self.title_edit.text().strip()
                 or self._picked_paths[0].stem)
        voice = self.voice_edit.text().strip()
        genres = self._selected_genres()
        genre_str = ",".join(genres)
        purpose_label, purpose_key, source_type = self._selected_purpose()
        description = self.description_edit.toPlainText().strip()

        # Build the notes prefix the per-corpus filter will use to
        # group all of this upload's rows under one collection.
        notes_parts = [f"corpus_title={title}",
                       f"purpose={purpose_key}"]
        if description:
            # Strip newlines so the parser can read the kv pairs
            # cleanly. The parser's regex stops at the next ``key=``
            # boundary, so multi-word descriptions are safe.
            clean_desc = " ".join(description.split())
            notes_parts.append(f"description={clean_desc}")
        notes_template = " ".join(notes_parts)

        db = RephraseDatabase(self.db_path)
        total_rows = 0
        files_processed = 0
        errors = []

        # Expand zip if needed
        text_blobs = []  # list of (filename_label, text)
        for p in self._picked_paths:
            if p.suffix.lower() == ".zip":
                blobs, file_errs = self._read_zip(p)
                text_blobs.extend(blobs)
                errors.extend(file_errs)
            else:
                try:
                    text = p.read_text(encoding="utf-8", errors="replace")
                    text_blobs.append((p.stem, text))
                except Exception as e:
                    errors.append(f"{p.name}: {e}")

        # Ingest each blob via the same passage-splitter the project-
        # import dialog uses. EVERY row uses the SAME ``title`` (the
        # collection title) so all rows from this upload group under
        # one collection key in the per-corpus filter — the user
        # thinks of "this zip" as one logical corpus, not N tiny ones.
        # Per-file labels travel in the row notes for traceability
        # but don't fragment the collection.
        for filename_label, text in text_blobs:
            if not text or len(text) < 80:
                continue
            n = self._ingest_text_for_purpose(
                db, text,
                title=title,
                voice=voice, genre=genre_str,
                source_type=source_type,
                notes=f"{notes_template} file={filename_label}")
            total_rows += n
            files_processed += 1

        # Surface results
        msg_parts = [
            f"<b>✓ Ingested</b> {total_rows} training row(s) from "
            f"{files_processed} file(s)."]
        msg_parts.append(
            f"Tagged: voice=<code>{voice or '(none)'}</code>, "
            f"genre=<code>{genre_str or '(none)'}</code>, "
            f"purpose=<code>{purpose_key}</code>, "
            f"source_type=<code>{source_type}</code>.")
        if description:
            msg_parts.append(
                f"Description: <i>\"{description[:120]}"
                f"{'…' if len(description) > 120 else ''}\"</i>")
        if errors:
            msg_parts.append(
                f"<span style='color:{word_ink('error_ink')};'>"
                f"{len(errors)} read error(s):</span> "
                f"{'; '.join(errors[:3])}"
                f"{'…' if len(errors) > 3 else ''}")
        self.log_label.setText("<br>".join(msg_parts))
        self.log_label.setVisible(True)

    @staticmethod
    def _read_zip(zip_path: Path) -> tuple:
        """Stream text files out of a zip archive.

        Returns ``(list_of_(label, text), list_of_errors)``. Skips
        binaries, hidden files, OS metadata files (``__MACOSX/``,
        ``.DS_Store``), and anything that fails UTF-8 / latin-1
        decoding cleanly. Recursive — files at any depth are picked up.
        """
        import zipfile
        out, errors = [], []
        # File extensions we'll attempt to decode as text
        TEXT_EXTS = {".txt", ".md", ".markdown", ".text", ".rtf",
                     ".tex", ".log"}
        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    name = info.filename
                    if info.is_dir():
                        continue
                    # Skip OS metadata + hidden files
                    if (name.startswith("__MACOSX/")
                            or name.endswith("/.DS_Store")
                            or "/." in name
                            or name.startswith(".")):
                        continue
                    p = Path(name)
                    if p.suffix.lower() not in TEXT_EXTS:
                        continue
                    try:
                        raw = zf.read(info)
                    except Exception as e:
                        errors.append(f"{name}: read failed: {e}")
                        continue
                    text = None
                    for enc in ("utf-8", "latin-1", "utf-16"):
                        try:
                            text = raw.decode(enc)
                            break
                        except Exception:
                            continue
                    if text is None:
                        errors.append(f"{name}: not decodable text")
                        continue
                    out.append((p.stem, text))
        except zipfile.BadZipFile as e:
            errors.append(f"{zip_path.name}: not a valid zip: {e}")
        except Exception as e:
            errors.append(f"{zip_path.name}: {e}")
        return out, errors

    @staticmethod
    def _ingest_text_for_purpose(db: RephraseDatabase, text: str, *,
                                 title: str,
                                 voice: str = "",
                                 genre: str = "",
                                 source_type: str = SOURCE_CORPUS,
                                 notes: str = "") -> int:
        """Split text into passages and log under the right source_type.

        Runs every paragraph through the shared text_cleaner before
        logging. The cleaner is conservative: it preserves real prose
        while dropping obvious junk (boilerplate, tool-call JSON,
        page numbers, section headings, refusal templates). Format
        hint is "plain" since uploaded text is user-authored.
        """
        import re
        from src.data.text_cleaner import clean_passages
        from src.data.corpus_downloader import _split_paragraph_for_training
        paragraphs = [p.strip()
                      for p in re.split(r'\n\s*\n+', text)
                      if p.strip()]
        prose_paragraphs = [p for p in paragraphs
                            if p.lstrip()[:1] not in '#-*•>']
        cleaned, _stats = clean_passages(
            prose_paragraphs, format_hint="plain")
        n = 0
        for para in cleaned:
            opener, rest = _split_paragraph_for_training(para)
            if opener is None:
                continue
            # Route by purpose to the right log_* helper so the
            # source_type column gets the right value AND the
            # downstream _format_row produces the right prompt
            # template. Notes carry the title so the per-corpus
            # filter can group them into one collection.
            kw = dict(prompt=opener, completion=rest,
                      voice=voice, genre=genre, notes=notes)
            if source_type == SOURCE_CORPUS:
                db.log_corpus_pair(title=title, **kw)
            elif source_type == SOURCE_CHARACTER:
                db.log_character(character_name=title, **kw)
            elif source_type == SOURCE_WORLDBUILDING:
                db.log_worldbuilding(element_type="passage", **kw)
            elif source_type == SOURCE_PLOT:
                db.log_plot(**kw)
            else:
                db.log_corpus_pair(title=title, **kw)
            n += 1
        return n


# ── Pacing-pair synthesis dialog ────────────────────────────────

class _PacingPairsDialog(QDialog):
    """Drive ``synthesize_pacing_pairs`` from the UI.

    Lets the user pick a target genre (from CONLIT-covered options),
    cap the number of pairs, and run the synthesizer. Each pair costs
    one LLM call, so we surface the cap clearly and stream progress
    to a log box.
    """

    def __init__(self, db_path: Path,
                 *,
                 selected_collection_keys=None,
                 parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._selected_collection_keys = selected_collection_keys
        self.setWindowTitle("Generate Pacing Training Pairs")
        self.setMinimumSize(640, 540)
        self._init_ui()
        scroll_dialog(self, 640, 660)          # fits a small screen (U.3b)
        self._refresh_genres()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        intro = QLabel(
            "<b>How this works:</b> for each corpus row, the configured "
            "LLM is asked to rewrite the passage toward the target "
            "genre's CONLIT pacing baseline. Each rewrite is "
            "automatically verified — only kept if the avg sentence "
            "length really moves closer to the genre norm. The kept "
            "rows train a model to do genre-aware pacing rewrites.<br>"
            "<br>"
            "<b>Cost reminder:</b> each pair = 1 LLM call. Set the "
            "cap below before running.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        form = QFormLayout()
        self.genre_combo = QComboBox()
        form.addRow("Target genre (from CONLIT):", self.genre_combo)

        self.max_pairs_spin = QSpinBox()
        # Allow hundreds of pairs — same range as the rephrase
        # synthesizer. Real bulk runs (with multiple tones × many
        # source rows) can chew through a lot of LLM calls; the
        # cost preview under the tone grid shows the live tally.
        self.max_pairs_spin.setRange(1, 2000)
        self.max_pairs_spin.setValue(20)
        self.max_pairs_spin.setToolTip(
            "Cap on training pairs to write. Each = 1 LLM call. "
            "Allowed up to 2000 — set high for bulk runs, low for "
            "quick samples.")
        form.addRow("Max pairs to generate:", self.max_pairs_spin)

        self.min_words_spin = QSpinBox()
        self.min_words_spin.setRange(20, 1000)
        self.min_words_spin.setValue(100)
        self.min_words_spin.setToolTip(
            "Skip passages shorter than this. Pacing stats on tiny "
            "snippets are too noisy to be useful supervision.")
        form.addRow("Min passage words:", self.min_words_spin)

        self.use_filter_cb = QCheckBox(
            "Limit to corpora picked in the corpus filter dialog")
        self.use_filter_cb.setChecked(self._selected_collection_keys is not None)
        self.use_filter_cb.setEnabled(self._selected_collection_keys is not None)
        if self._selected_collection_keys is None:
            self.use_filter_cb.setToolTip(
                "(disabled — no corpus filter active in the main window)")
        form.addRow("", self.use_filter_cb)

        layout.addLayout(form)

        # Baseline preview — when a genre is picked, show the CONLIT
        # numbers so the user knows what the LLM is targeting.
        self.baseline_label = QLabel("")
        self.baseline_label.setWordWrap(True)
        self.baseline_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['success_tint']}; "
            f"border-radius: 4px; color: {word_ink('success_ink')}; font-size: 11px;")
        self.baseline_label.setVisible(False)
        layout.addWidget(self.baseline_label)
        self.genre_combo.currentIndexChanged.connect(self._refresh_baseline)

        # ── Tone variants (mirrors the rephrase synthesizer) ──
        # Each ticked tone produces ONE rewrite per source row,
        # tagged style=<tone> so the trainer's plot/pacing
        # instruction template becomes tone-conditional. The LLM
        # is asked to hit BOTH the CONLIT pacing target AND the
        # tone register in the same rewrite. Source repetition
        # across tones is exactly what the model needs to learn
        # tone-conditional pacing rewriting — not data inflation.
        from PyQt6.QtWidgets import QFrame, QGridLayout
        tone_box = QFrame()
        tone_box.setStyleSheet(
            f"QFrame {{ background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};"
            " border-radius:6px; padding:8px; }")
        tone_lay = QVBoxLayout(tone_box)
        tone_head = QLabel(
            "<b>Tone variants per source row</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "(each ticked tone = one rewrite per source, asked to "
            "hit both the genre pacing AND the tone register; "
            "leave all unticked for tone-agnostic rewrites)</span>")
        tone_head.setWordWrap(True)
        tone_lay.addWidget(tone_head)
        self._tone_checkboxes: dict = {}
        try:
            from src.data.tones import (
                TONES, display_name as _tone_name,
            )
            grid = QGridLayout()
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(2)
            for i, key in enumerate(sorted(TONES.keys())):
                info = TONES[key]
                cb = QCheckBox(_tone_name(key))
                cb.setStyleSheet("font-size:11px;")
                cb.setToolTip(info.get("description", ""))
                self._tone_checkboxes[key] = cb
                grid.addWidget(cb, i // 4, i % 4)
            tone_lay.addLayout(grid)
        except Exception as e:
            tone_lay.addWidget(QLabel(f"(tone list unavailable: {e})"))
        self._tone_cost_label = QLabel("")
        self._tone_cost_label.setStyleSheet(
            f"color:{PALETTE['ink_soft']};font-size:10px;padding-top:4px;")
        tone_lay.addWidget(self._tone_cost_label)
        for cb in self._tone_checkboxes.values():
            cb.toggled.connect(self._refresh_tone_cost_preview)
        self.max_pairs_spin.valueChanged.connect(
            self._refresh_tone_cost_preview)
        self._refresh_tone_cost_preview()
        layout.addWidget(tone_box)

        # Progress log
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(180)
        self.log_box.setStyleSheet(
            "font-family: monospace; font-size: 11px; "
            f"background-color: {PALETTE['console_bg']}; color: {word_ink('border_strong', 'console_bg')};")
        layout.addWidget(self.log_box, 1)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.run_btn = QPushButton("⚙ Run synthesizer")
        make_main(self.run_btn, pad="6px 14px", bold=True)
        self.run_btn.clicked.connect(lambda _=False: self._run())
        btn_row.addWidget(self.run_btn)
        close_btn = stay_plain(QPushButton("Close"))
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _refresh_genres(self) -> None:
        """Populate the dropdown with CONLIT-covered canonical genres."""
        try:
            from src.data.conlit_loader import get_genre_stats_cached
            stats = get_genre_stats_cached() or {}
        except Exception as e:
            stats = {}
        self.genre_combo.clear()
        if not stats:
            self.genre_combo.addItem(
                "(CONLIT not loaded — point at CONLIT_META.csv first)",
                None)
            self.run_btn.setEnabled(False)
            return
        for key in sorted(stats.keys()):
            label = stats[key].get("label", key.title())
            n = stats[key].get("n_books", 0)
            self.genre_combo.addItem(
                f"{label}  (n={n} CONLIT books)", key)
        self.run_btn.setEnabled(True)
        self._refresh_baseline()

    def _refresh_baseline(self) -> None:
        try:
            from src.data.conlit_loader import (
                get_genre_stats_cached, summary_lines,
            )
            stats = get_genre_stats_cached() or {}
        except Exception:
            stats = {}
        key = self.genre_combo.currentData()
        if not key or key not in stats:
            self.baseline_label.setVisible(False)
            return
        lines = summary_lines(stats, key)
        if not lines:
            self.baseline_label.setVisible(False)
            return
        self.baseline_label.setText(
            "<br>&nbsp;&nbsp;".join(lines))
        self.baseline_label.setVisible(True)

    def _refresh_tone_cost_preview(self):
        """Live cost preview under the tone grid — updates as the
        user toggles tones or changes the max-pairs cap."""
        if not hasattr(self, "_tone_checkboxes"):
            return
        n_tones = sum(1 for cb in self._tone_checkboxes.values()
                      if cb.isChecked())
        cap = self.max_pairs_spin.value()
        if n_tones == 0:
            self._tone_cost_label.setText(
                "(no tones ticked → tone-agnostic rewrites; "
                f"up to {cap} LLM calls)")
        else:
            sources_per_tone = max(1, cap // n_tones)
            self._tone_cost_label.setText(
                f"({n_tones} tone(s) × ≈{sources_per_tone} source row(s) "
                f"= up to {cap} LLM calls; each pair tagged "
                f"style=&lt;tone&gt; for tone-conditional training)")

    def _selected_tones(self) -> list:
        return [k for k, cb in self._tone_checkboxes.items()
                if cb.isChecked()]

    def _run(self) -> None:
        from PyQt6.QtWidgets import QApplication
        target_genre = self.genre_combo.currentData()
        if not target_genre:
            return
        max_pairs = self.max_pairs_spin.value()
        min_words = self.min_words_spin.value()
        coll_keys = (self._selected_collection_keys
                     if self.use_filter_cb.isChecked() else None)
        tones = self._selected_tones()
        tone_clause = (
            f" Each source row will produce one rewrite per ticked "
            f"tone ({', '.join(tones)})."
            if tones else "")

        # Confirm cost
        reply = QMessageBox.question(
            self, "Confirm",
            f"Generate up to {max_pairs} pacing pairs targeting "
            f"<b>{target_genre}</b>? Each pair = 1 LLM call."
            f"{tone_clause}<br><br>"
            f"The synthesizer will discard rewrites that don't "
            f"actually move closer to the baseline.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Build the LLM callable. The configured CreativeOS LLM (cloud
        # or local) handles routing — we reuse the same path the
        # writing tool uses for its plot agent.
        llm_generate = self._build_llm_callable()
        if llm_generate is None:
            QMessageBox.warning(
                self, "No LLM configured",
                "The pacing synthesizer needs a configured LLM (cloud "
                "API key or a local model). Set one up in CreativeOS "
                "settings, then try again.")
            return

        self.run_btn.setEnabled(False)
        self.log_box.clear()
        self.log_box.appendPlainText(
            f"Synthesizing up to {max_pairs} pairs for {target_genre}…"
            + (f" (tones: {', '.join(tones)})" if tones else ""))
        QApplication.processEvents()

        from src.ai.pacing_synthesizer import synthesize_pacing_pairs
        db = RephraseDatabase(self.db_path)
        try:
            result = synthesize_pacing_pairs(
                db,
                target_genre,
                llm_generate=llm_generate,
                source_collection_keys=coll_keys,
                max_pairs=max_pairs,
                min_passage_words=min_words,
                tones=tones or None,
                on_log=lambda s: (
                    self.log_box.appendPlainText(s),
                    QApplication.processEvents()),
            )
        except Exception as e:
            self.log_box.appendPlainText(f"\n[error] {e}")
            self.run_btn.setEnabled(True)
            return
        self.run_btn.setEnabled(True)

        # Summary
        self.log_box.appendPlainText("")
        self.log_box.appendPlainText("=" * 50)
        if "error" in result:
            self.log_box.appendPlainText(f"FAILED: {result['error']}")
            return
        self.log_box.appendPlainText(
            f"Done. Logged {result['n_logged']} pairs to the training DB "
            f"as plot/pacing rows tagged 'pacing_target={target_genre}'.")
        if result.get("tones_used"):
            self.log_box.appendPlainText(
                f"  tone variants per source: "
                f"{', '.join(result['tones_used'])}")
        self.log_box.appendPlainText(
            f"  skipped already-matching: "
            f"{result['n_skipped_already_matching']}")
        self.log_box.appendPlainText(
            f"  skipped no-improvement: "
            f"{result['n_skipped_no_improvement']}")
        self.log_box.appendPlainText(
            f"  failed (LLM errors): {result['n_failed']}")
        self.log_box.appendPlainText(
            f"  baseline targeted: {result['baseline_summary']}")

    @staticmethod
    def _build_llm_callable():
        """Return ``(prompt, system) -> str`` or ``None`` if no LLM
        is configured. Routes via the CreativeOS shared LLM settings:
        prefers the local model when set up, falls back to the
        configured cloud provider.
        """
        try:
            from src.config.creativeos_config import get_creativeos_config
            from src.ai.llm_client import (
                LLMClient, LLMProvider, HuggingFaceConfig,
            )
            cfg = get_creativeos_config()
            s = cfg.shared_llm_settings()
            if cfg.get("disable_all_ai"):
                return None
            llm = None
            if (s.get("prefer_local_model") and s.get("enable_local_models")
                    and s.get("local_model_id")):
                is_mlx = "mlx" in s["local_model_id"].lower()
                hf_config = HuggingFaceConfig(
                    model_id=s["local_model_id"], use_local=True,
                    device=s.get("local_model_device", "auto"),
                    quantization=s.get("local_model_quantization", "none")
                                 if s.get("local_model_quantization") != "none"
                                 else None,
                )
                provider = (LLMProvider.MLX_LOCAL if is_mlx
                            else LLMProvider.HUGGINGFACE_LOCAL)
                llm = LLMClient(provider=provider, hf_config=hf_config)
            else:
                from src.ai.provider_names import provider_for_name
                provider_name = s.get("default_llm", "claude")
                api_key = (
                    s.get("claude_api_key")
                    if provider_name == "claude"
                    else s.get("chatgpt_api_key")
                    if provider_name in ("chatgpt", "openai")
                    else s.get("gemini_api_key"))
                if not api_key:
                    return None
                llm = LLMClient(
                    provider=provider_for_name(provider_name),
                    api_key=api_key)
            return lambda prompt, sys: llm.generate_text(
                prompt=prompt, system_prompt=sys,
                max_tokens=600, temperature=0.4)
        except Exception as e:
            print(f"[_PacingPairsDialog] could not build LLM callable: {e}")
            return None


# ── Add a local-folder / local-zip corpus to the registry ─────

class _AddLocalCorpusDialog(QDialog):
    """Register a corpus that lives on the user's disk.

    A folder of .txt/.md files OR a .zip archive of texts. The dialog
    captures the metadata the rest of CreativeOS needs (genres,
    voice/author tag, license attestation) and writes a registry
    entry with ``format=local_folder`` or ``local_zip``. The downloader
    then handles ingest.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Local Corpus")
        self.setMinimumSize(620, 600)
        self._picked_path: Optional[Path] = None
        self._picked_kind: str = ""    # "folder" | "zip"
        self._init_ui()
        from src.ui.ui_kit import scroll_dialog  # U.3b: fits a small screen
        scroll_dialog(self, 620, 640)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        intro = QLabel(
            "Register a corpus you have on disk. Pick a folder of text "
            "files OR a .zip archive. The contents are walked and "
            "ingested as corpus rows tagged with the metadata below — "
            "the genre filter then routes them to matching fine-tunes "
            "automatically.<br><br>"
            "<b>Copyright reminder:</b> only register sources you have "
            "the right to use. Public-domain works, your own writing, "
            "or content under a permissive license are fine.")
        intro.setWordWrap(True)
        intro.setStyleSheet(
            f"background: {PALETTE['warning_tint']}; border: 1px solid {PALETTE['warning_border']}; "
            f"padding: 8px; border-radius: 6px; color: {word_ink('warning_ink')};")
        layout.addWidget(intro)

        # ── File picker ──
        pick_row = QHBoxLayout()
        self.pick_folder_btn = QPushButton("📁 Pick a folder…")
        self.pick_folder_btn.clicked.connect(self._pick_folder)
        pick_row.addWidget(self.pick_folder_btn)
        self.pick_zip_btn = QPushButton("🗜 Pick a .zip archive…")
        self.pick_zip_btn.clicked.connect(self._pick_zip)
        pick_row.addWidget(self.pick_zip_btn)
        pick_row.addStretch()
        layout.addLayout(pick_row)

        self.path_label = QLabel("(no path picked yet)")
        self.path_label.setWordWrap(True)
        self.path_label.setStyleSheet(
            f"padding: 6px 8px; background: {PALETTE['surface_soft']}; "
            "border-radius: 4px; font-size: 11px; font-family: monospace;")
        layout.addWidget(self.path_label)

        # ── Metadata form ──
        form = QFormLayout()

        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText(
            "short-slug-no-spaces (auto-derived from path)")
        form.addRow("Catalog ID:", self.id_edit)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(
            "Display name, e.g. \"Contemporary Western Literature\"")
        form.addRow("Display name:", self.name_edit)

        self.author_edit = QLineEdit()
        self.author_edit.setPlaceholderText(
            "Author or curator (optional)")
        form.addRow("Author / curator:", self.author_edit)

        self.desc_edit = QTextEdit()
        self.desc_edit.setMaximumHeight(70)
        self.desc_edit.setPlaceholderText(
            "What's in this corpus? Source, time period, scope.")
        form.addRow("Description:", self.desc_edit)

        # Genres (multi-select, same taxonomy as everywhere else)
        from src.data import genres as _genres
        genre_widget = QWidget()
        genre_layout = QHBoxLayout(genre_widget)
        genre_layout.setContentsMargins(0, 0, 0, 0)
        genre_layout.setSpacing(4)
        col_a = QVBoxLayout(); col_b = QVBoxLayout()
        self._genre_checkboxes: dict = {}
        for i, key in enumerate(_genres.all_keys()):
            cb = QCheckBox(_genres.display_name(key))
            self._genre_checkboxes[key] = cb
            (col_a if i % 2 == 0 else col_b).addWidget(cb)
        col_a.addStretch(); col_b.addStretch()
        genre_layout.addLayout(col_a)
        genre_layout.addLayout(col_b)
        genre_layout.addStretch()
        form.addRow("Genres:", genre_widget)

        # License — defaults to user-attested for safety
        self.license_combo = QComboBox()
        from src.data.corpus_catalog import LICENSE_OK
        for lic in sorted(LICENSE_OK):
            self.license_combo.addItem(lic, lic)
        self.license_combo.addItem("user-attested (other / unknown)",
                                   "user-attested")
        # Default to user-attested
        for i in range(self.license_combo.count()):
            if self.license_combo.itemData(i) == "user-attested":
                self.license_combo.setCurrentIndex(i)
                break
        form.addRow("License:", self.license_combo)

        layout.addLayout(form)

        # Attestation
        self.attest_cb = QCheckBox(
            "I attest that I have the right to use these texts for "
            "training.")
        layout.addWidget(self.attest_cb)

        # Action buttons
        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._on_ok)
        bb.rejected.connect(self.reject)
        layout.addWidget(bb)

        self._entry: Optional[Any] = None

    def _pick_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "Pick a corpus folder", str(Path.home()))
        if not path:
            return
        self._picked_path = Path(path)
        self._picked_kind = "folder"
        self._update_path_label()

    def _pick_zip(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Pick a corpus zip", str(Path.home()),
            "Zip archives (*.zip);;All Files (*)")
        if not path:
            return
        self._picked_path = Path(path)
        self._picked_kind = "zip"
        self._update_path_label()

    def _update_path_label(self) -> None:
        if not self._picked_path:
            self.path_label.setText("(no path picked yet)")
            return
        # Auto-derive id + name from the path stem
        stem = self._picked_path.stem
        if not self.id_edit.text().strip():
            slug = "".join(
                ch.lower() if ch.isalnum() else "-"
                for ch in stem).strip("-")
            self.id_edit.setText(f"local-{slug}" if slug else "local-corpus")
        if not self.name_edit.text().strip():
            self.name_edit.setText(stem.replace("_", " ").replace("-", " "))

        # Quick preview: count the eligible files
        try:
            n_files = self._count_eligible_files()
            kind_emoji = "📁" if self._picked_kind == "folder" else "🗜"
            self.path_label.setText(
                f"{kind_emoji} <b>{self._picked_path}</b><br>"
                f"   ~{n_files} text file(s) detected.")
        except Exception as e:
            self.path_label.setText(
                f"<b>{self._picked_path}</b><br>"
                f"   <span style='color:{word_ink('error_ink')};'>preview failed: {e}</span>")

    def _count_eligible_files(self) -> int:
        TEXT_EXTS = {".txt", ".md", ".markdown", ".text", ".rtf", ".tex"}
        if self._picked_kind == "folder":
            n = 0
            for p in self._picked_path.rglob("*"):
                if (p.is_file()
                        and p.suffix.lower() in TEXT_EXTS
                        and not p.name.startswith(".")):
                    n += 1
            return n
        if self._picked_kind == "zip":
            import zipfile
            with zipfile.ZipFile(self._picked_path, "r") as zf:
                return sum(
                    1 for info in zf.infolist()
                    if (not info.is_dir()
                        and Path(info.filename).suffix.lower() in TEXT_EXTS
                        and not info.filename.startswith("__MACOSX/")
                        and "/." not in info.filename
                        and not info.filename.startswith(".")))
        return 0

    def _selected_genres(self) -> List[str]:
        return [k for k, cb in self._genre_checkboxes.items()
                if cb.isChecked()]

    def _on_ok(self) -> None:
        if self._picked_path is None:
            QMessageBox.warning(self, "Pick a path",
                                "Pick a folder or zip first.")
            return
        if not self.id_edit.text().strip():
            QMessageBox.warning(self, "ID required",
                                "Catalog ID is required.")
            return
        if not self.attest_cb.isChecked():
            QMessageBox.warning(
                self, "Attestation required",
                "Please confirm you have the right to use these texts.")
            return

        from src.data.corpus_catalog import CorpusEntry
        fmt = ("local_folder" if self._picked_kind == "folder"
               else "local_zip")
        license_val = self.license_combo.currentData() or "user-attested"
        genres = self._selected_genres()
        # Genres become ``tags`` on the catalog entry — that's how the
        # genre tag flows through to log_corpus_pair at ingest time.
        tags = ["fiction", "local"] + list(genres)

        # Estimate size — use folder/zip size in KB
        size_kb = 0
        try:
            if self._picked_kind == "zip":
                size_kb = max(1, self._picked_path.stat().st_size // 1024)
            else:
                total = 0
                for p in self._picked_path.rglob("*"):
                    if p.is_file():
                        try:
                            total += p.stat().st_size
                        except Exception:
                            pass
                size_kb = max(1, total // 1024)
        except Exception:
            size_kb = 0

        self._entry = CorpusEntry(
            id=self.id_edit.text().strip(),
            name=self.name_edit.text().strip()
                 or self.id_edit.text().strip(),
            description=self.desc_edit.toPlainText().strip()
                        or "User-registered local corpus.",
            url=str(self._picked_path),  # ``url`` carries the local path
            license=license_val,
            license_url="",
            format=fmt,
            author=self.author_edit.text().strip(),
            tags=tags,
            size_hint_kb=size_kb,
            source_page=str(self._picked_path),
            purpose="voice",
            medium="books",
        )
        self.accept()

    def get_entry(self):
        return self._entry


# ── Rephrase-pair synthesis dialog ──────────────────────────────

class _RephrasePairsDialog(QDialog):
    """Drive ``rephrase_synthesizer.synthesize_rephrase_pairs`` from
    the UI. Same shape as the pacing-pair dialog but with rephrase-
    specific knobs: bigram overlap thresholds (so the user can tune
    the "different enough" filter) and a max-pair cap.
    """

    def __init__(self, db_path: Path,
                 *, selected_collection_keys=None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self._selected_collection_keys = selected_collection_keys
        self.setWindowTitle("Synthesize Rephrase Training Pairs")
        self.setMinimumSize(620, 580)
        self._init_ui()
        scroll_dialog(self, 620, 740)          # fits a small screen (U.3b)

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        intro = QLabel(
            "<b>How this works:</b> for each corpus row, the configured "
            "LLM paraphrases the passage. Each rewrite is verified by "
            "two gates: <b>bigram overlap</b> with the original (must "
            "be &lt; 0.7 — not a verbatim echo, &gt; 0.15 — not "
            "hallucinated off-meaning) and <b>length similarity</b> "
            "(within ±30% of the original word count). Pairs that pass "
            "are saved as <code>SOURCE_REPHRASE</code> rows tagged "
            "with the source's voice + genre.<br><br>"
            "<b>Why this beats raw paraphrase corpora alone:</b> the "
            "rewrites inherit the source corpus's voice/genre tags, "
            "so a rephrase model trained on these learns to rephrase "
            "WITHIN the user's preferred style — not just generic "
            "English-to-English paraphrasing.<br><br>"
            "<b>Cost reminder:</b> each pair = 1 LLM call. Set the "
            "cap below before running.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        form = QFormLayout()

        self.max_pairs_spin = QSpinBox()
        # Allow hundreds of pairs in a single bulk run, matching
        # the CONLIT pacing synthesizer's range. The cost preview
        # under the tone grid below shows the live LLM-call tally
        # so the user sees what they're committing to.
        self.max_pairs_spin.setRange(1, 2000)
        self.max_pairs_spin.setValue(30)
        self.max_pairs_spin.setToolTip(
            "Cap on training pairs. Each = 1 LLM call. Allowed "
            "up to 2000 — set high for bulk runs, low for quick "
            "samples.")
        form.addRow("Max pairs to generate:", self.max_pairs_spin)

        self.min_words_spin = QSpinBox()
        self.min_words_spin.setRange(10, 500)
        self.min_words_spin.setValue(40)
        self.min_words_spin.setToolTip(
            "Skip passages shorter than this. Tiny passages produce "
            "noisy paraphrase supervision.")
        form.addRow("Min passage words:", self.min_words_spin)

        self.max_words_spin = QSpinBox()
        self.max_words_spin.setRange(50, 2000)
        self.max_words_spin.setValue(400)
        self.max_words_spin.setToolTip(
            "Skip passages longer than this. Large passages blow the "
            "LLM context and produce lower-quality paraphrases.")
        form.addRow("Max passage words:", self.max_words_spin)

        # Bigram-overlap thresholds — exposed because the right values
        # depend on what kind of rephrase the user wants.
        self.max_overlap_spin = QDoubleSpinBox()
        self.max_overlap_spin.setRange(0.1, 1.0)
        self.max_overlap_spin.setSingleStep(0.05)
        self.max_overlap_spin.setDecimals(2)
        self.max_overlap_spin.setValue(0.70)
        self.max_overlap_spin.setToolTip(
            "Reject paraphrases whose bigram overlap with the "
            "original is above this threshold (verbatim echoes).")
        form.addRow("Max overlap (≤):", self.max_overlap_spin)

        self.min_overlap_spin = QDoubleSpinBox()
        self.min_overlap_spin.setRange(0.0, 0.5)
        self.min_overlap_spin.setSingleStep(0.05)
        self.min_overlap_spin.setDecimals(2)
        self.min_overlap_spin.setValue(0.15)
        self.min_overlap_spin.setToolTip(
            "Reject paraphrases whose bigram overlap is below this "
            "threshold (LLM hallucinated different content).")
        form.addRow("Min overlap (≥):", self.min_overlap_spin)

        self.use_filter_cb = QCheckBox(
            "Limit to corpora picked in the corpus filter dialog")
        self.use_filter_cb.setChecked(
            self._selected_collection_keys is not None)
        self.use_filter_cb.setEnabled(
            self._selected_collection_keys is not None)
        if self._selected_collection_keys is None:
            self.use_filter_cb.setToolTip(
                "(disabled — no corpus filter active in the main window)")
        form.addRow("", self.use_filter_cb)

        layout.addLayout(form)

        # ── Tone variants ────────────────────────────────────
        # Pick which canonical tones to ask the LLM to rephrase
        # in. Each ticked tone produces ONE rephrase per source
        # row, tagged with style=<tone> so the trainer's
        # instruction template becomes tone-conditional ("Rephrase
        # this in a grimdark tone."). Source rows repeated across
        # tones is exactly the supervision the model needs to
        # learn tone-conditional rephrasing — not data inflation.
        # The Max pairs cap above bounds the total emissions, so
        # picking 3 tones with cap=30 yields ~10 sources × 3
        # tones each.
        from PyQt6.QtWidgets import QFrame, QGridLayout
        tone_box = QFrame()
        tone_box.setStyleSheet(
            f"QFrame {{ background:{PALETTE['surface']}; border:1px solid {PALETTE['border']};"
            " border-radius:6px; padding:8px; }")
        tone_lay = QVBoxLayout(tone_box)
        tone_head = QLabel(
            "<b>Tone variants per source row</b> "
            f"<span style='color:{PALETTE['ink_soft']};font-size:11px;'>"
            "(each ticked tone = one rephrase per source row, "
            "tagged so the trainer's prompt becomes tone-"
            "conditional; leave all unticked for tone-agnostic "
            "rephrasing)</span>")
        tone_head.setWordWrap(True)
        tone_lay.addWidget(tone_head)
        self._tone_checkboxes: dict = {}
        try:
            from src.data.tones import TONES, display_name as tone_name
            grid = QGridLayout()
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(2)
            for i, key in enumerate(sorted(TONES.keys())):
                info = TONES[key]
                cb = QCheckBox(tone_name(key))
                cb.setStyleSheet("font-size:11px;")
                cb.setToolTip(info.get("description", ""))
                self._tone_checkboxes[key] = cb
                grid.addWidget(cb, i // 4, i % 4)
            tone_lay.addLayout(grid)
        except Exception as e:
            tone_lay.addWidget(QLabel(f"(tone list unavailable: {e})"))
        # Live cost preview — multi-tone multiplies the LLM-call
        # count, which the user is paying for.
        self._tone_cost_label = QLabel("")
        self._tone_cost_label.setStyleSheet(
            f"color:{PALETTE['ink_soft']};font-size:10px;padding-top:4px;")
        tone_lay.addWidget(self._tone_cost_label)
        for cb in self._tone_checkboxes.values():
            cb.toggled.connect(self._refresh_tone_cost_preview)
        self.max_pairs_spin.valueChanged.connect(
            self._refresh_tone_cost_preview)
        self._refresh_tone_cost_preview()
        layout.addWidget(tone_box)

        # Progress log
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(180)
        self.log_box.setStyleSheet(
            "font-family: monospace; font-size: 11px; "
            f"background-color: {PALETTE['console_bg']}; color: {word_ink('border_strong', 'console_bg')};")
        layout.addWidget(self.log_box, 1)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.run_btn = QPushButton("✏ Run synthesizer")
        make_main(self.run_btn, pad="6px 14px", bold=True)
        self.run_btn.clicked.connect(lambda _=False: self._run())
        btn_row.addWidget(self.run_btn)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _refresh_tone_cost_preview(self):
        """Update the small cost preview under the tone grid as
        the user toggles tones or changes the max-pairs cap."""
        n_tones = sum(1 for cb in self._tone_checkboxes.values()
                      if cb.isChecked())
        cap = self.max_pairs_spin.value()
        if n_tones == 0:
            self._tone_cost_label.setText(
                "(no tones ticked → tone-agnostic rephrases; "
                f"up to {cap} LLM calls)")
        else:
            sources_per_tone = max(1, cap // n_tones)
            self._tone_cost_label.setText(
                f"({n_tones} tone(s) × ≈{sources_per_tone} source row(s) "
                f"= up to {cap} LLM calls; each pair tagged "
                f"style=&lt;tone&gt; for tone-conditional training)")

    def _selected_tones(self) -> list:
        return [k for k, cb in self._tone_checkboxes.items()
                if cb.isChecked()]

    def _run(self) -> None:
        from PyQt6.QtWidgets import QApplication
        max_pairs = self.max_pairs_spin.value()
        min_words = self.min_words_spin.value()
        max_words = self.max_words_spin.value()
        max_overlap = self.max_overlap_spin.value()
        min_overlap = self.min_overlap_spin.value()
        coll_keys = (self._selected_collection_keys
                     if self.use_filter_cb.isChecked() else None)
        tones = self._selected_tones()
        tone_clause = (
            f" Each source row will produce one rephrase per ticked "
            f"tone ({', '.join(tones)})."
            if tones else "")

        reply = QMessageBox.question(
            self, "Confirm",
            f"Generate up to {max_pairs} rephrase pairs by "
            f"paraphrasing corpus passages? Each = 1 LLM call."
            f"{tone_clause}<br><br>"
            f"Quality gates: bigram overlap "
            f"{min_overlap:.2f}–{max_overlap:.2f}, length within ±30%.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Reuse the same LLM-callable builder the pacing dialog uses
        # — same routing, same fallbacks.
        llm_generate = _PacingPairsDialog._build_llm_callable()
        if llm_generate is None:
            QMessageBox.warning(
                self, "No LLM configured",
                "The rephrase synthesizer needs a configured LLM "
                "(cloud API key or a local model). Set one up in "
                "CreativeOS settings, then try again.")
            return

        self.run_btn.setEnabled(False)
        self.log_box.clear()
        self.log_box.appendPlainText(
            f"Synthesizing up to {max_pairs} rephrase pairs…"
            + (f" (tones: {', '.join(tones)})" if tones else ""))
        QApplication.processEvents()

        from src.ai.rephrase_synthesizer import synthesize_rephrase_pairs
        db = RephraseDatabase(self.db_path)
        try:
            result = synthesize_rephrase_pairs(
                db,
                llm_generate=llm_generate,
                source_collection_keys=coll_keys,
                max_pairs=max_pairs,
                min_passage_words=min_words,
                max_passage_words=max_words,
                max_overlap=max_overlap,
                min_overlap=min_overlap,
                tones=tones or None,
                on_log=lambda s: (
                    self.log_box.appendPlainText(s),
                    QApplication.processEvents()),
            )
        except Exception as e:
            self.log_box.appendPlainText(f"\n[error] {e}")
            self.run_btn.setEnabled(True)
            return
        self.run_btn.setEnabled(True)

        self.log_box.appendPlainText("")
        self.log_box.appendPlainText("=" * 50)
        self.log_box.appendPlainText(
            f"Done. Logged {result['n_logged']} rephrase pairs as "
            f"SOURCE_REPHRASE rows.")
        if result.get("tones_used"):
            self.log_box.appendPlainText(
                f"  tone variants per source: "
                f"{', '.join(result['tones_used'])}")
        self.log_box.appendPlainText(
            f"  skipped — too short:       "
            f"{result['n_skipped_too_short']}")
        self.log_box.appendPlainText(
            f"  skipped — too long:        "
            f"{result['n_skipped_too_long']}")
        self.log_box.appendPlainText(
            f"  skipped — too similar:     "
            f"{result['n_skipped_too_similar']} (verbatim echoes)")
        self.log_box.appendPlainText(
            f"  skipped — too different:   "
            f"{result['n_skipped_too_different']} (probably hallucinated)")
        self.log_box.appendPlainText(
            f"  skipped — length mismatch: "
            f"{result['n_skipped_length']}")
        self.log_box.appendPlainText(
            f"  failed (LLM errors):       {result['n_failed']}")
