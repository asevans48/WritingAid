"""Grader widget for comprehensive manuscript critique with AI integration."""

import json
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Any, TYPE_CHECKING
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QTextEdit, QTextBrowser, QComboBox, QGroupBox,
    QMessageBox, QCheckBox, QLineEdit, QProgressBar,
    QScrollArea, QFileDialog, QListWidget, QListWidgetItem,
    QRadioButton, QButtonGroup, QTabWidget,
    QSizePolicy,
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt, QUrl

from src.ai.chapter_analysis_agent import (
    CritiqueContext, SuggestionType,
    ReportType, GENRE_PROFILES, resolve_genre_profile,
    ReportSection, ChapterReport, CritiqueReport,
    CritiqueOrchestrator,
)
from src.ui.rating_bar import RatingBar
from src.ui import notify  # quiet messages (D.9)
from src.ui.ui_kit import MAIN_BUTTON, PALETTE, confirm_delete, plain_look, text_style  # shared parts (D.8, D.14)
from src.ui.seen import word_ink
from src.ui.styles import T  # the theme's tokens
from src.config.ai_config import get_ai_config
from src.ai.craft_explanations import CRAFT_EXPLANATIONS

if TYPE_CHECKING:
    from src.models.project import WriterProject


class CritiqueMetadataStore:
    """Persistent storage for critique context metadata per chapter.

    Stores metadata in ~/.writer_platform/critique_metadata.json
    Keyed by a hash of project path + chapter title for uniqueness.
    """

    def __init__(self):
        """Initialize metadata store."""
        self.config_dir = Path.home() / ".writer_platform"
        self.metadata_file = self.config_dir / "critique_metadata.json"
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self):
        """Load metadata from disk."""
        if not self.metadata_file.exists():
            self._metadata = {}
            return

        try:
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                self._metadata = json.load(f)
        except Exception as e:
            print(f"Error loading critique metadata: {e}")
            self._metadata = {}

    def _save(self):
        """Save metadata to disk."""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self._metadata, f, indent=2)
        except Exception as e:
            print(f"Error saving critique metadata: {e}")

    def _get_key(self, project_path: str, chapter_title: str) -> str:
        """Generate a unique key for a chapter.

        Uses hash of project path + chapter title to create a stable key
        that persists across sessions.
        """
        # Use project path + chapter title for uniqueness
        key_source = f"{project_path}::{chapter_title}"
        return hashlib.sha256(key_source.encode()).hexdigest()[:16]

    def get_context(self, project_path: str, chapter_title: str) -> Optional[Dict[str, Any]]:
        """Get saved critique context for a chapter.

        Args:
            project_path: Path to the project file
            chapter_title: Title of the chapter

        Returns:
            Dictionary with context fields or None if not found
        """
        key = self._get_key(project_path, chapter_title)
        return self._metadata.get(key)

    def save_context(
        self,
        project_path: str,
        chapter_title: str,
        context: Dict[str, Any]
    ):
        """Save critique context for a chapter.

        Args:
            project_path: Path to the project file
            chapter_title: Title of the chapter
            context: Dictionary with style, tone, voice, plot_goals,
                    characters, worldbuilding, additional_instructions
        """
        key = self._get_key(project_path, chapter_title)

        # Store with metadata for debugging/display
        self._metadata[key] = {
            "project_path": project_path,
            "chapter_title": chapter_title,
            "context": context
        }
        self._save()

    def get_project_context(self, project_path: str) -> Optional[Dict[str, Any]]:
        """Get saved project-wide critique context.

        Args:
            project_path: Path to the project file

        Returns:
            Dictionary with context fields or None if not found
        """
        return self.get_context(project_path, "__PROJECT_GLOBAL__")

    def save_project_context(self, project_path: str, context: Dict[str, Any]):
        """Save project-wide critique context.

        Args:
            project_path: Path to the project file
            context: Dictionary with style, tone, voice, etc.
        """
        self.save_context(project_path, "__PROJECT_GLOBAL__", context)

    # === Critique Results Storage ===

    def _get_critique_key(self, project_path: str, chapter_title: str) -> str:
        """Generate a unique key for critique results (separate from context)."""
        key_source = f"CRITIQUE::{project_path}::{chapter_title}"
        return hashlib.sha256(key_source.encode()).hexdigest()[:16]

    def save_critique(
        self,
        project_path: str,
        chapter_title: str,
        critique_data: Dict[str, Any],
        critique_type: str = "general"
    ) -> str:
        """Save critique results for a chapter.

        Args:
            project_path: Path to the project file
            chapter_title: Title of the chapter
            critique_data: Serialized critique data (analysis or line suggestions)
            critique_type: Type of critique ("general", "line_by_line", "quick_stats")

        Returns:
            The critique ID (timestamp-based)
        """
        from datetime import datetime

        key = self._get_critique_key(project_path, chapter_title)
        critique_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Get or create critique history for this chapter
        if key not in self._metadata:
            self._metadata[key] = {
                "project_path": project_path,
                "chapter_title": chapter_title,
                "critiques": {}
            }

        # Save critique with ID
        self._metadata[key]["critiques"][critique_id] = {
            "type": critique_type,
            "timestamp": datetime.now().isoformat(),
            "data": critique_data
        }

        # Keep only the last 10 critiques per chapter
        critiques = self._metadata[key]["critiques"]
        if len(critiques) > 10:
            sorted_ids = sorted(critiques.keys())
            for old_id in sorted_ids[:-10]:
                del critiques[old_id]

        self._save()
        return critique_id

    def get_critique(
        self,
        project_path: str,
        chapter_title: str,
        critique_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Get a saved critique.

        Args:
            project_path: Path to the project file
            chapter_title: Title of the chapter
            critique_id: Specific critique ID, or None for the latest

        Returns:
            Critique data dict with type, timestamp, and data fields
        """
        key = self._get_critique_key(project_path, chapter_title)
        entry = self._metadata.get(key)

        if not entry or "critiques" not in entry:
            return None

        critiques = entry["critiques"]
        if not critiques:
            return None

        if critique_id:
            return critiques.get(critique_id)
        else:
            # Return the latest critique
            latest_id = max(critiques.keys())
            return critiques.get(latest_id)

    def list_critiques(
        self,
        project_path: str,
        chapter_title: str
    ) -> List[Dict[str, str]]:
        """List all saved critiques for a chapter.

        Returns:
            List of dicts with id, type, and timestamp
        """
        key = self._get_critique_key(project_path, chapter_title)
        entry = self._metadata.get(key)

        if not entry or "critiques" not in entry:
            return []

        result = []
        for cid, cdata in entry["critiques"].items():
            result.append({
                "id": cid,
                "type": cdata.get("type", "unknown"),
                "timestamp": cdata.get("timestamp", "")
            })

        # Sort by ID (which is timestamp-based) descending
        result.sort(key=lambda x: x["id"], reverse=True)
        return result


# Global instance
_critique_metadata_store: Optional[CritiqueMetadataStore] = None


def get_critique_metadata_store() -> CritiqueMetadataStore:
    """Get global critique metadata store instance."""
    global _critique_metadata_store
    if _critique_metadata_store is None:
        _critique_metadata_store = CritiqueMetadataStore()
    return _critique_metadata_store


class CritiqueWorker(QThread):
    """Background worker driving the report-driven critique flow.

    Pulls an LLM client (cloud or local) using the same selection
    logic the chat path uses, builds a CritiqueOrchestrator, and
    runs the selected reports across the supplied chapter set.
    Emits ``finished(CritiqueReport)`` on success.
    """
    finished = pyqtSignal(object)  # CritiqueReport
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    partial = pyqtSignal(object)   # the CritiqueReport so far, after each report
    stop_requested = False         # set by Stop; checked between reports

    def __init__(
        self,
        chapters: List[Dict[str, Any]],
        report_types: List[ReportType],
        genre_key: str,
        critique_context: Optional[CritiqueContext],
        manuscript_context: str = "",
        chapter_synopses: Optional[Dict[str, str]] = None,
        story_planning: Optional[Any] = None,
        rag_provider: Optional[Any] = None,
        force_dashboard: bool = False,
        project: Optional[Any] = None,
        model_spec: str = "",
        include_promise_check: bool = False,
        manuscript_override: Optional[Any] = None,
        include_continuity: bool = False,
        scope_label: str = "",
        scope_id: Optional[str] = None,
        run_kind: str = "",
    ):
        super().__init__()
        self.scope_id = scope_id
        self.run_kind = run_kind
        self.manuscript_override = manuscript_override
        self.include_continuity = include_continuity
        self.scope_label = scope_label
        # Also run the promise / character-consistency check per chapter
        # (the overall critique requested from the AI chat does).
        self.include_promise_check = include_promise_check
        # Spec picked in the Critique tab's "Analysis model" combo
        # (empty → Settings' Critique & analysis task → default model).
        self.model_spec = model_spec
        # Full project — the Character and Worldbuilding reports compare
        # the page against its character and world records.
        self.project = project
        self.chapters = chapters
        self.report_types = report_types
        self.genre_key = genre_key
        self.critique_context = critique_context
        self.manuscript_context = manuscript_context
        self.chapter_synopses = chapter_synopses or {}
        self.story_planning = story_planning
        self.rag_provider = rag_provider
        self.force_dashboard = force_dashboard

    def _build_llm(self) -> Optional[Any]:
        """Construct an LLM client using the saved AI settings.

        Returns ``None`` when AI is disabled or no provider is
        configured — the orchestrator interprets ``None`` as
        dashboard mode (no narrative).
        """
        from src.ai.task_llm import build_default_llm
        return build_default_llm()

    def run(self):
        """Drive the orchestrator on the worker thread."""
        try:
            self.progress.emit("Initializing critique…")
            llm = None
            if not self.force_dashboard and not get_ai_config().is_ai_disabled():
                # Analysis model: the Critique tab's picker → the
                # "Critique & analysis" task setting → (legacy) the plot
                # task model → the global default model.
                try:
                    from src.ai.task_llm import build_critique_llm
                    llm = build_critique_llm(self.model_spec)
                except Exception as e:
                    print(f"[critique] analysis model unavailable: {e}")
                    llm = None
                if llm is not None:
                    self.progress.emit(
                        f"Using {self._describe_llm(llm)} for analysis…")
                else:
                    llm = self._build_llm()
            if llm is None and not self.force_dashboard:
                self.progress.emit(
                    "No LLM configured — running dashboard mode.")
            if self.chapters and "scope" in self.chapters[0]:   # J.11: the other subprojects, when on
                from src.ai import subproject_uses; self.manuscript_context = subproject_uses.for_critique(self.project, self.chapters[0]["scope"], self.manuscript_context, llm, self.chapters)
            orchestrator = CritiqueOrchestrator(
                primary_llm=llm,
                project=self._project_proxy(),
                rag_provider=self.rag_provider,
                chapter_synopses=self.chapter_synopses,
            )

            def progress_cb(msg: str):
                self.progress.emit(msg)

            orchestrator.manuscript_override = self.manuscript_override
            orchestrator.plot_override = self.story_planning      # J.6: the critiqued manuscript's plot
            if self.chapters:
                from src.ai.writer_voice import project_voice
                orchestrator.writer_voice = project_voice(          # G.13: the scope's voice
                    self.project, None, "\n\n".join(c.get("text", "") for c in self.chapters),
                    **({"scope": self.chapters[0]["scope"] or None} if "scope" in self.chapters[0] else {}))
                if llm is not None and "scope" in self.chapters[0]:   # AI reading of the voice
                    from src.ai.voice_profile import ensure
                    from src.ai.voice_llm import for_critique   # V.6: Voice profiling model
                    ensure(orchestrator.writer_voice, self.project,
                           self.chapters[0]["scope"] or None, for_critique(llm), progress_cb)
            if self.chapters:
                from src.ai.critique_parts import run_in_parts   # report by report
                report = run_in_parts(
                    orchestrator, self.chapters, self.report_types, self.genre_key,
                    self.manuscript_context, self.critique_context, progress_cb,
                    on_part=self.partial.emit, stop=lambda: self.stop_requested,
                    project=self.project, model=self._describe_llm(llm) if llm else "",
                    extra={"scope_label": self.scope_label, "scope_id": self.scope_id,
                           "run_kind": self.run_kind})
            else:
                report = CritiqueReport(
                    chapters=[], genre=resolve_genre_profile(self.genre_key),
                    has_llm=llm is not None)
            report.scope_label = self.scope_label
            report.scope_id = self.scope_id
            report.run_kind = self.run_kind
            # Instant style-check counts per chapter (tracked across runs).
            try:
                from src.utils.style_checks import analyze_document, summarize
                report.style_stats = {
                    ch["title"]: summarize(analyze_document(ch.get("text", "")),
                                           len(ch.get("text", "").split()))
                    for ch in self.chapters}
            except Exception as e:
                print(f"[critique] style stats failed: {e}")
                report.style_stats = {}
            report.overdescribed = self._overdescription(
                llm, getattr(orchestrator, "writer_voice", None), progress_cb)
            if self.include_continuity and self.project is not None and not self.stop_requested:
                progress_cb("Checking continuity across the subprojects…")   # J.2
                from src.ai.continuity_analysis import ContinuityAnalyzer
                section = ContinuityAnalyzer(self.project, llm, progress_cb).run()
                words = sum(len((ch.content or "").split())
                            for _, ms in self.project.iter_manuscripts() for ch in ms.chapters)
                report.chapters.append(ChapterReport(
                    chapter_title="Across novellas", chapter_index=-1,
                    word_count=words, sections=[section]))
                report.overall_summary = (
                    (report.overall_summary.strip() + "\n\n" if self.chapters
                     and report.overall_summary else "")
                    + f"**Continuity across subprojects:** {section.summary}")   # J.2
            if self.chapters and "scope" in self.chapters[0]:   # J.11: a note resting on another subproject goes with the continuity notes
                from src.ai import subproject_uses; subproject_uses.route_notes(report, self.project, self.chapters[0]["scope"]) if subproject_uses.sc.HEADING in (self.manuscript_context or "") else None
            report.promise_results = []
            if self.include_promise_check and llm is not None and self.project is not None:
                report.promise_results = self._run_promise_checks(llm, progress_cb)
            report.stopped = bool(getattr(report, "stopped", False) or self.stop_requested)
            if self.chapters and not report.stopped:
                from src.ai.critique_parts import finished as parts_finished
                parts_finished(self.project, report)       # nothing left to resume
            self.progress.emit("Stopped." if report.stopped else "Complete.")
            self.finished.emit(report)
        except Exception as e:  # pragma: no cover — defensive
            self.error.emit(str(e))

    MAX_PROMISE_CHECK_CHAPTERS = 5
    # Chapters whose overly-descriptive candidates the model judges; the
    # rest get the word scan alone (one extra model call per chapter).
    MAX_OVERDESCRIPTION_AI_CHAPTERS = 5

    def _overdescription(self, llm, voice, progress_cb) -> Dict[str, Dict[str, Any]]:
        """Overly descriptive statements per chapter title."""
        from src.ai import overdescription as od
        out: Dict[str, Dict[str, Any]] = {}
        for i, ch in enumerate(self.chapters):
            text = ch.get("text", "") or ""
            use = llm if i < self.MAX_OVERDESCRIPTION_AI_CHAPTERS and not self.stop_requested \
                and not self.run_kind.startswith("analysis:") else None   # D.5: the scan only
            if use is not None:
                progress_cb(f"  {ch.get('title')}: overly descriptive statements…")
            try:
                review = od.review_chapter(text, use, voice)
            except Exception as e:
                print(f"[critique] overly-descriptive check failed for {ch.get('title')}: {e}")
                continue
            out[ch.get("title", "")] = {
                "id": ch.get("id", "") or "",
                "custom": ch.get("title") == "Custom Text",
                "used_ai": review.used_ai,
                "cleared": len(review.cleared),
                "flags": [f.to_dict() for f in review.flags],
            }
            if getattr(review, "note", ""):       # X.10: only when not all was read
                out[ch.get("title", "")]["note"] = review.note
        return out

    def _run_promise_checks(self, llm, progress_cb) -> list:
        """Promise / character-consistency check per chapter."""
        from src.ai.chapter_analysis_agent import PromiseChecker
        from src.ai.chat_actions import promise_check_inputs
        promises, characters, plot = promise_check_inputs(self.project)
        if not promises and not characters:
            return []
        checker = PromiseChecker(llm)
        results = []
        for ch in self.chapters[:self.MAX_PROMISE_CHECK_CHAPTERS]:
            if self.stop_requested:
                break
            progress_cb(f"  {ch.get('title')}: promise & consistency check…")
            try:
                results.append(checker.check_chapter(
                    chapter_content=ch.get("text", ""),
                    chapter_title=ch.get("title", ""),
                    promises=promises, characters=characters,
                    plot_outline=plot))
            except Exception as e:
                print(f"[critique] promise check failed for {ch.get('title')}: {e}")
        return results

    @staticmethod
    def _describe_llm(llm) -> str:
        hf = getattr(llm, "hf_config", None)
        name = (getattr(hf, "model_id", "") if hf else "") or getattr(llm, "model", "")
        return name or "the selected model"

    def _project_proxy(self):
        """Project handed to the orchestrator: the real one when available,
        else a stand-in carrying story_planning for promises lookup."""
        if self.project is not None:
            return self.project
        if self.story_planning is None:
            return None

        class _Proxy:
            pass
        proxy = _Proxy()
        proxy.story_planning = self.story_planning
        return proxy


class GraderWidget(QWidget):
    """Widget for comprehensive manuscript and chapter critique."""

    content_changed = pyqtSignal()
    go_to_line_requested = pyqtSignal(int)  # Emits line number to navigate to
    ask_about_suggestion = pyqtSignal(str, str, str, str)  # type, original_text, suggestion, explanation
    # chapter id ("" = the current chapter), chapter title, statement, offset in the chapter
    expand_statement_requested = pyqtSignal(str, str, str, int)
    create_canon_requested = pyqtSignal(str, dict)   # kind, fields (a new element or character)

    def __init__(self):
        """Initialize grader widget."""
        super().__init__()
        self.project: Optional['WriterProject'] = None
        self._project_path: str = ""
        self._current_chapter_text = ""
        self._current_chapter_title = ""
        self._worker: Optional[CritiqueWorker] = None
        self._last_report: Optional[CritiqueReport] = None
        self._metadata_store = get_critique_metadata_store()
        self._current_chapter_scope: Optional[str] = None
        self._content_provider: Optional[callable] = None  # Callback to get fresh content
        self._init_ui()
        from src.ui import analysis_menu; analysis_menu.install(self)   # D.5: analysis reports
        # Auto-sync genre dropdown from the Style/Genre free-text
        # field — typing "hard-boiled noir" auto-selects Thriller, etc.
        self.style_edit.editingFinished.connect(self._sync_genre_from_style)
        # Set initial scope visibility (Single chapter is the default).
        self._on_scope_changed()

    def _init_ui(self):
        """Initialize user interface."""
        # Main scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        # U.3a: what cannot narrow further scrolls sideways, never cut off
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # Header
        header = QLabel("Writing Critique & Reports")
        header.setStyleSheet("font-size: 18px; font-weight: bold; padding: 5px;")
        self.setStyleSheet(plain_look(size=13, pad="8px 16px"))     # D.8: one main button, the rest plain
        layout.addWidget(header)

        description = QLabel(
            "Pick a scope (one chapter, several, or the whole manuscript), "
            "choose which reports to run, and the critique engine produces "
            "an embellished narrative report when an LLM is configured — "
            "or a metrics dashboard when one isn't."
        )
        description.setWordWrap(True)
        from src.ui.kind_words import app_text; app_text(description)   # F.15: the kind's words
        description.setStyleSheet(text_style("ink_soft", extra="padding: 5px;"))
        layout.addWidget(description)

        # ── Scope ────────────────────────────────────────────────
        scope_group = QGroupBox("Scope")
        scope_outer = QVBoxLayout()
        scope_radio_row = QHBoxLayout()
        self.scope_radio_group = QButtonGroup(self)
        self.scope_single_radio = QRadioButton("Current chapter")
        self.scope_multi_radio = QRadioButton("Selected chapters")
        self.scope_manuscript_radio = QRadioButton("Full manuscript")
        self.scope_custom_radio = QRadioButton("Custom text")
        self.scope_single_radio.setChecked(True)
        for i, rb in enumerate([
            self.scope_single_radio, self.scope_multi_radio,
            self.scope_manuscript_radio, self.scope_custom_radio,
        ]):
            self.scope_radio_group.addButton(rb, i)
            rb.toggled.connect(self._on_scope_changed)
            scope_radio_row.addWidget(rb)
        scope_radio_row.addStretch()
        scope_outer.addLayout(scope_radio_row)

        # Which manuscript "Selected chapters" and "Full manuscript" read
        # from (only shown when the project has novellas).
        self.manuscript_row = QWidget()
        manuscript_layout = QHBoxLayout(self.manuscript_row)
        manuscript_layout.setContentsMargins(0, 0, 0, 0)
        manuscript_layout.addWidget(QLabel("Manuscript:"))
        self.manuscript_combo = QComboBox()
        self.manuscript_combo.setToolTip(
            "The main manuscript or subproject to critique. Follows the one open "
            "in Write; pick another to critique it without switching.")
        self.manuscript_combo.currentIndexChanged.connect(self._on_manuscript_chosen)
        manuscript_layout.addWidget(self.manuscript_combo, 1)
        self.continuity_check = QCheckBox("Also check continuity across subprojects")   # J.2
        self.continuity_check.setToolTip(
            "Compare characters, facts and timeline across every manuscript in the project.")
        manuscript_layout.addWidget(self.continuity_check)
        self.manuscript_row.setVisible(False)
        scope_outer.addWidget(self.manuscript_row)

        # Current chapter info (for Single scope)
        self.chapter_info_label = QLabel("No chapter selected")
        self.chapter_info_label.setStyleSheet(text_style("ink_soft", italic=True, extra="padding: 5px;"))
        scope_outer.addWidget(self.chapter_info_label)

        # Multi-select chapter picker (for Selected chapters scope)
        self.chapter_picker = QListWidget()
        self.chapter_picker.setSelectionMode(
            QListWidget.SelectionMode.MultiSelection)
        self.chapter_picker.setMaximumHeight(140)
        self.chapter_picker.setVisible(False)
        scope_outer.addWidget(self.chapter_picker)

        # Custom-text fallback (for Custom text scope)
        self.custom_text_edit = QTextEdit()
        self.custom_text_edit.setPlaceholderText(
            "Paste text to critique here…")
        self.custom_text_edit.setMaximumHeight(150)
        self.custom_text_edit.setVisible(False)
        scope_outer.addWidget(self.custom_text_edit)

        # Manuscript info label (for Full manuscript scope)
        self.manuscript_info_label = QLabel("")
        self.manuscript_info_label.setStyleSheet(text_style("ink_soft", italic=True, extra="padding: 5px;"))
        self.manuscript_info_label.setVisible(False)
        scope_outer.addWidget(self.manuscript_info_label)

        scope_group.setLayout(scope_outer)
        layout.addWidget(scope_group)

        # ── Reports + Genre ──────────────────────────────────────
        reports_group = QGroupBox("Reports to run")
        reports_outer = QVBoxLayout()

        # Genre selector row
        genre_row = QHBoxLayout()
        genre_row.addWidget(QLabel("Genre profile:"))
        self.genre_combo = QComboBox()
        for key, profile in GENRE_PROFILES.items():
            self.genre_combo.addItem(profile.name, key)
        self.genre_combo.setToolTip(
            "Genre tunes pacing / voice / dialog thresholds. "
            "Auto-fills from the Style/Genre field below if it matches "
            "a known genre.")
        genre_row.addWidget(self.genre_combo)
        genre_row.addStretch()

        # Force-dashboard mode (skip the LLM even when one is configured)
        self.force_dashboard_check = QCheckBox("Dashboard only (skip LLM narrative)")
        self.force_dashboard_check.setToolTip(
            "Run the deterministic metrics+findings dashboard without "
            "calling the LLM, even if one is configured.")
        genre_row.addWidget(self.force_dashboard_check)
        reports_outer.addLayout(genre_row)

        # Analysis model — any trained (e.g. a critique model from the
        # training tool), local or cloud model. Stored as the
        # "Critique & analysis" task model so Settings stays in sync.
        model_row = QHBoxLayout()
        model_row.addWidget(QLabel("Analysis model:"))
        self.analysis_model_combo = QComboBox()
        self.analysis_model_combo.setToolTip(
            "Model used to write the reports. Pick a critique model you "
            "trained, any local MLX / HuggingFace "
            "model, or a cloud provider. Local models (e.g. Gemma) get "
            "compact, focused prompts automatically. Saved as the "
            "'Critique & analysis' task model in Settings.")
        self._analysis_model_state = None
        self._populate_analysis_model_combo()
        model_row.addWidget(self.analysis_model_combo, 1)
        # A tool button (a 32 px push button loses its "↻" to the app's padding).
        from PyQt6.QtWidgets import QStyle, QToolButton
        refresh_models_btn = QToolButton()
        refresh_models_btn.setText("↻")
        reload_icon = self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload)
        if not reload_icon.isNull():
            refresh_models_btn.setIcon(reload_icon)
        refresh_models_btn.setToolTip("Reload the model list (e.g. after training a new model)")
        refresh_models_btn.setAccessibleName("Reload the model list")
        refresh_models_btn.clicked.connect(self._populate_analysis_model_combo)
        model_row.addWidget(refresh_models_btn)
        reports_outer.addLayout(model_row)

        # Report-type checkbox grid
        reports_grid = QGridLayout()
        self.report_checkboxes: Dict[ReportType, QCheckBox] = {}
        report_items = [
            (ReportType.PACING, "Pacing", "Genre-aware sentence-rhythm analysis."),
            (ReportType.VOICE, "Writer's Voice", "Diction, syntax habits, voice consistency."),
            (ReportType.TENSION, "Tension & Stakes", "Moment-to-moment friction; what hangs over the chapter."),
            (ReportType.PLOT, "Plot & Promises", "What changes; promise tracking; structural concerns."),
            (ReportType.DIALOG, "Dialog", "Density, tag hygiene, voice differentiation, subtext."),
            (ReportType.STYLE, "Sentence Style", "Passive, adverbs, clichés, echoes, readability."),
            (ReportType.CANON, "Canon & Opportunities",
             "How well the chapter follows the project's characters and "
             "worldbuilding, and what canon elements it could draw on but doesn't."),
            (ReportType.GRAMMAR, "Grammar & Readability",
             "Spelling, grammar (LanguageTool), and hard-to-read paragraphs."),
            (ReportType.CHARACTER, "Character Analysis",
             "Compares each character's portrayal with their profile and arc: "
             "what's on track, what drifts, recommendations to stay on course, "
             "and profile updates to consider."),
            (ReportType.WORLDBUILDING, "Worldbuilding Analysis",
             "Finds new elements not in the Worldbuilding section, where the "
             "chapter matches canon, and where it differs."),
        ]
        for i, (rt, label, tooltip) in enumerate(report_items):
            cb = QCheckBox(label.replace("&", "&&"))   # a bare & is a shortcut marker
            cb.setChecked(True)
            cb.setToolTip(tooltip)
            self.report_checkboxes[rt] = cb
            reports_grid.addWidget(cb, i // 3, i % 3)
        reports_outer.addLayout(reports_grid)
        from src.ui import hook_report_ui; hook_report_ui.add_box(self, reports_grid)  # F.6
        from src.ui import claims_report_ui; claims_report_ui.add_box(self, reports_grid)  # F.8
        from src.ui import emotion_report_ui; emotion_report_ui.add_box(self, reports_grid)  # C.3

        # Select-all / clear shortcuts
        select_row = QHBoxLayout()
        all_btn = QPushButton("All")
        all_btn.setStyleSheet(plain_look())
        all_btn.clicked.connect(self._select_all_reports)
        none_btn = QPushButton("None")
        none_btn.setStyleSheet(plain_look())
        none_btn.clicked.connect(self._select_no_reports)
        select_row.addWidget(all_btn)
        select_row.addWidget(none_btn)
        select_row.addStretch()
        reports_outer.addLayout(select_row)

        reports_group.setLayout(reports_outer)
        layout.addWidget(reports_group)

        # Writing Context
        context_group = QGroupBox("Writing Context (helps AI understand your intent)")
        context_layout = QVBoxLayout()

        # Style
        style_row = QHBoxLayout()
        style_row.addWidget(QLabel("Style/Genre:"))
        self.style_edit = QLineEdit()
        self.style_edit.setPlaceholderText("e.g., literary fiction, hard-boiled noir, epic fantasy...")
        style_row.addWidget(self.style_edit)
        context_layout.addLayout(style_row)

        # Tone
        tone_row = QHBoxLayout()
        tone_row.addWidget(QLabel("Tone:"))
        self.tone_edit = QLineEdit()
        self.tone_edit.setPlaceholderText("e.g., dark and brooding, hopeful, tense...")
        tone_row.addWidget(self.tone_edit)
        context_layout.addLayout(tone_row)

        # Voice
        voice_row = QHBoxLayout()
        voice_row.addWidget(QLabel("Voice:"))
        self.voice_edit = QLineEdit()
        self.voice_edit.setPlaceholderText("e.g., first-person unreliable narrator, omniscient...")
        voice_row.addWidget(self.voice_edit)
        context_layout.addLayout(voice_row)

        # Plot goals
        context_layout.addWidget(QLabel("Plot Goals (what should this section accomplish):"))
        self.plot_edit = QTextEdit()
        self.plot_edit.setMaximumHeight(60)
        self.plot_edit.setPlaceholderText("e.g., introduce the antagonist, build tension before the climax...")
        context_layout.addWidget(self.plot_edit)

        # Characters
        context_layout.addWidget(QLabel("Key Characters:"))
        self.characters_edit = QTextEdit()
        self.characters_edit.setMaximumHeight(60)
        self.characters_edit.setPlaceholderText("e.g., Maya (protagonist, guarded), Jake (mentor, wise)...")
        context_layout.addWidget(self.characters_edit)

        # Worldbuilding
        context_layout.addWidget(QLabel("Worldbuilding Notes:"))
        self.worldbuilding_edit = QTextEdit()
        self.worldbuilding_edit.setMaximumHeight(60)
        self.worldbuilding_edit.setPlaceholderText("e.g., magic system rules, cultural norms...")
        context_layout.addWidget(self.worldbuilding_edit)

        # Additional instructions
        context_layout.addWidget(QLabel("Additional Instructions:"))
        self.additional_edit = QTextEdit()
        self.additional_edit.setMaximumHeight(60)
        self.additional_edit.setPlaceholderText("Any specific things to look for or ignore...")
        context_layout.addWidget(self.additional_edit)

        # Context scope and save/load controls
        context_controls_layout = QHBoxLayout()

        # Context scope selector
        scope_label = QLabel("Save to:")
        scope_label.setStyleSheet("font-size: 11px;")
        context_controls_layout.addWidget(scope_label)

        self.context_scope_combo = _app_text(QComboBox())          # F.15: the kind's words
        self.context_scope_combo.addItem("This Chapter", "chapter")
        self.context_scope_combo.addItem("Entire Project", "project")
        self.context_scope_combo.setToolTip("Choose where to save/load context from")
        self.context_scope_combo.setStyleSheet("font-size: 11px; min-width: 100px;")
        self.context_scope_combo.currentIndexChanged.connect(self._on_context_scope_changed)
        context_controls_layout.addWidget(self.context_scope_combo)

        context_controls_layout.addStretch()

        # Import from chapter planner button
        self.import_planner_btn = QPushButton("Import from Planner")
        self.import_planner_btn.setToolTip("Import tone, voice, style from this chapter's planner")
        self.import_planner_btn.clicked.connect(self._import_from_chapter_planner)
        self.import_planner_btn.setStyleSheet(plain_look(pad="5px 12px"))
        context_controls_layout.addWidget(self.import_planner_btn)

        self.save_context_btn = QPushButton("Save Context")
        self.save_context_btn.setToolTip("Save this context (persists across sessions)")
        self.save_context_btn.clicked.connect(self._save_context)
        self.save_context_btn.setStyleSheet(plain_look(size=13, pad="5px 15px"))
        context_controls_layout.addWidget(self.save_context_btn)

        self.load_context_btn = QPushButton("Load")
        self.load_context_btn.setToolTip("Load saved context")
        self.load_context_btn.clicked.connect(self._load_context)
        self.load_context_btn.setStyleSheet(plain_look(size=13, pad="5px 12px"))
        context_controls_layout.addWidget(self.load_context_btn)

        self.clear_context_btn = QPushButton("Clear")
        self.clear_context_btn.setToolTip("Clear all context fields")
        self.clear_context_btn.clicked.connect(self._clear_context_fields)
        context_controls_layout.addWidget(self.clear_context_btn)

        context_layout.addLayout(context_controls_layout)

        # Status label on its own row
        self.context_status_label = QLabel("")
        self.context_status_label.setStyleSheet(text_style("success_ink", 11, grey=True))
        context_layout.addWidget(self.context_status_label)

        context_group.setLayout(context_layout)
        layout.addWidget(context_group)
        from src.ui.scorecard_widget import install_scorecard        # the scorecard (2.1)
        self.scorecard = install_scorecard(self, layout, [scope_group, reports_group, context_group])

        # ── Run row ──────────────────────────────────────────────
        run_row = QHBoxLayout()
        run_row.addStretch()
        self.critique_btn = QPushButton("Run Critique")
        self.critique_btn.setStyleSheet(MAIN_BUTTON + "QPushButton { font-size: 14px; padding: 10px 22px; }")   # the main one (writer, D.8)
        self.critique_btn.setToolTip(
            "Run the selected reports across the chosen scope.")
        self.critique_btn.clicked.connect(self._run_reports)
        run_row.addWidget(self.critique_btn)
        layout.addLayout(run_row)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(text_style("ink_soft", italic=True))
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        # ── Results: tabbed ──────────────────────────────────────
        results_group = QGroupBox("Critique Results")
        results_layout = QVBoxLayout()

        self.results_tabs = QTabWidget()
        self.results_tabs.setMinimumHeight(360)
        self.results_tabs.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # The Summary tab is permanent; per-report tabs are added on
        # each run.
        self._summary_browser = QTextBrowser()
        self._summary_browser.setOpenExternalLinks(False)
        self._summary_browser.setOpenLinks(False)
        self._summary_browser.anchorClicked.connect(self._handle_link_click)
        self._summary_browser.setHtml(
            f"<p style='color:{PALETTE['ink_soft']}'>No critique run yet. Pick a scope, "
            "select reports, and click <b>Run Critique</b>.</p>")
        self.results_tabs.addTab(self._summary_browser, "Summary")
        # Backwards-compat alias used by older helpers (e.g. _quick_stats).
        self.results_display = self._summary_browser
        results_layout.addWidget(self.results_tabs)

        # Export and save/load buttons
        export_layout = QHBoxLayout()

        # Save/Load critique buttons on the left
        self.save_critique_btn = QPushButton("Save Critique")
        self.save_critique_btn.setToolTip("Save this critique to work on later")
        self.save_critique_btn.clicked.connect(self._save_critique_results)
        self.save_critique_btn.setEnabled(False)
        self.save_critique_btn.setStyleSheet(plain_look(size=13, pad="6px 12px"))
        export_layout.addWidget(self.save_critique_btn)

        self.load_critique_btn = QPushButton("Load Critique")
        self.load_critique_btn.setToolTip("Load a previously saved critique")
        self.load_critique_btn.clicked.connect(self._load_critique_results)
        self.load_critique_btn.setStyleSheet(plain_look(size=13, pad="6px 12px"))
        export_layout.addWidget(self.load_critique_btn)

        # Saved critique indicator
        self.saved_critique_label = QLabel("")
        self.saved_critique_label.setStyleSheet(text_style("ink_soft", 11))
        export_layout.addWidget(self.saved_critique_label)

        export_layout.addStretch()

        self.export_btn = QPushButton("Export to File")
        self.export_btn.setToolTip("Export critique as markdown file")
        self.export_btn.clicked.connect(self._export_critique)
        self.export_btn.setEnabled(False)
        export_layout.addWidget(self.export_btn)
        from src.ui import revise_entry; revise_entry.button(self, export_layout)   # A.35

        results_layout.addLayout(export_layout)
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)

        layout.addStretch()
        from src.ui import revise_look; revise_look.critique_page(self, header, description)  # N.8
        scroll.setWidget(container)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def set_project(self, project: 'WriterProject'):
        """Set the project for accessing chapters."""
        self.project = project
        # Store project path for metadata storage
        # WriterProject uses 'project_path' to store the path to project.json
        if project and hasattr(project, 'project_path') and project.project_path:
            self._project_path = str(project.project_path)
        else:
            self._project_path = ""
        # Refresh chapter picker and manuscript info so the multi /
        # manuscript scopes are immediately usable.
        self.refresh_manuscripts(follow_active=True)
        from src.ui import kind_checks_ui; kind_checks_ui.follow_reports(self)  # F.2

    # ── Manuscripts (main + novellas) ─────────────────────────────

    def _active_scope(self) -> Optional[str]:
        return getattr(self.project, "active_subproject_id", None) or None

    def _selected_scope(self) -> Optional[str]:
        """Manuscript chosen for multi-chapter runs (None = main)."""
        if not getattr(self.project, "subprojects", None):
            return self._active_scope()
        return self.manuscript_combo.currentData() or None

    def _selected_manuscript(self):
        if not self.project:
            return None
        if not getattr(self.project, "subprojects", None):
            return self.project.manuscript
        return self.project.get_manuscript_for(self._selected_scope())

    def refresh_manuscripts(self, follow_active: bool = False) -> None:
        """Re-read the project's manuscripts after a switch, new novella,
        rename, drop or move. A choice that no longer exists falls back
        to the manuscript open in Write."""
        combo = self.manuscript_combo
        active = self._active_scope() or ""
        previous = combo.currentData()
        wanted = active if (follow_active or previous is None) else previous
        combo.blockSignals(True)
        combo.clear()
        if getattr(self.project, "subprojects", None):
            combo.addItem(self.project.scope_label(None), "")
            for sp in self.project.subprojects:
                combo.addItem(sp.name, sp.id)
        index = combo.findData(wanted)
        combo.setCurrentIndex(index if index >= 0 else combo.findData(active))
        combo.blockSignals(False)
        self._update_manuscript_row()
        self._populate_chapter_list()
        self.scorecard.set_project(self.project)

    def _on_manuscript_chosen(self, _index: int = 0) -> None:
        self._update_manuscript_row()
        self._populate_chapter_list()

    def _update_manuscript_row(self) -> None:
        multi = self.scope_multi_radio.isChecked()
        whole = self.scope_manuscript_radio.isChecked()
        self.manuscript_row.setVisible(
            bool(getattr(self.project, "subprojects", None)) and (multi or whole))
        self.continuity_check.setVisible(whole and self._has_continuity_content())

    def _has_continuity_content(self) -> bool:
        if not getattr(self.project, "subprojects", None):
            return False
        from src.ai.continuity_analysis import has_cross_manuscript_content
        return has_cross_manuscript_content(self.project)

    @staticmethod
    def _store_key(title: str, scope: Optional[str]) -> str:
        """Saved notes and critiques are stored by title; novellas repeat
        titles like "Chapter 1", so theirs carry the novella id."""
        return f"{scope}::{title}" if scope else title

    def _main_chapter_titles(self) -> set:
        if not getattr(self.project, "subprojects", None):
            return set()
        return {c.title for c in self.project.get_main_manuscript().chapters}

    def _context_lookup_keys(self) -> List[str]:
        """Keys for the open chapter's notes. Notes saved before the novella
        keys, or before a chapter moved, sit under the bare title."""
        title, scope = self._current_chapter_title, self._current_chapter_scope
        keys = [self._store_key(title, scope)]
        if scope and title not in self._main_chapter_titles():
            keys.append(title)
        return keys

    def _get_saved_chapter_context(self) -> Optional[Dict[str, Any]]:
        for key in self._context_lookup_keys():
            saved = self._metadata_store.get_context(self._project_path, key)
            if saved and "context" in saved:
                return saved
        return None

    def _sync_genre_from_style(self):
        """Update the Genre dropdown when the Style/Genre field changes.

        Uses ``resolve_genre_profile`` so common synonyms ("hard-boiled
        noir" → thriller, "epic fantasy" → fantasy) auto-select the
        right profile. Leaves the dropdown alone if the user has
        already picked something more specific than what the text
        resolves to.
        """
        text = self.style_edit.text().strip()
        if not text:
            return
        profile = resolve_genre_profile(text)
        idx = self.genre_combo.findData(profile.key)
        if idx >= 0:
            self.genre_combo.setCurrentIndex(idx)

    def set_current_chapter(self, text: str, title: str):
        """Set the current chapter content for critique."""
        # Save context for previous chapter if it had content
        # (Auto-save when switching chapters)
        if self._current_chapter_title and self._has_context_content():
            self._save_chapter_context(silent=True)

        self._current_chapter_text = text
        self._current_chapter_title = title
        self._current_chapter_scope = self._active_scope()
        word_count = len(text.split()) if text else 0
        self.chapter_info_label.setText(_say("Chapter: ") + f"{title} ({word_count:,} words)")

        # Load saved context for this chapter
        self._load_chapter_context()

    def _build_manuscript_context(self, manuscript=None) -> tuple:
        """Build manuscript_context string and chapter_synopsis from the current project.

        Returns:
            (manuscript_context, chapter_synopsis) — both strings, may be empty.
        """
        if not self.project:
            return "", ""

        context_parts = []
        chapter_synopsis = ""

        from src.models import plot_reading; sp = plot_reading.plot_of_manuscript(self.project, manuscript, marked=True)   # J.6, J.7
        if sp.main_plot:
            context_parts.append(f"Main Plot: {sp.main_plot[:400]}")
        if sp.themes:
            context_parts.append(f"Themes: {', '.join(sp.themes[:6])}")
        if sp.subplots:
            context_parts.append(f"Subplots: {', '.join(s.title for s in sp.subplots[:5])}")
        if hasattr(sp, 'promises') and sp.promises:
            lines = [f"- {p.title}: {p.description[:100]}" for p in sp.promises[:5]]
            context_parts.append("Story Promises:\n" + "\n".join(lines))

        if self.project.characters:
            char_lines = []
            for c in self.project.characters[:12]:
                line = f"- {c.name} ({c.character_type})"
                if c.personality:
                    line += f": {c.personality[:100]}"
                char_lines.append(line)
            context_parts.append("Characters:\n" + "\n".join(char_lines))

        # The open chapter's place in the book; a critique of another
        # manuscript may merely share its title.
        if self.project.manuscript and self.project.manuscript.chapters and (
                manuscript is None or manuscript is self.project.manuscript):
            total = len(self.project.manuscript.chapters)
            for i, ch in enumerate(self.project.manuscript.chapters):
                if ch.title == self._current_chapter_title:
                    context_parts.append(f"Chapter {i + 1} of {total} in the manuscript")
                    if i > 0:
                        context_parts.append(
                            f"Previous chapter: \"{self.project.manuscript.chapters[i - 1].title}\""
                        )
                    if i < total - 1:
                        context_parts.append(
                            f"Next chapter: \"{self.project.manuscript.chapters[i + 1].title}\""
                        )
                    # Chapter synopsis from planning
                    if hasattr(ch, 'planning') and ch.planning:
                        if ch.planning.description:
                            chapter_synopsis = ch.planning.description[:400]
                        elif ch.planning.outline:
                            chapter_synopsis = ch.planning.outline[:400]
                    break

        # Heuristic synopsis if no planning data
        if not chapter_synopsis and self._current_chapter_text:
            paras = [p.strip() for p in self._current_chapter_text.split('\n\n') if p.strip()]
            if paras:
                chapter_synopsis = paras[0][:300]
                if len(paras) > 1:
                    chapter_synopsis += f" …{paras[-1][:200]}"

        return "\n\n".join(context_parts), chapter_synopsis

    def set_content_provider(self, provider: callable):
        """Set a callback to get fresh chapter content.

        The provider should return a tuple of (content: str, title: str).
        """
        self._content_provider = provider

    def _refresh_content(self):
        """Refresh chapter content from the manuscript editor.

        This ensures we're always critiquing the latest content,
        even if the user edited after switching to this tab.
        """
        if self._content_provider is not None:
            try:
                content, title = self._content_provider()
                if content:  # Only update if we got content
                    self._current_chapter_text = content
                    self._current_chapter_title = title
                    word_count = len(content.split())
                    self.chapter_info_label.setText(_say("Chapter: ") + f"{title} ({word_count:,} words)")
            except Exception as e:
                print(f"Error refreshing content: {e}")

    def _on_scope_changed(self, _checked: bool = False):
        """Show/hide scope-dependent inputs based on the selected radio.

        Single → chapter-info label only.
        Selected chapters → multi-select chapter picker.
        Full manuscript → manuscript info label.
        Custom text → free-text editor.
        """
        is_single = self.scope_single_radio.isChecked()
        is_multi = self.scope_multi_radio.isChecked()
        is_manu = self.scope_manuscript_radio.isChecked()
        is_custom = self.scope_custom_radio.isChecked()
        self.chapter_info_label.setVisible(is_single)
        self.chapter_picker.setVisible(is_multi)
        self.custom_text_edit.setVisible(is_custom)
        self.manuscript_info_label.setVisible(is_manu)
        self._update_manuscript_row()
        if is_multi or is_manu:
            self._populate_chapter_list()

    # Reports for a manuscript-wide critique from the chat: the
    # structural ones (every report × every chapter would be very slow).
    CHAT_MANUSCRIPT_REPORTS = ("pacing", "tension", "plot", "character", "worldbuilding")

    def run_critique_for_chat(self, scope: str, on_done, on_progress=None) -> Optional[str]:
        """Run an overall critique on behalf of the AI chat.

        ``scope`` is "chapter" (current chapter, every report) or
        "manuscript" (all chapters, structural reports). Runs the promise
        / character-consistency check too. The finished report is shown
        in this tab as usual (so it can be rated) and handed to
        ``on_done(report, error)``. Returns an error string instead of
        starting when there's nothing to critique or a run is in progress.
        """
        if getattr(self, "_worker", None) is not None and self._worker.isRunning():
            return "A critique is already running — wait for it to finish."
        if scope in ("manuscript", "continuity"):
            from src.ai.continuity_analysis import has_cross_manuscript_content
            active = getattr(self.project, "active_subproject_id", None)
            continuity = (scope == "continuity" or active is None) and \
                has_cross_manuscript_content(self.project)
            if scope == "continuity" and not continuity:
                return ("Continuity across subprojects needs at least two subprojects "
                        "with text.")   # J.2
            types = ([] if scope == "continuity" else
                     [rt for rt in self.report_checkboxes
                      if rt.value in self.CHAT_MANUSCRIPT_REPORTS])
            return self.run_manuscript_critique(
                active, include_continuity=continuity, report_types=types,
                confirm=False, on_done=on_done, on_progress=on_progress)
        else:
            self.scope_single_radio.setChecked(True)
            from src.ui import kind_checks_ui; wanted = kind_checks_ui.chat_reports(self)  # F.2
        chapters = self._get_chapters_for_run()
        if not chapters:
            return ("There's no chapter text to critique yet." if scope != "manuscript"
                    else "The manuscript has no chapter text to critique yet.")
        report_types = [rt for rt in self.report_checkboxes if rt in wanted]
        self._start_critique(chapters, report_types, include_promise_check=True,
                             on_done=on_done, on_progress=on_progress)
        return None

    def run_manuscript_critique(self, scope: Optional[str], include_continuity: bool = False,
                                report_types=None, confirm: bool = True,
                                on_done=None, on_progress=None,
                                promise_check: bool = True) -> Optional[str]:
        """Critique a whole manuscript — the main one (``scope=None``) or a
        novella (its subproject id) — optionally with the cross-novella
        continuity analysis. ``report_types`` defaults to the reports
        ticked in this tab. Returns an error string instead of starting."""
        if not self.project:
            return "Open a project first."
        if getattr(self, "_worker", None) is not None and self._worker.isRunning():
            return "A critique is already running — wait for it to finish."
        ms = self.project.get_manuscript_for(scope)
        if ms is None:
            return "That manuscript no longer exists."
        label = self.project.scope_label(scope)
        chapters = []
        for idx, ch in enumerate(ms.chapters):
            content = ch.content or ""
            if not content and self._project_path:
                try:
                    from pathlib import Path
                    ch.load_content_from_file(Path(self._project_path).parent)
                    content = ch.content or ""
                except Exception:
                    pass
            if content.strip():
                chapters.append({"title": ch.title or f"Chapter {ch.number}",
                                 "text": content, "index": idx, "scope": scope})
        if report_types is None:
            report_types = [rt for rt, cb in self.report_checkboxes.items() if cb.isChecked()]
            if not report_types and not include_continuity:
                return "Select at least one report in the Critique tab."
        if not chapters or not report_types:
            # No text, or a continuity-only run (report_types=[]).
            report_types, chapters = [], []
        if not chapters and not include_continuity:
            return f"“{label}” has no chapter text to critique yet."
        if confirm:
            calls = len(chapters) * len(report_types)
            what = (f"{len(chapters)} chapter(s) × {len(report_types)} report(s) "
                    f"(about {calls} model calls)" if chapters else "")
            if include_continuity:
                what += (" plus " if what else "") + "continuity across the subprojects"   # J.2
            reply = QMessageBox.question(
                self, "Critique manuscript",
                f"Critique “{label}”: {what}.\n\nThis can take a while, especially with "
                f"a local model. The reports to run are the ones ticked in the Critique "
                f"tab. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes)
            if reply != QMessageBox.StandardButton.Yes:
                return ""
        run_kind = ("continuity" if not chapters else
                    "manuscript+continuity" if include_continuity else "manuscript")
        self._start_critique(chapters, report_types,
                             include_promise_check=promise_check and bool(chapters),
                             on_done=on_done, on_progress=on_progress,
                             manuscript_override=ms, include_continuity=include_continuity,
                             scope_label=label + (" + continuity across novellas"
                                                  if include_continuity and chapters else
                                                  "" if chapters else
                                                  " — continuity across novellas"),
                             scope_id=scope if chapters else None, run_kind=run_kind)
        return None

    def _populate_analysis_model_combo(self) -> None:
        combo = self.analysis_model_combo
        try:
            from src.config.creativeos_config import get_creativeos_config
            from src.ui.per_task_model_picker import (
                populate_task_combo, attach_custom_handler,
            )
            combo.blockSignals(True)
            try:
                combo.currentIndexChanged.disconnect()
            except TypeError:
                pass
            current = get_creativeos_config().get("model_for_critique", "") or ""
            self._analysis_model_state = populate_task_combo(combo, current)
            combo.setMinimumWidth(240)
            combo.currentIndexChanged.connect(
                attach_custom_handler(self._analysis_model_state, self))
            combo.currentIndexChanged.connect(self._on_analysis_model_changed)
        except Exception as e:
            print(f"[critique] model picker unavailable: {e}")
            self._analysis_model_state = None
            combo.clear()
            combo.addItem("(default — use global model)", "")
        finally:
            combo.blockSignals(False)

    def _analysis_model_spec(self) -> str:
        if not self._analysis_model_state:
            return ""
        from src.ui.per_task_model_picker import read_task_combo_spec
        return read_task_combo_spec(self._analysis_model_state)

    def _on_analysis_model_changed(self, _idx: int = 0) -> None:
        spec = self._analysis_model_spec()
        if spec == "__custom__":
            return
        try:
            from src.config.creativeos_config import get_creativeos_config
            cfg = get_creativeos_config()
            if (cfg.get("model_for_critique", "") or "") != spec:
                cfg.set("model_for_critique", spec)
                cfg.save()
        except Exception as e:
            print(f"[critique] could not save analysis model: {e}")

    def _select_all_reports(self):
        for cb in self.report_checkboxes.values():
            cb.setChecked(True)

    def _select_no_reports(self):
        for cb in self.report_checkboxes.values():
            cb.setChecked(False)

    def _populate_chapter_list(self):
        """Refresh the chapter picker + manuscript info from the current project."""
        scope = self._selected_scope()
        same_manuscript = scope == getattr(self, "_picker_scope", scope)
        ticked = ({self.chapter_picker.item(i).data(Qt.ItemDataRole.UserRole + 1)
                   for i in range(self.chapter_picker.count())
                   if self.chapter_picker.item(i).isSelected()}
                  if same_manuscript else set())
        self._picker_scope = scope
        self.chapter_picker.clear()
        manuscript = self._selected_manuscript()
        if manuscript is None or not manuscript.chapters:
            self.manuscript_info_label.setText(
                f"“{self.project.scope_label(scope)}” has no chapters yet."
                if getattr(self.project, "subprojects", None)
                else "No chapters loaded for this project.")
            return
        chapters = manuscript.chapters
        open_here = scope == self._current_chapter_scope and not ticked
        total_words = 0
        for i, ch in enumerate(chapters):
            wc = ch.word_count or len((ch.content or "").split())
            total_words += wc
            label = f"{ch.number:02d}. {ch.title} ({wc:,} words)"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, i)  # index in chapters
            item.setData(Qt.ItemDataRole.UserRole + 1, ch.id)
            self.chapter_picker.addItem(item)
            # Pre-select the current chapter when first populating
            if ch.id in ticked or (open_here and self._current_chapter_title
                                   and ch.title == self._current_chapter_title):
                item.setSelected(True)
        prefix = (f"“{self.project.scope_label(scope)}”: "
                  if getattr(self.project, "subprojects", None) else "")
        self.manuscript_info_label.setText(
            f"{prefix}{len(chapters)} chapter(s), {total_words:,} words total. "
            "Reports run chapter by chapter.")

    def _get_chapters_for_run(self) -> List[Dict[str, Any]]:
        """Return [{title, text, index}] based on the selected scope."""
        # Pull the latest content for the current chapter
        if (self.scope_single_radio.isChecked()
                or self.scope_custom_radio.isChecked()):
            self._refresh_content()

        if self.scope_custom_radio.isChecked():
            text = self.custom_text_edit.toPlainText().strip()
            if not text:
                return []
            return [{"title": "Custom Text", "text": text, "index": 0}]

        if self.scope_single_radio.isChecked():
            if not self._current_chapter_text:
                return []
            return [{
                "title": self._current_chapter_title or "Current Chapter",
                "text": self._current_chapter_text,
                "index": 0,
                "scope": self._active_scope(),
            }]

        manuscript = self._selected_manuscript()
        if manuscript is None or not manuscript.chapters:
            return []
        chapters = manuscript.chapters
        scope = self._selected_scope()

        if self.scope_manuscript_radio.isChecked():
            indices = list(range(len(chapters)))
        else:  # scope_multi_radio
            indices = []
            for i in range(self.chapter_picker.count()):
                item = self.chapter_picker.item(i)
                if item.isSelected():
                    indices.append(item.data(Qt.ItemDataRole.UserRole))

        results: List[Dict[str, Any]] = []
        for idx in indices:
            if 0 <= idx < len(chapters):
                ch = chapters[idx]
                content = ch.content or ""
                # Fall back to disk if content wasn't preloaded.
                if not content and self._project_path:
                    try:
                        from pathlib import Path
                        proj_dir = Path(self._project_path).parent
                        ch.load_content_from_file(proj_dir)
                        content = ch.content or ""
                    except Exception as e:
                        print(f"[critique] failed to load content for "
                              f"{ch.title}: {e}")
                if content.strip():
                    results.append({
                        "title": ch.title or f"Chapter {ch.number}",
                        "text": content,
                        "index": idx,
                        "scope": scope,
                        "id": getattr(ch, "id", ""),
                    })
        return results

    def _collect_critique_context(self) -> Optional[CritiqueContext]:
        """Gather the context fields into a CritiqueContext object."""
        ctx = CritiqueContext(
            style=self.style_edit.text().strip(),
            tone=self.tone_edit.text().strip(),
            voice=self.voice_edit.text().strip(),
            plot_goals=self.plot_edit.toPlainText().strip(),
            characters=self.characters_edit.toPlainText().strip(),
            worldbuilding=self.worldbuilding_edit.toPlainText().strip(),
            additional_instructions=self.additional_edit.toPlainText().strip(),
        )
        # All-empty → return None so the agent skips the AUTHOR CONTEXT
        # block in prompts.
        if not any([
            ctx.style, ctx.tone, ctx.voice, ctx.plot_goals, ctx.characters,
            ctx.worldbuilding, ctx.additional_instructions,
        ]):
            return None
        return ctx

    def _make_rag_provider(self, scope: Optional[str] = None):
        """Build a RAG provider callable bound to the main window's RAG.

        Returns ``(query, source_types, hops=1) → str`` or ``None`` if
        RAG isn't available. The orchestrator calls this once per
        chapter per report so the model only sees report-relevant
        chunks. Graph-neighbor expansion is enabled by default so a
        character/subplot primary result pulls in its connected
        worldbuilding / plot / character neighbors — the cross-type
        "and worldbuilding elements" context that report writers need
        but that the source_types filter alone doesn't provide.
        """
        try:
            mw = self.window()
            from src.ai import retrieval
            if mw is not None and hasattr(mw, "_rag_system") and not retrieval.OLD_WAY:
                from src.ai.retrieval import sites; return sites.critique(mw, scope)   # X.4: one way in; its own chapter held, nothing later
            if mw is not None and hasattr(mw, "_rag_top_chunks_per_type"):
                return lambda query, source_types, hops=1: (
                    mw._rag_top_chunks_per_type(
                        query=query,
                        source_types=source_types,
                        top_k=6,
                        max_chars_per_chunk=600,
                        max_total_chars=2500,
                        expand_neighbors=True,
                        hops=hops,
                        **({} if scope is None else {"chapter_scope": scope}),
                    )
                )
        except Exception as e:
            print(f"[critique] RAG provider unavailable: {e}")
        return None

    def _build_chapter_synopses(self, manuscript=None) -> Dict[str, str]:
        """Map chapter title → planning synopsis for PlotAnalyzer."""
        synopses: Dict[str, str] = {}
        manuscript = manuscript or (self.project.manuscript if self.project else None)
        if not manuscript:
            return synopses
        for ch in manuscript.chapters:
            if hasattr(ch, "planning") and ch.planning:
                if ch.planning.description:
                    synopses[ch.title] = ch.planning.description[:400]
                elif ch.planning.outline:
                    synopses[ch.title] = ch.planning.outline[:400]
        return synopses

    def _run_reports(self):
        """Entry point for the new Reports flow."""
        chapters = self._get_chapters_for_run()
        if not chapters:
            QMessageBox.warning(
                self, "Nothing to critique",
                "No content found for the selected scope. Choose a "
                "chapter, select chapters from the picker, or paste "
                "custom text.")
            return
        report_types = [
            rt for rt, cb in self.report_checkboxes.items()
            if cb.isChecked()
        ]
        if not report_types:
            QMessageBox.warning(
                self, "No reports selected",
                "Select at least one report to run.")
            return
        if self.scope_manuscript_radio.isChecked() and self.project:
            error = self.run_manuscript_critique(
                self._selected_scope(),
                include_continuity=(self.continuity_check.isChecked()
                                    and self._has_continuity_content()),
                report_types=report_types, confirm=False, promise_check=False)
            if error:
                QMessageBox.warning(self, "Critique", error)
            return
        self._start_critique(chapters, report_types)

    def _start_critique(self, chapters, report_types, include_promise_check: bool = False,
                        on_done=None, on_progress=None, manuscript_override=None,
                        include_continuity: bool = False, scope_label: str = "",
                        scope_id: Optional[str] = None, run_kind: str = "") -> None:
        """Start the critique worker (shared by the button and the chat)."""
        critique_context = self._collect_critique_context()
        # Chapters know their manuscript; pasted custom text has none.
        first = chapters[0] if chapters else {}
        in_manuscript = "scope" in first and self.project is not None
        if in_manuscript:
            scope_id = first["scope"]
            has_novellas = bool(getattr(self.project, "subprojects", None))
            if manuscript_override is None and has_novellas:
                manuscript_override = self.project.get_manuscript_for(scope_id)
            if not scope_label and has_novellas:
                scope_label = self.project.scope_label(scope_id)
        ms_context, _ = self._build_manuscript_context(manuscript_override)
        chapter_synopses = self._build_chapter_synopses(manuscript_override)
        rag_provider = self._make_rag_provider(
            (scope_id or "") if in_manuscript and getattr(self.project, "subprojects", None)
            else None)
        # Genre key — prefer the dropdown selection; the dropdown is
        # auto-synced from the Style/Genre field elsewhere.
        genre_key = self.genre_combo.currentData() or "default"

        # Show progress, lock the run button.
        self.progress_bar.setVisible(True)
        self.status_label.setVisible(True)
        self.status_label.setText("Starting critique…")

        from src.models import plot_reading               # J.6: the critiqued manuscript's plot
        story_planning = ((plot_reading.plot_for(self.project, scope_id, marked=True) if in_manuscript
                           else self.project.story_planning) if self.project else None)   # J.7: linked, marked

        self._worker = CritiqueWorker(
            chapters=chapters,
            report_types=report_types,
            genre_key=genre_key,
            critique_context=critique_context,
            manuscript_context=ms_context,
            chapter_synopses=chapter_synopses,
            story_planning=story_planning,
            rag_provider=rag_provider,
            force_dashboard=self.force_dashboard_check.isChecked(),
            project=self.project,
            model_spec=self._analysis_model_spec(),
            include_promise_check=include_promise_check,
            manuscript_override=manuscript_override,
            include_continuity=include_continuity,
            scope_label=scope_label,
            scope_id=scope_id,
            run_kind=run_kind,
        )
        self._worker.finished.connect(self._on_critique_finished)
        self._worker.error.connect(self._on_critique_error)
        self._worker.progress.connect(self._on_critique_progress)
        self._chat_run = on_done is not None
        if on_done is not None:
            def _safe(report, err):
                # An exception escaping a Qt slot aborts the process
                # (PyQt6) — report it instead.
                try:
                    on_done(report, err)
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    try:
                        on_done(None, f"internal error while presenting results: {e}")
                    except Exception:
                        pass
            self._worker.finished.connect(lambda report: _safe(report, None))
            self._worker.error.connect(lambda err: _safe(None, err))
        if on_progress is not None:
            self._worker.progress.connect(on_progress)
        from src.ui.critique_live import watch_run     # results as ready; Stop
        watch_run(self, self._worker)
        self._worker.start()

    def _on_critique_progress(self, message: str):
        """Handle progress updates."""
        self.status_label.setText(message)

    def _on_critique_finished(self, result):
        """Handle CritiqueReport arrival from the worker."""
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)
        self.critique_btn.setEnabled(True)
        if not isinstance(result, CritiqueReport):
            QMessageBox.warning(
                self, "Critique",
                "Unexpected result shape from critique worker.")
            return
        self._last_report = result
        # Compare with the previous critique of the same scope.
        result.progress = None
        if self.project is not None and not getattr(result, "stopped", False):
            try:
                from src.data.critique_history import record
                result.progress = record(self.project, result)
            except Exception as e:
                print(f"[critique-history] {e}")
            try:                                                    # A.28: the notes kept
                from src.ai import revise_notes; revise_notes.keep(self.project, result)
            except Exception as e:                                  # noqa: BLE001
                print(f"[revise notes] {e}")
        self._render_critique_report(result)
        self.save_critique_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        self.saved_critique_label.setText("")

    def _on_critique_error(self, error: str):
        """Handle worker error."""
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)
        self.critique_btn.setEnabled(True)
        if getattr(self, "_chat_run", False):
            return  # the AI chat reports the error itself
        QMessageBox.critical(
            self, "Critique Failed",
            f"Failed to generate critique:\n\n{error}")

    # ── Report rendering ─────────────────────────────────────────

    REPORT_TAB_LABELS = {
        ReportType.PACING: "Pacing",
        ReportType.VOICE: "Voice",
        ReportType.TENSION: "Tension",
        ReportType.PLOT: "Plot",
        ReportType.DIALOG: "Dialog",
        ReportType.STYLE: "Style",
        ReportType.CANON: "Canon",
        ReportType.GRAMMAR: "Grammar",
        ReportType.CHARACTER: "Characters",
        ReportType.WORLDBUILDING: "Worldbuilding",
        ReportType.CONTINUITY: "Continuity",
    }

    REPORT_STYLE_BLOCK = f"""
    <style>
        body {{ font-family: -apple-system, sans-serif; }}
        h2 {{ color: {PALETTE['ink']}; margin-top: 14px; margin-bottom: 6px; }}
        h3 {{ color: {PALETTE['ink_soft']}; margin-top: 12px; margin-bottom: 4px; }}
        h4 {{ color: {PALETTE['ink_soft']}; margin: 8px 0 4px; font-size: 13px; }}
        .chapter-block {{ background:{PALETTE['surface_soft']}; border:1px solid {PALETTE['border']};
                         border-radius:6px; padding:10px 12px; margin:10px 0; }}
        .chapter-title {{ font-weight:600; color:{PALETTE['ink']}; font-size:14px; }}
        .chapter-meta {{ color:{PALETTE['ink_soft']}; font-size:11px; }}
        .summary {{ color:{PALETTE['ink']}; margin:6px 0; }}
        .narrative {{ color:{PALETTE['ink']}; margin:8px 0;
                     padding:10px; background:{PALETTE['surface']}; border-left:3px solid {PALETTE['primary']};
                     border-radius:4px; white-space:pre-wrap; }}
        .findings, .suggestions {{ margin:6px 0; }}
        .findings li {{ color:{word_ink('error_ink')}; margin:2px 0; }}
        .findings li.ok {{ color:{word_ink('success_ink')}; }}
        .suggestions li {{ color:{PALETTE['info_ink']}; margin:2px 0; }}
        .metric-table {{ font-size:12px; border-collapse:collapse; margin:6px 0; }}
        .metric-table td {{ padding:2px 8px; border-bottom:1px solid {PALETTE['surface_muted']}; }}
        .metric-table td:first-child {{ color:{PALETTE['ink_soft']}; }}
        .metric-table td:last-child {{ color:{PALETTE['ink']}; font-weight:500; }}
        .badge {{ display:inline-block; padding:2px 8px; border-radius:10px;
                 font-size:11px; font-weight:600; margin-right:6px; }}
        .badge-llm {{ background:{PALETTE['violet_tint']}; color:{PALETTE['violet_ink']}; }}
        .badge-dash {{ background:{PALETTE['warning_tint']}; color:{word_ink('warning_ink')}; }}
        .badge-genre {{ background:{PALETTE['info_tint']}; color:{PALETTE['info_ink']}; }}
        .empty {{ color:{PALETTE['ink_soft']}; padding:8px; }}
    </style>
    """

    def _clear_report_tabs(self):
        """Drop everything except the permanent Summary tab."""
        while self.results_tabs.count() > 1:
            self.results_tabs.removeTab(1)

    def _render_critique_report(self, report: CritiqueReport):
        """Render a CritiqueReport into the tabbed results pane.

        Each per-report tab gets the rendered HTML on top + a rating
        bar at the bottom so the author can mark the report excellent
        / good / poor / bad and save it to the training database.

        The Summary tab also gets its own rating bar — the overall
        narrative is independently rateable.
        """
        self._clear_report_tabs()
        from src.ui import revise_entry; revise_entry.refresh(self)   # A.35: one chapter's report
        # Rating state for the links inside the report tabs.
        self._section_uids: Dict[str, ReportSection] = {}
        self._section_uid_of: Dict[int, str] = {}
        self._report_tabs: Dict[ReportType, tuple] = {}
        self._item_ratings: Dict[str, Dict[str, str]] = {}
        self._part_ratings: Dict[str, Dict[str, str]] = {}
        self._section_ratings: Dict[str, str] = {}
        # Summary tab — rebuild it as a Widget so we can attach a
        # rating bar at the bottom alongside the existing browser.
        self._refresh_summary_tab(report)
        # Per-report tabs
        for rt in self.REPORT_TAB_LABELS.keys():
            sections = [
                s for c in report.chapters for s in c.sections
                if s.report_type == rt
            ]
            if not sections:
                continue
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            tab_layout.setContentsMargins(0, 0, 0, 0)
            tab_layout.setSpacing(4)

            for i, sec in enumerate(sections):
                uid = f"{rt.value}-{i}"
                self._section_uids[uid] = sec
                self._section_uid_of[id(sec)] = uid

            browser = QTextBrowser()
            browser.setOpenExternalLinks(False)
            browser.setOpenLinks(False)
            browser.anchorClicked.connect(self._handle_link_click)
            browser.setHtml(self._format_report_tab_html(rt, sections, report))
            tab_layout.addWidget(browser)

            # Per-report rating bar — captures the user's judgment of
            # this analysis specifically (so e.g. a great pacing report
            # but a weak voice report can be rated independently).
            # Chapters, parts and individual findings are rated with the
            # links inside the report.
            rating_bar = RatingBar(
                label=f"Rate this {self.REPORT_TAB_LABELS[rt]} report:",
                compact=False)
            # Bind the bar as a default arg — a plain closure would see
            # the loop's last bar and report status on the wrong tab.
            rating_bar.rated.connect(
                lambda value, rt=rt, sections=sections, report=report,
                rb=rating_bar:
                    self._persist_critique_rating(
                        rb, value, rt, sections, report))
            tab_layout.addWidget(rating_bar)
            self._report_tabs[rt] = (browser, sections, report, rating_bar)

            self.results_tabs.addTab(tab, self.REPORT_TAB_LABELS[rt])
        self._add_overdescription_tab(report)

    def _add_overdescription_tab(self, report: CritiqueReport) -> None:
        """Overly descriptive statements, each with ways to expand it and a
        link that opens it in the editor."""
        data = getattr(report, "overdescribed", None) or {}
        self._overdesc_links: Dict[int, tuple] = {}
        if not data:
            return
        browser = QTextBrowser()
        browser.setOpenExternalLinks(False)
        browser.setOpenLinks(False)
        browser.anchorClicked.connect(self._handle_link_click)
        html_text, total = self._format_overdescription_html(data)
        browser.setHtml(html_text)
        self.results_tabs.addTab(browser, f"Overly descriptive ({total})")

    def _format_overdescription_html(self, data: Dict[str, Dict[str, Any]]) -> tuple:
        import html as _html
        from src.ai import overdescription as od
        from src.ui.overdescription_panel import flag_html
        if not hasattr(self, "_overdesc_links"):
            self._overdesc_links = {}
        parts = [f"<p style='color:{PALETTE['ink_soft']}'>Statements that tell the reader how something is "
                 "instead of showing it. Words like “too” and “almost” are clues, not proof"
                 " — open one in the editor for expansions written in your voice, and "
                 "accept the ones you like.</p>"]
        total = 0
        for title, entry in data.items():
            flags = [od.Flag.from_dict(f) for f in entry.get("flags", [])]
            total += len(flags)
            source = ("judged by the AI" if entry.get("used_ai")
                      else "word scan (no AI)")
            cleared = entry.get("cleared", 0)
            parts.append(f"<h3>{_html.escape(title)} — {len(flags)} "
                         f"<span style='color:{PALETTE['ink_soft']};font-weight:normal;font-size:11px'>"
                         f"({source}{f'; {cleared} cleared as fine' if cleared else ''})"
                         f"</span></h3>")
            if entry.get("note"):
                parts.append(f"<p style='color:{PALETTE['ink_soft']}'><i>"
                             f"{_html.escape(entry['note'])}</i></p>")
            if not flags:
                parts.append("<p><i>Nothing reads as overly descriptive.</i></p>")
                continue
            rows = []
            for f in flags:
                link = ""
                if not entry.get("custom"):
                    k = len(self._overdesc_links)
                    self._overdesc_links[k] = (entry.get("id", ""), title, f.text, f.start)
                    link = f" <a href='overdesc:{k}'>Expand in the editor →</a>"
                hints = "".join(f"<li style='color:{PALETTE['ink_soft']}'>{_html.escape(h)}</li>"
                                for h in f.hints)
                trims = "".join(
                    f"<li style='color:{PALETTE['ink_soft']}'>Or cut the qualifiers: "
                    f"“{_html.escape(x.text)}”</li>" for x in f.expansions if not x.by_ai)
                ai = f" <span style='color:{PALETTE['violet_ink']}'>· AI</span>" if f.source in ("ai", "both") \
                    else ""
                rows.append(f"<li><span style='background:{T['find-highlight']}'>{flag_html(f)}</span>{ai}"
                            f"<br><small>{_html.escape(f.reason)}</small>{link}"
                            f"<ul>{hints}{trims}</ul></li>")
            parts.append("<ul>" + "".join(rows) + "</ul>")
        return "".join(parts), total

    def _refresh_summary_tab(self, report: CritiqueReport):
        """Replace the Summary tab content with browser + overall rating bar."""
        # Build a fresh tab widget for index 0
        new_tab = QWidget()
        layout = QVBoxLayout(new_tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._summary_browser = QTextBrowser()
        self._summary_browser.setOpenExternalLinks(False)
        self._summary_browser.setOpenLinks(False)
        self._summary_browser.anchorClicked.connect(self._handle_link_click)
        self._summary_browser.setHtml(self._format_summary_html(report))
        layout.addWidget(self._summary_browser)

        rating_bar = RatingBar(
            label="Rate this critique overall:",
            compact=False)
        rating_bar.rated.connect(
            lambda value: self._persist_critique_rating(
                rating_bar, value, None, None, report))
        layout.addWidget(rating_bar)

        # Replace the existing Summary tab if present, otherwise insert.
        if self.results_tabs.count() == 0:
            self.results_tabs.addTab(new_tab, "Summary")
        else:
            # Remove the old summary tab (always at index 0)
            self.results_tabs.removeTab(0)
            self.results_tabs.insertTab(0, new_tab, "Summary")
            self.results_tabs.setCurrentIndex(0)
        # Keep the back-compat alias
        self.results_display = self._summary_browser

    def _persist_critique_rating(
        self,
        rating_bar: RatingBar,
        value: str,
        rt: 'Optional[ReportType]',
        sections: 'Optional[List[ReportSection]]',
        report: CritiqueReport,
    ):
        """Log critique ratings to the rephrase database for training.

        For per-report tabs, this writes ONE row per chapter section
        — pairing the actual LLM prompt the analyzer sent (captured on
        ``section.prompt`` at execute time) with the report content
        the model produced (narrative + findings + suggestions). The
        rows go to the dedicated ``SOURCE_CRITIQUE`` bucket so the
        trainer can filter / weight them independently.

        For the Summary (overall) tab, a single row is written using
        the cross-chapter rollup as the output and a constructed
        instruction as the source — the overall narrative is built
        from per-section summaries, not from a single LLM call, so
        there's no captured prompt for it.
        """
        from src.data.rephrase_database import (
            get_rephrase_database, is_collection_enabled, SOURCE_CRITIQUE,
        )

        # Save toggle off → just acknowledge in the bar; no DB write.
        if not rating_bar.is_save_enabled():
            rating_bar.set_status(f"Rated {value} (not saved)", ok=True)
            return

        if not is_collection_enabled():
            rating_bar.set_status(
                "Rated. Enable data collection in Creative OS "
                "settings to save for training.", ok=False)
            return

        try:
            db = get_rephrase_database()
            saved = 0
            if rt is None or not sections:
                # Summary tab — write one row for the overall rollup.
                # No real LLM prompt was used (the orchestrator
                # synthesised the summary from per-section data), so
                # we construct an instruction that mirrors what the
                # rollup is. Tagged ``critique_kind=overall`` and
                # ``prompt_kind=synthesised`` so the trainer can
                # down-weight or skip if it only wants real prompts.
                if report.has_llm and getattr(report, "overall_prompt", ""):
                    source_text = report.overall_prompt
                    prompt_kind = "real"
                elif report.has_llm:
                    source_text = (
                        f"Write a manuscript-level rollup of per-chapter "
                        f"critiques. Genre profile: {report.genre.name} — "
                        f"{report.genre.notes}\n\n"
                        + "\n\n".join(
                            f"Chapter: {c.chapter_title}\n"
                            + "\n".join(
                                f"  - [{s.report_type.value}] "
                                f"{(s.summary or '').strip()}"
                                for s in c.sections)
                            for c in report.chapters))
                    prompt_kind = "real_synthesised"
                else:
                    source_text = (
                        f"Summarise this critique report at manuscript "
                        f"level. Genre profile: {report.genre.name}. "
                        f"{len(report.chapters)} chapter(s).")
                    prompt_kind = "dashboard_synthesised"
                output_text = report.overall_summary or "(no summary)"
                notes = (
                    f"critique_kind=overall genre={report.genre.key} "
                    f"chapters={len(report.chapters)} "
                    f"has_llm={report.has_llm} prompt_kind={prompt_kind}")
                if output_text and output_text != "(no summary)":
                    db.log(
                        source_text=source_text,
                        output_text=output_text,
                        source_type=SOURCE_CRITIQUE,
                        rating=value,
                        accepted=value in ("excellent", "good"),
                        notes=notes,
                        project_path=self._project_path,
                        genre=report.genre.key,
                        system_prompt=getattr(report, "overall_system", ""),
                    )
                    saved = 1
            else:
                # Per-report tab — every chapter section, one row per
                # model call that produced it (exact system + prompt +
                # output), with findings the author rated poor/bad
                # removed from positive examples.
                from src.data.critique_training import section_rows, save_rows
                for s in sections:
                    uid = getattr(self, "_section_uid_of", {}).get(id(s), "")
                    rows = section_rows(
                        s, self._section_meta(s, report), value,
                        getattr(self, "_item_ratings", {}).get(uid, {}))
                    saved += save_rows(rows, db, SOURCE_CRITIQUE)
                    if uid:
                        self._section_ratings[uid] = value
            label = (f"{rt.value} critique" if rt
                     else "overall critique")
            rating_bar.set_status(
                f"Saved {saved} row(s) as {value} for training",
                ok=True)
            print(f"[critique] rated {label} as {value} "
                  f"(persisted {saved} rows to SOURCE_CRITIQUE)")
        except Exception as e:
            rating_bar.set_status(f"Save failed: {e}", ok=False)

    def _format_summary_html(self, report: CritiqueReport) -> str:
        """Build the Summary tab — manuscript rollup + per-chapter highlights."""
        mode_badge = (
            '<span class="badge badge-llm">LLM narrative</span>'
            if report.has_llm
            else '<span class="badge badge-dash">Dashboard mode</span>')
        genre_badge = (
            f'<span class="badge badge-genre">{report.genre.name}</span>')
        n_chapters = len(report.chapters)
        total_words = sum(c.word_count for c in report.chapters)
        lines = [self.REPORT_STYLE_BLOCK]
        lines.append(
            f"<h2>Critique Summary</h2>"
            f"<p>{mode_badge}{genre_badge}"
            f"<span style='color:{PALETTE['ink_soft']}; font-size:11px;'>"
            f"{n_chapters} chapter{'s' if n_chapters != 1 else ''}, "
            f"{total_words:,} words</span></p>"
        )
        if getattr(report, "scope_label", ""):
            from src.ui import subproject_words   # J.2: the words shown; the stored label is kept
            lines.append(f"<p><b>Scope:</b> {self._escape_html(subproject_words.words(report.scope_label, self.project))}</p>")
        lines.append(
            f"<p style='color:{PALETTE['ink_soft']};'>"
            f"<em>{report.genre.notes}</em></p>")
        if report.overall_summary:
            lines.append(
                f"<h3>Overall</h3>"
                f"<div class='narrative'>"
                f"{self._render_markdown(report.overall_summary)}</div>")
        from src.data.critique_history import format_progress_markdown
        progress_md = format_progress_markdown(getattr(report, "progress", None))
        if progress_md:
            lines.append(f"<div class='narrative' style='border-left-color:{PALETTE['success_ink']};'>"
                         f"{self._render_markdown(progress_md)}</div>")
        elif getattr(report, "style_stats", None):
            lines.append(f"<p style='color:{PALETTE['ink_soft']}; font-size:11px;'>First critique of this "
                         "scope — the next run will show what changed.</p>")
        # Per-chapter rollup
        for c in report.chapters:
            lines.append(
                f"<div class='chapter-block'>"
                f"<div class='chapter-title'>{self._escape_html(c.chapter_title)}</div>"
                f"<div class='chapter-meta'>{c.word_count:,} words · "
                f"{len(c.sections)} report section(s)"
                + (lambda st: f" · {st['total']} style issue(s), {st['per_1000']}/1,000 words"
                   if st else "")((getattr(report, 'style_stats', None) or {}).get(c.chapter_title))
                + "</div>")
            for s in c.sections:
                lines.append(
                    f"<div style='margin-top:6px;'>"
                    f"<strong>{self.REPORT_TAB_LABELS.get(s.report_type, s.report_type.value)}:</strong> "
                    f"{self._escape_html(s.summary or '(no summary)')}</div>")
            lines.append("</div>")
        for res in getattr(report, "promise_results", None) or []:
            lines.append(
                f"<div class='chapter-block'><div class='chapter-title'>Promise &amp; "
                f"consistency check — {self._escape_html(res.chapter_title)}</div>"
                f"<div class='summary'><b>{self._escape_html(res.overall_adherence.replace('_', ' '))}</b>"
                f" — {self._escape_html(res.summary)}</div><ul class='findings'>")
            for v in res.promise_violations:
                lines.append(
                    f"<li>{self._escape_html(v.promise_title)} ({self._escape_html(v.severity)}): "
                    f"{self._escape_html(v.violation_description)}"
                    + (f" — <i>{self._escape_html(v.suggestion)}</i>" if v.suggestion else "")
                    + "</li>")
            for ci in res.character_inconsistencies:
                lines.append(
                    f"<li>{self._escape_html(ci.character_name)}: {self._escape_html(ci.description)}"
                    + (f" — <i>{self._escape_html(ci.suggestion)}</i>" if ci.suggestion else "")
                    + "</li>")
            lines.append("</ul></div>")
        from src.ui import revise_look; return revise_look.report_html("\n".join(lines))  # N.8c

    def _format_report_tab_html(
        self,
        rt: ReportType,
        sections: List[ReportSection],
        report: CritiqueReport,
    ) -> str:
        """Build a single per-report tab — one chapter block per section."""
        lines = [self.REPORT_STYLE_BLOCK]
        title = self.REPORT_TAB_LABELS.get(rt, rt.value.title())
        lines.append(
            f"<h2>{title} — {report.genre.name}</h2>"
            f"<p style='color:{PALETTE['ink_soft']}; font-size:11px;'>"
            + _say(f"{len(sections)} chapter section(s).</p>"))
        from src.ui.analysis_menu import tab_links; lines.append(tab_links(rt))   # D.5
        for s in sections:
            lines.append(self._format_section_html(s))
        from src.ui import revise_look; return revise_look.report_html("\n".join(lines))  # N.8c

    _RATE_LABELS = (("excellent", "★ excellent"), ("good", "good"),
                    ("poor", "poor"), ("bad", "bad"))

    def _rate_links(self, href_prefix: str, current: str = "") -> str:
        bits = []
        for value, label in self._RATE_LABELS:
            if value == current:
                bits.append(f"<b>{label} ✓</b>")
            else:
                bits.append(f"<a href='{href_prefix}:{value}'>{label}</a>")
        return " · ".join(bits)

    def _item_links(self, uid: str, list_idx: int, item_idx: int, item: str) -> str:
        current = self._item_ratings.get(uid, {}).get(item, "")
        if current:
            return (f" <span style='color:{PALETTE['ink_soft']};font-size:11px'>"
                    f"[rated {current}]</span>")
        base = f"rate-item:{uid}:{list_idx}:{item_idx}"
        return (f" <a href='{base}:good' title='Good finding — save for training'>👍</a>"
                f" <a href='{base}:bad' title='Wrong or unhelpful — save as a negative "
                f"example'>👎</a>")

    def _format_section_html(self, section: ReportSection) -> str:
        """Render one ReportSection as a chapter-block HTML."""
        uid = getattr(self, "_section_uid_of", {}).get(id(section), "")
        from src.data.critique_training import section_lists, iter_parts
        from src.ui import answer_scores_ui
        list_keys = list(section_lists(section).keys())

        def li(list_name: str, idx: int, text: str) -> str:
            links = ""
            if uid and list_name in list_keys:
                links = self._item_links(uid, list_keys.index(list_name), idx, text)
            from src.ui.canon_add_dialog import canon_link   # "＋ Add to World…"
            links += canon_link(self, list_name, text)
            links += answer_scores_ui.links(self, section, text)    # M.2: Right · Not right
            ok = " class='ok'" if list_name == "strengths" else ""   # strengths in green
            return f"<li{ok}>{self._escape_html(text)}{links}</li>"

        parts = [
            f"<div class='chapter-block'>"
            f"<div class='chapter-title'>{self._escape_html(section.chapter_title)}</div>"
        ]
        if uid:
            parts.append(
                _say("<div class='chapter-meta'>Rate this chapter's report: ")
                + self._rate_links(f"rate-section:{uid}",
                                   self._section_ratings.get(uid, "")) + "</div>")
        if section.summary:
            parts.append(
                f"<div class='summary'>{self._escape_html(section.summary)}</div>")
        if section.narrative:
            parts.append(
                f"<h4>Narrative</h4>"
                f"<div class='narrative'>"       # G.5: a pacing map's strip drawn in place
                f"{__import__('src.ui.emotion_report_ui', fromlist=['x']).draw(__import__('src.ui.pacing_map_ui', fromlist=['x']).draw(self._render_markdown(section.narrative)))}</div>")  # C.3: the arcs
        report_parts = iter_parts(section) if uid else []
        if len(report_parts) > 1:
            parts.append("<h4>Rate individual parts</h4><table class='metric-table'>")
            for i, part in enumerate(report_parts):
                current = self._part_ratings.get(uid, {}).get(part.id, "")
                parts.append(
                    f"<tr><td>{self._escape_html(part.label)}</td><td>"
                    + self._rate_links(f"rate-part:{uid}:{i}", current)
                    + "</td></tr>")
            parts.append("</table>")
        # Strengths surface first — writers should see what's working
        # before the issue backlog. Falls back gracefully on
        # analyzers that haven't populated section.strengths (and
        # the auto-classifier didn't catch any positive findings).
        strengths = getattr(section, "strengths", None) or []
        major = getattr(section, "major_issues", None) or []
        minor = getattr(section, "minor_issues", None) or []
        if strengths:
            parts.append(
                "<h4 class='strengths-heading'>"
                f"Strengths ({len(strengths)})</h4>"
                "<ul class='findings strengths'>")
            for i, s in enumerate(strengths):
                parts.append(li("strengths", i, s))
            parts.append("</ul>")
        if major:
            parts.append(
                "<h4 class='major-heading'>"
                f"Major issues ({len(major)})</h4>"
                "<ul class='findings major'>")
            for i, f in enumerate(major):
                parts.append(li("major_issues", i, f))
            parts.append("</ul>")
        if minor:
            parts.append(
                "<h4 class='minor-heading'>"
                f"Minor issues ({len(minor)})</h4>"
                "<ul class='findings minor'>")
            for i, f in enumerate(minor):
                parts.append(li("minor_issues", i, f))
            parts.append("</ul>")
        for heading, items in (getattr(section, "extra_lists", None) or {}).items():
            if not items:
                continue
            parts.append(
                f"<h4>{self._escape_html(heading)} ({len(items)})</h4>"
                "<ul class='suggestions extra'>")
            for i, item in enumerate(items):
                parts.append(li(heading, i, item))
            parts.append("</ul>")
        # Only show the legacy Findings block when there's
        # something that didn't make it into strengths / major / minor
        # (e.g. neutral context lines from older analyzers).
        if section.findings:
            extra = [
                f for f in section.findings
                if f not in major and f not in minor
                and f not in strengths
            ]
            if extra:
                parts.append("<h4>Notes</h4><ul class='findings'>")
                for f in extra:
                    ok = ("risk:" not in f.lower()
                          and "exceed" not in f.lower()
                          and "below" not in f.lower())
                    cls = " class='ok'" if ok else ""
                    parts.append(
                        f"<li{cls}>{self._escape_html(f)}"
                        f"{answer_scores_ui.links(self, section, f)}</li>")     # M.2
                parts.append("</ul>")
        if section.suggestions:
            parts.append("<h4>Suggested actions</h4><ul class='suggestions'>")
            for i, s in enumerate(section.suggestions):
                parts.append(li("suggestions", i, s))
            parts.append("</ul>")
        if section.metrics:
            parts.append("<h4>Metrics</h4><table class='metric-table'>")
            for k, v in section.metrics.items():
                if isinstance(v, float):
                    val = f"{v:.2f}"
                elif isinstance(v, list):
                    val = ", ".join(str(x) for x in v)
                else:
                    val = str(v)
                parts.append(
                    f"<tr><td>{self._escape_html(k.replace('_', ' '))}</td>"
                    f"<td>{self._escape_html(val)}</td></tr>")
            parts.append("</table>")
        parts.append("</div>")
        return "\n".join(parts)

    @staticmethod
    def _escape_html(text: Any) -> str:
        """Minimal HTML escape; preserves newlines for narrative blocks."""
        if text is None:
            return ""
        s = str(text)
        return (s.replace("&", "&amp;")
                 .replace("<", "&lt;")
                 .replace(">", "&gt;")
                 .replace("\n", "<br>"))

    @staticmethod
    def _render_markdown(text: Any) -> str:
        """Render markdown text (typical LLM output) as HTML.

        Used for narrative blocks where the LLM emits real markdown:
        ``## headings``, ``**bold**``, ``- list items``, etc. The
        legacy ``_escape_html`` path was hard-escaping these so they
        showed up literally in the critique pane.

        Falls back to plain HTML-escape if the markdown library or
        a single render breaks — never raises, since report
        rendering is on a hot UI path.
        """
        if text is None:
            return ""
        s = str(text)
        if not s.strip():
            return ""
        try:
            import markdown as _md
            # ``extra``: tables / fenced code / footnotes (LLMs use these)
            # ``sane_lists``: don't promote stray dashes mid-paragraph
            # ``nl2br``: a bare newline becomes <br> — matches how the
            #   LLM tends to format short multi-line items
            return _md.markdown(
                s,
                extensions=["extra", "sane_lists", "nl2br"],
                output_format="html",
            )
        except Exception as e:  # pragma: no cover — defensive
            print(f"[critique] markdown render failed: {e}")
            return GraderWidget._escape_html(s)

    # ── Save / Load / Export for CritiqueReport ──────────────────

    def _save_critique_results(self):
        """Persist the most recent CritiqueReport into the metadata store."""
        if not self._last_report:
            QMessageBox.warning(
                self, "No Critique", "No critique results to save.")
            return
        if not self._project_path:
            QMessageBox.warning(
                self, "No Project", "Please save your project first.")
            return
        chapter_title = (
            self._last_report.chapters[0].chapter_title
            if self._last_report.chapters else "Custom Text")
        critique_data = self._serialize_report(self._last_report)
        critique_id = self._metadata_store.save_critique(
            self._project_path,
            self._store_key(chapter_title, getattr(self._last_report, "scope_id", None)),
            critique_data,
            critique_type="reports",
        )
        self.saved_critique_label.setText(f"✓ Saved ({critique_id})")

    def _load_critique_results(self):
        """Load a previously saved CritiqueReport from the metadata store."""
        if not self._project_path:
            QMessageBox.warning(
                self, "No Project", "Please open a project first.")
            return
        from PyQt6.QtWidgets import QInputDialog
        from datetime import datetime
        # Aggregate critiques across chapters so the picker can show
        # everything saved for this project at once.
        all_entries: List[tuple] = []  # (label, chapter_title, id)
        places: List[tuple] = []       # (shown name, store key)
        if self.project:
            main_titles = self._main_chapter_titles()
            for scope, chapter in self.project.all_chapters():
                shown = self.project.chapter_label(scope, chapter)
                places.append((shown, self._store_key(chapter.title, scope)))
                if scope and chapter.title not in main_titles:
                    places.append((shown, chapter.title))   # saved before a move
        if self._current_chapter_title:
            places.append((self._current_chapter_title, self._current_chapter_title))
        places += [("Custom Text", "Custom Text"), ("Across subprojects", "Across novellas")]   # J.2: the key is kept
        seen = set()
        for shown, ct in places:
            if ct in seen:
                continue
            seen.add(ct)
            for c in self._metadata_store.list_critiques(
                    self._project_path, ct):
                try:
                    dt = datetime.fromisoformat(c["timestamp"])
                    pretty = dt.strftime("%b %d, %Y %I:%M %p")
                except (ValueError, KeyError):
                    pretty = c.get("timestamp", "?")
                all_entries.append(
                    (f"[{shown}] {pretty} ({c.get('type', '?')})",
                     ct, c["id"]))
        if not all_entries:
            notify.empty(
                self, "No Saved Critiques",
                "No saved critiques found for this project.")
            return
        # Most recent first
        all_entries.sort(key=lambda e: e[2], reverse=True)
        labels = [e[0] for e in all_entries]
        selected, ok = QInputDialog.getItem(
            self, "Load Critique",
            "Select a saved critique to load:",
            labels, 0, False)
        if not ok or not selected:
            return
        idx = labels.index(selected)
        _, ct, cid = all_entries[idx]
        entry = self._metadata_store.get_critique(
            self._project_path, ct, cid)
        if not entry or "data" not in entry:
            QMessageBox.warning(
                self, "Load Failed",
                "Could not load the selected critique.")
            return
        try:
            report = self._deserialize_report(entry["data"])
            self._last_report = report
            self._render_critique_report(report)
            self.save_critique_btn.setEnabled(True)
            self.export_btn.setEnabled(True)
            try:
                dt = datetime.fromisoformat(entry["timestamp"])
                pretty = dt.strftime("%b %d %I:%M %p")
            except (ValueError, KeyError):
                pretty = "unknown time"
            self.saved_critique_label.setText(f"Loaded from {pretty}")
        except Exception as e:
            QMessageBox.warning(
                self, "Load Failed", f"Error loading critique: {e}")

    def _serialize_report(self, report: CritiqueReport) -> Dict[str, Any]:
        """Convert a CritiqueReport to a JSON-safe dict."""
        from src.ai.critique_parts import stored_sections
        return {
            "schema_version": 2,
            "scope_label": getattr(report, "scope_label", "") or "",
            "scope_id": getattr(report, "scope_id", None),
            "genre_key": report.genre.key,
            "has_llm": report.has_llm,
            "overall_summary": report.overall_summary,
            "overall_prompt": getattr(report, "overall_prompt", ""),
            "overall_system": getattr(report, "overall_system", ""),
            "estimated_cost": report.estimated_cost,
            "chapters": [
                {
                    "chapter_title": c.chapter_title,
                    "chapter_index": c.chapter_index,
                    "word_count": c.word_count,
                    **stored_sections(c.sections),     # D.5: new kinds kept apart
                }
                for c in report.chapters
            ],
        }

    def _deserialize_report(self, data: Dict[str, Any]) -> CritiqueReport:
        """Rehydrate a CritiqueReport from saved JSON."""
        from src.ai.critique_parts import section_from_dict, saved_sections
        genre_key = data.get("genre_key", "default")
        genre = (GENRE_PROFILES.get(genre_key)
                 or GENRE_PROFILES["default"])
        chapters: List[ChapterReport] = []
        for c in data.get("chapters", []):
            sections = []
            for s in saved_sections(c):
                sections.append(section_from_dict(s, c.get("chapter_title", ""),
                                                  c.get("chapter_index", 0)))
            chapters.append(ChapterReport(
                chapter_title=c.get("chapter_title", ""),
                chapter_index=c.get("chapter_index", 0),
                word_count=c.get("word_count", 0),
                sections=sections,
            ))
        report = CritiqueReport(
            chapters=chapters,
            genre=genre,
            overall_summary=data.get("overall_summary", ""),
            overall_prompt=data.get("overall_prompt", "") or "",
            overall_system=data.get("overall_system", "") or "",
            has_llm=data.get("has_llm", False),
            estimated_cost=data.get("estimated_cost", 0.0),
        )
        report.scope_label = data.get("scope_label", "") or ""
        report.scope_id = data.get("scope_id")
        return report

    def _export_critique(self):
        """Export the current CritiqueReport to a Markdown file."""
        if not self._last_report:
            QMessageBox.warning(self, "No Critique", "No critique to export.")
            return
        first_title = (
            self._last_report.chapters[0].chapter_title
            if self._last_report.chapters else "custom")
        suggested_name = (
            f"critique_{first_title or 'custom'}.md".replace(" ", "_"))
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Critique", suggested_name,
            "Markdown (*.md);;Text (*.txt)")
        if not file_path:
            return
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self._format_report_markdown(self._last_report))
            notify.done(
                self, "Export Complete",
                f"Critique exported to:\n{file_path}", path=file_path)
        except Exception as e:
            QMessageBox.critical(
                self, "Export Failed",
                f"Failed to export critique:\n{e}")

    def _format_report_markdown(self, report: CritiqueReport) -> str:
        """Render a CritiqueReport as Markdown for export."""
        out = ["# Writing Critique Report",
               "",
               f"**Genre profile:** {report.genre.name} — {report.genre.notes}",
               f"**Mode:** "
               + ("LLM-narrative" if report.has_llm else "Dashboard"),
               ""]
        if report.overall_summary:
            out.extend(["## Overall Summary", "",
                        report.overall_summary, ""])
        for c in report.chapters:
            out.append(f"## {c.chapter_title}")
            out.append(
                f"*{c.word_count:,} words · "
                f"{len(c.sections)} report section(s)*\n")
            for s in c.sections:
                label = self.REPORT_TAB_LABELS.get(
                    s.report_type, s.report_type.value.title())
                out.append(f"### {label}")
                if s.summary:
                    out.append(s.summary + "\n")
                if s.narrative:
                    out.append(s.narrative + "\n")
                tiered = [("Strengths", s.strengths), ("Major issues", s.major_issues),
                          ("Minor issues", s.minor_issues)]
                if any(items for _, items in tiered):
                    for heading, items in tiered:
                        if items:
                            out.append(f"**{heading}:**\n")
                            out.extend([f"- {f}" for f in items])
                            out.append("")
                elif s.findings:
                    out.append("**Findings:**\n")
                    out.extend([f"- {f}" for f in s.findings])
                    out.append("")
                if s.suggestions:
                    out.append("**Suggested actions:**\n")
                    out.extend([f"- {x}" for x in s.suggestions])
                    out.append("")
                for heading, items in (s.extra_lists or {}).items():
                    if items:
                        out.append(f"**{heading}:**\n")
                        out.extend([f"- {x}" for x in items])
                        out.append("")
                if s.metrics:
                    out.append("**Metrics:**\n")
                    for k, v in s.metrics.items():
                        if isinstance(v, float):
                            out.append(f"- {k}: {v:.2f}")
                        else:
                            out.append(f"- {k}: {v}")
                    out.append("")
        return "\n".join(out)

    # Context persistence methods

    def _has_context_content(self) -> bool:
        """Check if any context fields have content."""
        return bool(
            self.style_edit.text().strip() or
            self.tone_edit.text().strip() or
            self.voice_edit.text().strip() or
            self.plot_edit.toPlainText().strip() or
            self.characters_edit.toPlainText().strip() or
            self.worldbuilding_edit.toPlainText().strip() or
            self.additional_edit.toPlainText().strip()
        )

    def _get_context_dict(self) -> Dict[str, str]:
        """Get current context fields as a dictionary."""
        return {
            "style": self.style_edit.text().strip(),
            "tone": self.tone_edit.text().strip(),
            "voice": self.voice_edit.text().strip(),
            "plot_goals": self.plot_edit.toPlainText().strip(),
            "characters": self.characters_edit.toPlainText().strip(),
            "worldbuilding": self.worldbuilding_edit.toPlainText().strip(),
            "additional_instructions": self.additional_edit.toPlainText().strip(),
        }

    def _set_context_from_dict(self, context: Dict[str, str]):
        """Set context fields from a dictionary."""
        self.style_edit.setText(context.get("style", ""))
        self.tone_edit.setText(context.get("tone", ""))
        self.voice_edit.setText(context.get("voice", ""))
        self.plot_edit.setPlainText(context.get("plot_goals", ""))
        self.characters_edit.setPlainText(context.get("characters", ""))
        self.worldbuilding_edit.setPlainText(context.get("worldbuilding", ""))
        self.additional_edit.setPlainText(context.get("additional_instructions", ""))

    def _save_chapter_context(self, silent: bool = False):
        """Save the current context for the current chapter.

        Args:
            silent: If True, don't show status message (used for auto-save)
        """
        if not self._project_path:
            if not silent:
                QMessageBox.warning(
                    self, "No Project",
                    "Please save your project first before saving context metadata."
                )
            return

        if not self._current_chapter_title:
            if not silent:
                QMessageBox.warning(
                    self, "No Chapter",
                    "Please select a chapter first."
                )
            return

        context = self._get_context_dict()

        # Only save if there's actual content
        if not any(v for v in context.values()):
            if not silent:
                self.context_status_label.setText("Nothing to save")
            return

        self._metadata_store.save_context(
            self._project_path,
            self._store_key(self._current_chapter_title, self._current_chapter_scope),
            context
        )

        if not silent:
            self.context_status_label.setText(f"✓ Saved for '{self._current_chapter_title}'")

    def _load_chapter_context(self):
        """Load saved context for the current chapter (or fallback to project context)."""
        self.context_status_label.setText("")

        if not self._project_path or not self._current_chapter_title:
            return

        # First try chapter-specific context
        saved_data = self._get_saved_chapter_context()

        if saved_data and "context" in saved_data:
            self._set_context_from_dict(saved_data["context"])
            self.context_status_label.setText("✓ Loaded chapter context")
            self.context_scope_combo.setCurrentIndex(0)  # Set to "This Chapter"
            return

        # Fallback to project-wide context
        project_data = self._metadata_store.get_project_context(self._project_path)
        if project_data and "context" in project_data:
            self._set_context_from_dict(project_data["context"])
            self.context_status_label.setText("✓ Using project context")
            self.context_scope_combo.setCurrentIndex(1)  # Set to "Entire Project"
            return

        # No saved context - clear fields
        self._clear_context_fields(silent=True)

    def _on_context_scope_changed(self, index: int):
        """Handle context scope combo box change."""
        scope = self.context_scope_combo.currentData()
        if scope == "chapter":
            self.save_context_btn.setToolTip("Save this context for the current chapter")
            self.load_context_btn.setToolTip("Load saved context for this chapter")
        else:
            self.save_context_btn.setToolTip("Save this context for the entire project")
            self.load_context_btn.setToolTip("Load saved project-wide context")

    def _save_context(self):
        """Save context based on current scope selection."""
        scope = self.context_scope_combo.currentData()

        if not self._project_path:
            QMessageBox.warning(
                self, "No Project",
                "Please save your project first before saving context."
            )
            return

        context = self._get_context_dict()

        # Only save if there's actual content
        if not any(v for v in context.values()):
            self.context_status_label.setText("Nothing to save")
            return

        if scope == "chapter":
            if not self._current_chapter_title:
                QMessageBox.warning(
                    self, "No Chapter",
                    "Please select a chapter first, or choose 'Entire Project' scope."
                )
                return
            self._metadata_store.save_context(
                self._project_path,
                self._store_key(self._current_chapter_title, self._current_chapter_scope),
                context
            )
            self.context_status_label.setText(f"✓ Saved for '{self._current_chapter_title}'")
        else:
            # Project-wide
            self._metadata_store.save_project_context(self._project_path, context)
            self.context_status_label.setText("✓ Saved as project-wide context")

    def _load_context(self):
        """Load context based on current scope selection."""
        scope = self.context_scope_combo.currentData()

        if not self._project_path:
            QMessageBox.warning(
                self, "No Project",
                "Please open a project first."
            )
            return

        if scope == "chapter":
            if not self._current_chapter_title:
                QMessageBox.warning(
                    self, "No Chapter",
                    "Please select a chapter first, or choose 'Entire Project' scope."
                )
                return
            saved_data = self._get_saved_chapter_context()
            if saved_data and "context" in saved_data:
                self._set_context_from_dict(saved_data["context"])
                self.context_status_label.setText(f"✓ Loaded context for '{self._current_chapter_title}'")
            else:
                self.context_status_label.setText("No saved chapter context found")
        else:
            # Project-wide
            project_data = self._metadata_store.get_project_context(self._project_path)
            if project_data and "context" in project_data:
                self._set_context_from_dict(project_data["context"])
                self.context_status_label.setText("✓ Loaded project-wide context")
            else:
                self.context_status_label.setText("No saved project context found")

    def _import_from_chapter_planner(self):
        """Import tone, voice, style from the current chapter's planner."""
        if not self.project:
            QMessageBox.warning(
                self, "No Project",
                "Please open a project first."
            )
            return

        if not self._current_chapter_title:
            QMessageBox.warning(
                self, "No Chapter",
                "Please select a chapter first."
            )
            return

        # Find the chapter in the project manuscript
        chapter = None
        for ch in self.project.manuscript.chapters:
            if ch.title == self._current_chapter_title:
                chapter = ch
                break

        if not chapter:
            self.context_status_label.setText("Chapter not found in project")
            return

        # Get planning data from chapter
        planning_data = getattr(chapter, 'planning_data', {}) or {}

        # Import available fields
        imported = []

        tone = planning_data.get('tone', '')
        if tone:
            self.tone_edit.setText(tone)
            imported.append('tone')

        voice = planning_data.get('voice', '')
        if voice:
            self.voice_edit.setText(voice)
            imported.append('voice')

        style = planning_data.get('style', '')
        if style:
            self.style_edit.setText(style)
            imported.append('style')

        # Import pacing as part of additional instructions if present
        pacing = planning_data.get('pacing', '')
        if pacing:
            current_additional = self.additional_edit.toPlainText()
            pacing_note = f"Pacing: {pacing}"
            if current_additional and pacing_note not in current_additional:
                self.additional_edit.setPlainText(f"{current_additional}\n{pacing_note}")
            elif not current_additional:
                self.additional_edit.setPlainText(pacing_note)
            imported.append('pacing')

        # Import POV character as part of characters if present
        pov_char = planning_data.get('pov_character', '')
        if pov_char:
            current_chars = self.characters_edit.toPlainText()
            pov_note = f"POV: {pov_char}"
            if current_chars and pov_note not in current_chars:
                self.characters_edit.setPlainText(f"{pov_note}\n{current_chars}")
            elif not current_chars:
                self.characters_edit.setPlainText(pov_note)
            imported.append('POV character')

        # Import featured characters
        featured_chars = planning_data.get('characters_featured', [])
        if featured_chars:
            current_chars = self.characters_edit.toPlainText()
            chars_text = ', '.join(featured_chars)
            if current_chars and chars_text not in current_chars:
                self.characters_edit.setPlainText(f"{current_chars}\nFeatured: {chars_text}")
            elif not current_chars:
                self.characters_edit.setPlainText(f"Featured: {chars_text}")
            imported.append('characters')

        if imported:
            self.context_status_label.setText(f"✓ Imported: {', '.join(imported)}")
        else:
            self.context_status_label.setText("No planner metadata found for this chapter")

    def _clear_context_fields(self, silent: bool = False):
        """Clear all context input fields.

        Args:
            silent: If True, don't update status label
        """
        fields = (self.style_edit, self.tone_edit, self.voice_edit, self.plot_edit,
                  self.characters_edit, self.worldbuilding_edit, self.additional_edit)
        if not silent and not confirm_delete(   # D.14: Clear asks (the button; not a reload)
                self, f"{len(fields)} context fields", verb="Clear",
                empty=not any((f.toPlainText() if hasattr(f, "toPlainText") else f.text()).strip()
                              for f in fields)):
            return
        self.style_edit.clear()
        self.tone_edit.clear()
        self.voice_edit.clear()
        self.plot_edit.clear()
        self.characters_edit.clear()
        self.worldbuilding_edit.clear()
        self.additional_edit.clear()

        if not silent:
            self.context_status_label.setText("Cleared")

    def _handle_link_click(self, url: QUrl):
        """Handle clicks on links in the results display.

        Args:
            url: The clicked URL
        """
        url_str = url.toString()

        # Handle goto:line:N links (sentence-based navigation)
        if url_str.startswith("goto:line:"):
            try:
                line_num = int(url_str.split(":")[-1])
                self.go_to_line_requested.emit(line_num)
            except ValueError:
                pass

        # Handle goto:para:N links (paragraph-based navigation)
        elif url_str.startswith("goto:para:"):
            try:
                para_num = int(url_str.split(":")[-1])
                # Emit with negative number to signal paragraph mode
                # The receiver will handle this specially
                self.go_to_line_requested.emit(-para_num)
            except ValueError:
                pass

        elif url_str.startswith(("rate-item:", "rate-part:", "rate-section:")):
            self._handle_rating_link(url_str)

        elif url_str.startswith(("analysis:", "wa-goto:")):   # D.5: an analysis's links
            __import__("src.ui.analysis_menu", fromlist=["x"]).on_link(self, url_str)

        elif url_str.startswith("score:"):             # M.2: Right · Not right
            __import__("src.ui.answer_scores_ui", fromlist=["x"]).on_critique_link(self, url_str)

        elif url_str.startswith("addcanon:"):          # add a found element or character
            __import__("src.ui.canon_add_dialog", fromlist=["x"]).open_from_link(self, url_str)

        elif url_str.startswith("overdesc:"):
            try:
                link = getattr(self, "_overdesc_links", {}).get(int(url_str.split(":")[1]))
            except ValueError:
                link = None
            if link:
                self.expand_statement_requested.emit(*link)

        # Handle crafttip:TYPE links — show educational dialog
        elif url_str.startswith("crafttip:"):
            type_val = url_str.split(":", 1)[1]
            try:
                tip = CRAFT_EXPLANATIONS.get(SuggestionType(type_val))
            except ValueError:
                tip = None
            if tip:
                title = type_val.replace('_', ' ').title()
                msg = (
                    f"{tip['principle']}\n\n"
                    f"Before:\n\"{tip['before']}\"\n\n"
                    f"After:\n\"{tip['after']}\""
                )
                QMessageBox.information(self, f"Craft Tip: {title}", msg)

        # Note: the legacy ``askabout:`` and line-item link handlers
        # were removed when the old line-by-line flow was replaced
        # with the report-driven critique. The current report HTML
        # doesn't emit those links.

    # ── Rating chapters / parts / findings for training ─────────────

    def _section_meta(self, section: ReportSection, report: CritiqueReport) -> Dict[str, Any]:
        return {
            "report_type": section.report_type.value,
            "genre": report.genre.key,
            "genre_name": report.genre.name,
            "chapter_title": section.chapter_title,
            "project_path": self._project_path,
            "has_llm": report.has_llm,
        }

    def _handle_rating_link(self, url_str: str) -> None:
        """``rate-section:<uid>:<r>``, ``rate-part:<uid>:<i>:<r>`` and
        ``rate-item:<uid>:<list>:<i>:<r>`` links inside a report tab."""
        from src.data.critique_training import (
            section_lists, iter_parts, section_rows, part_rows, item_rows,
        )
        bits = url_str.split(":")
        kind, uid, rating = bits[0], bits[1], bits[-1]
        section = self._section_uids.get(uid)
        if section is None:
            return
        tab = self._report_tabs.get(section.report_type)
        if tab is None:
            return
        browser, sections, report, rating_bar = tab
        meta = self._section_meta(section, report)
        item_ratings = self._item_ratings.get(uid, {})
        try:
            if kind == "rate-section":
                rows = section_rows(section, meta, rating, item_ratings)
                what = f"{section.chapter_title} report"
                self._section_ratings[uid] = rating
            elif kind == "rate-part":
                part = iter_parts(section)[int(bits[2])]
                rows = part_rows(section, part, meta, rating, item_ratings)
                what = f"part “{part.label}”"
                self._part_ratings.setdefault(uid, {})[part.id] = rating
            else:
                lists = section_lists(section)
                list_name = list(lists.keys())[int(bits[2])]
                item = lists[list_name][int(bits[3])]
                rows = item_rows(section, list_name, item, meta, rating)
                what = "finding"
                self._item_ratings.setdefault(uid, {})[item] = rating
        except (IndexError, ValueError):
            return
        saved = self._save_training_rows(rows, rating_bar)
        if saved is not None:
            rating_bar.set_status(
                f"Rated {what} {rating} — saved {saved} training row(s)", ok=True)
        # Re-render with the new state, keeping the reader's place.
        pos = browser.verticalScrollBar().value()
        browser.setHtml(self._format_report_tab_html(section.report_type, sections, report))
        browser.verticalScrollBar().setValue(pos)

    def _save_training_rows(self, rows: List[Dict[str, Any]],
                            rating_bar: RatingBar) -> Optional[int]:
        """Write rows to the training DB; None when saving is off."""
        from src.data.rephrase_database import (
            get_rephrase_database, is_collection_enabled, SOURCE_CRITIQUE,
        )
        from src.data.critique_training import save_rows
        if not rating_bar.is_save_enabled():
            rating_bar.set_status("Rated (saving is switched off on this bar)", ok=True)
            return None
        if not is_collection_enabled():
            rating_bar.set_status(
                "Rated. Enable data collection in Creative OS settings to "
                "save for training.", ok=False)
            return None
        try:
            return save_rows(rows, get_rephrase_database(), SOURCE_CRITIQUE)
        except Exception as e:
            rating_bar.set_status(f"Save failed: {e}", ok=False)
            return None

    def load_data(self, data):
        """Load grader data (placeholder for future use)."""

    def get_data(self):
        """Get grader data (placeholder for future use)."""
        return None


def _say(text: str) -> str:
    """The open project's words (F.1); a Novel's text is unchanged."""
    from src.models.project_kind import say
    return say(None, text)


def _app_text(widget):
    """F.15: a widget whose text is the app's own, shown in the kind's words."""
    from src.ui.kind_words import app_text
    return app_text(widget)
