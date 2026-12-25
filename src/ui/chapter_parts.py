"""The parts of a chapter's editor, built as named steps (piece SP.17).

``ChapterEditor._init_ui`` built the editor, its tools, its page, its status
line, the side panel with its tabs and the ribbon in one go: about 105 ms for
every chapter opened, whatever its length. The same code is here, as it was,
cut at its own seams into ``STEPS``, in the order it always ran. ``build``
runs them all, so an editor made the old way is made the same way.

``spare_editor`` runs them one a turn, in quiet moments, on the next
chapter's editor before a chapter is chosen for it (built ahead, empty).
Nothing here reads the chapter: what does is run when the editor is given
its chapter (``given``).

``manuscript_editor.py`` holds the call lines only.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable, List, Tuple

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QMenu, QPushButton, QSplitter, QTabWidget,
    QTextEdit, QToolBar, QToolButton, QVBoxLayout, QWidget,
)

from src.ui.chapter_planner_widget import ChapterPlannerWidget
from src.ui.enhanced_text_editor import EnhancedTextEditor
from src.ui.size_box import SizeBox
from src.ui.ui_kit import ElidedLabel, grow_with_text, plain, plain_look, text_style


def _tools(ce: Any) -> None:
    """The toolbar above the page: font, size, B I U, headings, the checks menu, ✨, notes, Read Aloud."""
    layout = QVBoxLayout(ce)
    layout.setContentsMargins(0, 0, 0, 0)

    # Main horizontal splitter - editor on left, planner on right
    ce.main_splitter = QSplitter(Qt.Orientation.Horizontal)

    # Left side - editor container
    editor_widget = QWidget()
    editor_layout = QVBoxLayout(editor_widget)
    editor_layout.setContentsMargins(0, 0, 0, 0)

    # Toolbar - compact for small screens
    toolbar = QToolBar()
    toolbar.setMovable(False)
    toolbar.setStyleSheet("QToolBar { spacing: 2px; }")

    # Font family - compact
    ce.font_combo = QComboBox()
    ce.font_combo.addItems(["Arial", "Times New Roman", "Courier New", "Georgia", "Verdana"])
    ce.font_combo.setMaximumWidth(100)
    ce.font_combo.currentTextChanged.connect(ce._change_font_family)
    toolbar.addWidget(ce.font_combo)

    # Font size - compact
    # S.26b: as wide as "72" needs, its arrows inset from the right edge
    # (U.3a: "12" was cut off once; src/ui/size_box.py keeps every number whole).
    ce.font_size_spin = SizeBox()
    ce.font_size_spin.setRange(8, 72)
    ce.font_size_spin.setValue(12)
    # Block signals initially to prevent spurious valueChanged during initialization
    ce.font_size_spin.blockSignals(True)
    ce.font_size_spin.valueChanged.connect(ce._change_font_size)
    ce.font_size_spin.blockSignals(False)
    toolbar.addWidget(ce.font_size_spin)

    toolbar.addSeparator()

    # Formatting buttons - compact with single letter + styling
    bold_action = QAction("B", ce)
    bold_action.setShortcut("Ctrl+B")
    bold_action.setToolTip("Bold (Ctrl+B)")
    bold_action.triggered.connect(ce._toggle_bold)
    toolbar.addAction(bold_action)

    italic_action = QAction("I", ce)
    italic_action.setShortcut("Ctrl+I")
    italic_action.setToolTip("Italic (Ctrl+I)")
    italic_action.triggered.connect(ce._toggle_italic)
    toolbar.addAction(italic_action)

    underline_action = QAction("U", ce)
    underline_action.setShortcut("Ctrl+U")
    underline_action.setToolTip("Underline (Ctrl+U)")
    underline_action.triggered.connect(ce._toggle_underline)
    toolbar.addAction(underline_action)

    toolbar.addSeparator()

    # Heading style dropdown - compact
    ce.heading_combo = QComboBox()
    ce.heading_combo.addItems(["Normal", "Title", "H1", "H2", "H3", "H4"])
    ce.heading_combo.setToolTip("Apply heading style (exports properly to Word, HTML, Markdown)")
    # U.3a: sized to its longest item, no cap ("Normal" read "Norma")
    # Use activated instead of currentTextChanged so we can apply the same style multiple times
    ce.heading_combo.activated.connect(ce._on_heading_combo_activated)
    toolbar.addWidget(ce.heading_combo)

    toolbar.addSeparator()

    # Writing checks — one menu instead of a row of toggle buttons.
    ce.checks_btn = QToolButton()
    ce.checks_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    ce.checks_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    plain(ce.checks_btn, 12, "3px 9px")
    ce.checks_menu = QMenu(ce.checks_btn)
    ce._show_highlights_action = ce.checks_menu.addAction("Show highlights")
    ce._show_highlights_action.setCheckable(True)
    ce._show_highlights_action.setChecked(True)
    ce._show_highlights_action.setShortcut("Ctrl+Shift+H")
    ce._show_highlights_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
    ce._show_highlights_action.setToolTip(
        "Show or hide every check highlight (Ctrl+Shift+H). The checks stay "
        "on — turning highlights back on shows them again.")
    ce._show_highlights_action.toggled.connect(ce._set_highlights_visible)
    # Shortcut works while typing, not only when the menu is open.
    ce.addAction(ce._show_highlights_action)
    ce.checks_menu.addSeparator()
    ce._check_actions = {}
    for key, label, tip in (
            ("spell", "Spelling", "Red underline. Right-click a word for suggestions "
                                  "or to add it to the project dictionary."),
            ("grammar", "Grammar", "Green underline — LanguageTool plus built-in rules."),
            ("overuse", "Overused words", "Blue underline — words and phrases you "
                                          "repeat across the chapter."),
            ("style", "Style", "Passive voice, adverbs, wordy phrases, clichés, long / "
                               "hard / sticky sentences, repeated openings, echoes.")):
        act = ce.checks_menu.addAction(label)
        act.setCheckable(True)
        act.setToolTip(tip)
        act.toggled.connect(lambda on, k=key: ce._set_check_enabled(k, on))
        ce._check_actions[key] = act
    ce.checks_menu.setToolTipsVisible(True)
    ce.checks_menu.addSeparator()
    ce._realtime_action = ce.checks_menu.addAction("Re-check grammar && overuse as I type")
    ce._realtime_action.setCheckable(True)
    ce._realtime_action.setToolTip(
        "Off: grammar (LanguageTool) and overuse refresh on load and on Re-check now.\n"
        "On: they also refresh whenever you pause typing.")
    ce._realtime_action.toggled.connect(lambda _on: ce._apply_check_modes())
    ce.checks_menu.addAction("⟳ Re-check now", ce._recheck_writing)
    ce.checks_menu.addSeparator()
    # Revising (default): every check. Drafting: spelling and grammar
    # only. Auto switches as you write.
    mode_menu = ce.checks_menu.addMenu("Mode")
    from PyQt6.QtGui import QActionGroup
    ce._phase_group = QActionGroup(ce)
    ce._phase_actions = {}
    for key, label, tip in (
            ("auto", "Switch as I write", "Drafting while you add new text at the end; "
                                          "revising when you edit inside the chapter."),
            ("drafting", "Drafting — spelling and grammar", "Spelling, grammar and the "
                                                              "quiet margin notes; style "
                                                              "and overuse wait."),
            ("revising", "Revising — every check", "All checks, all the time.")):
        act = mode_menu.addAction(label)
        act.setCheckable(True)
        act.setToolTip(tip)
        ce._phase_group.addAction(act)
        act.triggered.connect(lambda _=False, k=key: ce._set_phase_setting(k))
        ce._phase_actions[key] = act
    mode_menu.setToolTipsVisible(True)
    ce._phase_actions["revising"].setChecked(True)
    ce._focus_action = ce.checks_menu.addAction("Focus: top issues per paragraph")
    ce._focus_action.setCheckable(True)
    ce._focus_action.setToolTip("While revising, mark only each paragraph's two most "
                                  "important issues (spelling and grammar first).")
    ce._focus_action.toggled.connect(ce._set_focus)
    ce.checks_menu.addSeparator()
    from src.ui import review_cards                                    # D.19: as cards
    ce.checks_menu.addAction("Style issues panel…", lambda *_: review_cards.style_issues(
        ce)).setToolTip(review_cards.STYLE_TIP)
    ce.checks_menu.addAction("Check consistency (names, spellings)…", lambda *_: review_cards
                               .consistency(ce)).setToolTip(review_cards.CONSISTENCY_TIP)
    from src.ui import final_sweep; final_sweep.add_to_checks_menu(ce)   # 9.1
    ce.checks_btn.setMenu(ce.checks_menu)
    toolbar.addWidget(ce.checks_btn)
    # Initial state: spelling, grammar, overuse on; style off.
    for key in ("spell", "grammar", "overuse"):
        ce._check_actions[key].blockSignals(True)
        ce._check_actions[key].setChecked(True)
        ce._check_actions[key].blockSignals(False)
    ce._update_checks_button()

    toolbar.addSeparator()

    # AI Rephrase action - compact
    rephrase_action = QAction("✨", ce)
    rephrase_action.setShortcut("Ctrl+R")
    rephrase_action.setToolTip("AI Rephrase selected text (Ctrl+R)")
    rephrase_action.triggered.connect(ce._rephrase_selection)
    toolbar.addAction(rephrase_action)

    toolbar.addSeparator()

    # Annotation actions - compact
    annotation_action = QAction("📝", ce)
    annotation_action.setShortcut("Ctrl+Shift+N")
    annotation_action.triggered.connect(lambda: ce._add_annotation())
    annotation_action.setToolTip("Add annotation at current line (Ctrl+Shift+N)")

    view_annotations_action = QAction("📋", ce)
    view_annotations_action.triggered.connect(ce._view_annotations_list)
    view_annotations_action.setToolTip("View all annotations")
    from src.ui import write_toolbar                                  # D.7: one 📝 ▾
    write_toolbar.annotations_button(toolbar, annotation_action, view_annotations_action)

    toolbar.addSeparator()

    # Text-to-Speech — one split button: click reads / pauses, the
    # arrow holds the rest.
    ce.tts_speak_btn = QToolButton()
    from src.ui.layout_words import READ_ALOUD, SPEECH_SCRIPT
    ce.tts_speak_btn.setText(READ_ALOUD)
    ce.tts_speak_btn.setToolTip("Read the chapter aloud (or the selection)")
    ce.tts_speak_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
    ce.tts_speak_btn.setStyleSheet("QToolButton { font-size: 12px; padding: 2px 6px; }")
    ce.tts_speak_btn.clicked.connect(ce._tts_speak_chapter)
    tts_menu = QMenu(ce.tts_speak_btn)
    ce.tts_stop_btn = tts_menu.addAction("⏹ Stop reading", ce._tts_stop)
    ce.tts_stop_btn.setEnabled(False)
    ce.tts_read_range_btn = tts_menu.addAction("Read chapters…", ce._tts_speak_chapter_range)
    ce.tts_generate_btn = tts_menu.addAction(f"🎙 {SPEECH_SCRIPT}", ce._tts_generate_document)
    ce.tts_speak_btn.setMenu(tts_menu)
    from src.ui import listen_mark                                    # 6.1: Listen and mark
    listen_mark.install(ce, tts_menu)
    toolbar.addWidget(ce.tts_speak_btn)

    editor_layout.addWidget(toolbar)
    ce._parts = SimpleNamespace(layout=layout, editor_widget=editor_widget,
                                editor_layout=editor_layout)


def _page(ce: Any) -> None:
    """The title row, the page with its margin, the scene marks' line, the sheet and the line above it."""
    editor_layout = ce._parts.editor_layout
    # Chapter title
    title_layout = QHBoxLayout()
    title_label = QLabel("Chapter Title:")
    title_layout.addWidget(title_label)

    ce.title_edit = QTextEdit()
    grow_with_text(ce.title_edit)     # U.3a: one line, up to three, no fixed height
    ce.title_edit.setPlaceholderText("Enter chapter title...")
    ce.title_edit.textChanged.connect(ce.content_changed.emit)
    title_layout.addWidget(ce.title_edit)

    editor_layout.addLayout(title_layout)

    # Main editor with annotation margin
    editor_container = QHBoxLayout()
    editor_container.setContentsMargins(0, 0, 0, 0)
    editor_container.setSpacing(0)

    # Main editor - use enhanced editor
    ce.editor = EnhancedTextEditor()
    ce.editor.setPlaceholderText("Start writing your chapter...")
    from src.ui.kind_words import app_text; app_text(ce.editor)  # G.19: the kind's word
    ce.editor.textChanged.connect(ce._on_text_changed)
    ce.editor.add_to_dictionary_callback = ce._save_word_to_project_dictionary
    # Readability is recomputed after a short pause (whole chapter, or
    # the selection when one is made).
    ce._readability_timer = QTimer(ce)
    ce._readability_timer.setSingleShot(True)
    ce._readability_timer.setInterval(700)
    ce._readability_timer.timeout.connect(ce._update_readability)
    ce.editor.selectionChanged.connect(ce._readability_timer.start)

    # Connect TTS progress signal for status updates
    ce.editor.tts_progress.connect(ce._on_tts_progress)
    ce.editor.tts_started.connect(ce._on_tts_started)
    ce.editor.tts_stopped.connect(ce._on_tts_stopped)
    ce.editor.tts_error.connect(ce._on_tts_error_display)

    # Set default font
    font = QFont("Times New Roman", 12)
    ce.editor.setFont(font)

    # Override the EnhancedTextEditor's context menu with our own
    # Disconnect the default handler first
    try:
        ce.editor.customContextMenuRequested.disconnect()
    except:
        pass

    # Connect our custom context menu
    ce.editor.customContextMenuRequested.connect(ce._show_context_menu)

    # Set up context lookup callbacks if project is available
    if ce.project:
        ce._setup_context_lookup()

    # Annotation margin area
    from src.ui.manuscript_editor import AnnotationMarginArea
    ce.annotation_margin = AnnotationMarginArea(ce.editor)
    ce.annotation_margin.annotation_clicked.connect(ce._on_margin_clicked)

    # Connect editor updates to margin repaints
    # QTextEdit uses verticalScrollBar signals instead of updateRequest
    ce.editor.verticalScrollBar().valueChanged.connect(ce._update_margin_area_scroll)
    ce.editor.textChanged.connect(ce.annotation_margin.update)

    editor_container.addWidget(ce.annotation_margin)
    editor_container.addWidget(ce.editor)
    from src.ui import scene_marks_ui; scene_marks_ui.install(ce)  # 7.4: scene markers' margin line
    from src.ui import page_sheet; page_sheet.wrap(ce, editor_container)   # N.6: one white sheet

    # "Where you left off" — one line above the text (see Companion tab).
    from src.ui.companion_panel import CompanionBanner
    ce.companion_banner = CompanionBanner()
    editor_layout.addWidget(ce.companion_banner)
    editor_layout.addLayout(editor_container)
    from src.ui import page_sheet; page_sheet.head(ce, editor_layout, editor_container)   # N.6


def _status(ce: Any) -> None:
    """The line at the foot: the counts, Analyze ▾, Draft ▾ and ◧ Panel."""
    editor_layout = ce._parts.editor_layout
    editor_widget = ce._parts.editor_widget
    # Bottom toolbar - compact buttons for small screens
    bottom_toolbar = QHBoxLayout()
    bottom_toolbar.setSpacing(4)

    # Word count
    ce.word_count_label = ElidedLabel("Words: 0")      # U.3a: these give up width
    # rather than widen the window (the side panel needed 1,094 px)
    ce.word_count_label.setStyleSheet("font-size: 11px;")
    bottom_toolbar.addWidget(ce.word_count_label)

    # Flesch-Kincaid readability (chapter, or the current selection)
    ce.readability_label = ElidedLabel("", least_chars=3)
    ce.readability_label.setStyleSheet(text_style("ink_soft", 11, extra="padding-left: 8px;"))
    ce.readability_label.setTextFormat(Qt.TextFormat.RichText)
    bottom_toolbar.addWidget(ce.readability_label)

    # Grammar engine status (LanguageTool starting / ready / basic rules)
    ce.grammar_status_label = ElidedLabel("", least_chars=3)
    ce.grammar_status_label.setStyleSheet(text_style("ink_soft", 10, extra="padding-left: 8px;"))
    bottom_toolbar.addWidget(ce.grammar_status_label)
    from src.ui import write_frame; write_frame.dress_status(ce)     # N.5: figures in mono
    ce.editor.writing_highlighter.grammar_status.connect(
        ce.grammar_status_label.setText)

    bottom_toolbar.addStretch()

    menu_btn_style = plain_look("QToolButton", 11, "4px 9px")

    def menu_button(text: str, tip: str) -> Tuple[QToolButton, QMenu]:
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tip)
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        btn.setStyleSheet(menu_btn_style)
        menu = QMenu(btn)
        menu.setToolTipsVisible(True)
        btn.setMenu(menu)
        bottom_toolbar.addWidget(btn)
        return btn, menu

    # AI analysis of this chapter
    ce.analyze_btn, analyze = menu_button("🔍 Analyze ▾", "Critiques and AI analysis of this chapter")
    from src.ui.feedback_one_way import CRITIQUE, REPORT         # LF.5: Feedback's More reports ▾ has these
    analyze.addAction("Critique this chapter…", ce.chapter_critique_requested.emit).setProperty(REPORT, CRITIQUE)
    analyze.addSeparator()
    for label, slot, tip in (
            ("Promises && character consistency", "promises",
             "Check the chapter against story promises and character profiles"),
            ("Prose — tone, style && voice", "prose",
             "Analyze tone, style and voice with AI"),
            ("Characters", "characters",
             "Check character consistency against character profiles"),
            ("Worldbuilding", "world",
             "Check worldbuilding consistency in this chapter"),
            ("Plot && pacing", "plot",
             "Check plot adherence and pacing against the story plan"),
            ("Writing hints", "hints", "Get AI writing hints")):
        # D.5: each runs as a report in the Critique (analysis_menu)
        act = analyze.addAction(label, lambda _=False, key=slot: __import__(   # D.19: a card
            "src.ui.review_cards", fromlist=["x"]).analyze(ce, key))
        act.setToolTip(tip + __import__("src.ui.review_cards", fromlist=["x"]).ANALYZE_TIP)
        act.setProperty(REPORT, slot)
    # "Check consistency…" is in Checks ▾ alone (LF.6).

    # Drafts, import / export, formatting
    ce.draft_btn, draft = menu_button("📄 Draft ▾", "Versions, Word import / export, formatting")
    draft.addAction("Save a version", ce._save_revision).setToolTip(    # LF.6: was "Save draft"
        "Save a version: keep a copy of this chapter as it is now")
    draft.addAction("Earlier versions…", ce._view_revisions).setToolTip(   # was "View drafts…"
        "Earlier versions: read, compare or go back to one you saved")
    draft.addSeparator()
    draft.addAction("Import from Word…", ce._import_from_word)
    draft.addAction("Export to Word…", ce._export_to_word)
    draft.addSeparator()
    draft.addAction("Clean up formatting", ce._clean_formatting).setToolTip(
        "Normalize spacing, fonts and paragraph breaks; remove pasted rich-text quirks")

    # One toggle for the side panel (Planner / Style / Feedback tabs)
    ce.toggle_planner_btn = QPushButton("◧ Panel")
    ce.toggle_planner_btn.setCheckable(True)
    from src.ui import layout_words
    ce.toggle_planner_btn.setToolTip(
        layout_words.PANEL_TIP)   # E.4
    plain(ce.toggle_planner_btn, 11, "3px 10px", bold=True)
    ce.toggle_planner_btn.clicked.connect(ce._toggle_side_panel)
    bottom_toolbar.addWidget(ce.toggle_planner_btn)

    editor_layout.addLayout(bottom_toolbar)

    # Add editor widget to splitter
    ce.main_splitter.addWidget(editor_widget)


def _panel(ce: Any) -> None:
    """The side panel's frame, with its Hide ✕."""
    # Right side - tabbed panel for Planner and Feedback (initially hidden)
    ce.right_panel = QTabWidget()
    ce.right_panel.setVisible(False)
    ce.right_panel.setMinimumWidth(300)
    ce.right_panel.setStyleSheet("QTabWidget::pane { border: none; } QTabBar::tab { font-size: 11px; padding: 4px 10px; }"
                                   + plain_look(size=13, pad="8px 16px"))   # D.8: every side-panel button plain but the main one
    from src.ui import tab_names; tab_names.whole(ce.right_panel, 11)   # D.13c: whole tab names
    from src.ui import seen; ce.right_panel.setStyleSheet(ce.right_panel.styleSheet() + seen.field_edges())   # LF.8b
    # A ✕ on the tab bar closes the panel; ◧ Panel (bottom right) and the
    # "Where you left off" Details button bring it back.
    from src.ui.companion_panel import close_button
    ce.close_panel_btn = close_button(
        "Hide the side panel — reopen it with ◧ Panel at the bottom right",
        label="Hide ✕")
    ce.close_panel_btn.clicked.connect(ce._hide_right_panel)
    ce.right_panel.setCornerWidget(ce.close_panel_btn, Qt.Corner.TopRightCorner)
    ce.right_panel.currentChanged.connect(lambda _i: ce._sync_panel_state())


def _planner(ce: Any) -> None:
    """Planner, and its note while the plan is empty."""
    ce.planner_widget = ChapterPlannerWidget()
    ce.planner_widget.plan_changed.connect(ce._on_plan_changed)
    ce.planner_widget.set_context_provider(ce._get_planner_context)
    ce.planner_widget.set_chapter_content_provider(lambda: ce.editor.toPlainText())
    # Bubble per-beat AI-help requests up so MainWindow can
    # route them into the outline chat.
    ce.planner_widget.beat_ai_help_requested.connect(
        ce._on_beat_ai_help_requested)
    # Bubble "Clear Plot Arc" up — tag with our chapter id so
    # MainWindow finds the right chapter without depending on
    # current_chapter_editor (the cross-chapter race we hit on
    # outline writes applies here too if the user manages to
    # click clear during a chapter switch).
    ce.planner_widget.events_cleared.connect(
        lambda: ce.events_cleared.emit(
            getattr(ce.chapter, "id", "") or ""))
    ce.planner_widget.events_replaced.connect(
        lambda: ce.events_replaced.emit(
            getattr(ce.chapter, "id", "") or ""))
    ce.planner_widget.set_outline_text_provider(
        lambda: getattr(getattr(ce.chapter, "planning", None), "outline", "") or "")
    ce.planner_widget.set_selection_provider(
        lambda: ce.editor.textCursor().selectedText().replace("\u2029", "\n"))
    ce.right_panel.addTab(ce.planner_widget, "Planner")
    from src.ui import quiet; quiet.plan(ce)   # E.9: its note, while the plan is empty


def _style_menu(ce: Any) -> None:
    """The style checks' menu and the switches the project remembers."""
    ce.editor.style_rewrite_requested.connect(ce._rewrite_span_with_ai)
    from src.ui import style_checks_menu; style_checks_menu.install(ce)   # D.3
    ce.editor.phase_changed.connect(lambda _p: ce._update_checks_button())


def _feedback(ce: Any) -> None:
    """Feedback's list."""
    from src.ui.feedback_widget import FeedbackWidget
    ce.feedback_widget = FeedbackWidget()
    ce.feedback_widget.feedback_changed.connect(ce._on_plan_changed)
    ce.feedback_widget.set_chapter_content_provider(lambda: ce.editor.toPlainText())
    ce.right_panel.addTab(ce.feedback_widget, "Feedback")


def _companion(ce: Any) -> None:
    """The Companion."""
    # Companion: where you left off, notes as you write, reader's eye,
    # story memory.
    from src.ui.companion_panel import CompanionController
    ce.companion = CompanionController(ce)


def _tabs(ce: Any) -> None:
    """Feedback's sources, Chat, Feedback holding the Companion, Preview, and the tabs' order."""
    from src.ui import feedback_sources; feedback_sources.install(ce)   # D.13c: one Feedback tab
    from src.ui import chat_side; chat_side.add_tab(ce)   # D.18
    from src.ui import feedback_whole; feedback_whole.build(ce)   # E.4: Feedback holds the Companion
    from src.ui import preview_tab; preview_tab.add_tab(ce)   # E.7: Preview, the first tab
    from src.ui import panel_tabs; panel_tabs.follow(ce.right_panel)   # E.4: Preview · Planner · Feedback · Chat


def _frame(ce: Any) -> None:
    """The panel beside the page."""
    ce.main_splitter.addWidget(ce.right_panel)

    # Set initial splitter sizes (100% editor when panel hidden)
    ce.main_splitter.setSizes([1000, 0])
    from src.ui import panel_width; panel_width.frame(ce)   # S.27b: a resize goes to the page
    # Dragging the divider all the way closes the panel properly, so
    # ◧ Panel and Details still know to reopen it.
    ce.main_splitter.splitterMoved.connect(lambda _p, _i: ce._on_splitter_moved())


def _in_editor(ce: Any) -> None:
    """The page and the panel, side by side, in the editor."""
    layout = ce._parts.layout
    layout.addWidget(ce.main_splitter)


def _ribbon(ce: Any) -> None:
    """The ribbon, the line of where you left off, and the one line of tools."""
    from src.ui import write_ribbon; write_ribbon.build(ce)          # D.13: Home · Review · Insert · Draft
    from src.ui import left_off_ribbon; left_off_ribbon.install(ce)  # D.13c: the line moves to the ribbon
    from src.ui import write_line; write_line.dress(ce)              # E.3, LF.6: one line
    del ce._parts


STEPS: Tuple[Tuple[str, Callable[[Any], None]], ...] = (
    ("tools", _tools),
    ("page", _page),
    ("status", _status),
    ("panel", _panel),
    ("planner", _planner),
    ("style_menu", _style_menu),
    ("feedback", _feedback),
    ("companion", _companion),
    ("tabs", _tabs),
    ("frame", _frame),
    ("in_editor", _in_editor),
    ("ribbon", _ribbon),
)
NAMES: Tuple[str, ...] = tuple(name for name, _step in STEPS)


def build(ce: Any) -> None:
    """``ChapterEditor._init_ui``'s call line: every step, at once."""
    while not built(ce):
        step(ce)


def done(ce: Any) -> int:
    """How many steps have been run on ``ce``."""
    return getattr(ce, "_steps_done", 0)


def built(ce: Any) -> bool:
    return done(ce) >= len(STEPS)


def step(ce: Any) -> str:
    """The next step on ``ce``; its name."""
    n = done(ce)
    name, work = STEPS[n]
    ce._steps_done = n + 1          # before: a step that fails is not run twice
    work(ce)
    return name


def given(ce: Any) -> None:
    """What reads the chapter, run once the editor has one (step 2 of SP.17
    found it): the line above the page names it."""
    head = getattr(ce, "page_head", None)
    if head is not None:
        head.refresh()
