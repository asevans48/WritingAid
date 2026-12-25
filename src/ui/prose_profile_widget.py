"""Prose Profile widget for setting project tone, style, voice, and genre targets."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QGroupBox, QPushButton, QMessageBox
)
from PyQt6.QtCore import pyqtSignal

from src.models.project import ProseProfile
from src.ui.styles import T  # the theme's tokens (N.4)
from src.ui.styles import COLORS  # the theme's tokens (N.4)
from src.ui.seen import word_ink


class ProseProfileWidget(QWidget):
    """Widget for editing the project's target prose profile."""

    content_changed = pyqtSignal()
    kind_changed = pyqtSignal()          # the project's kind, true-story tick or a word (F.1)
    checks_changed = pyqtSignal()        # a check switched on or off in the Checks row (F.2)
    length_changed = pyqtSignal()        # the pace or a target in the Length row (F.3)

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        # The tab scrolls, so the targets and "This chapter" (prose_profile_chapter)
        # fit a small screen.
        from PyQt6.QtWidgets import QFrame, QScrollArea
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = self.content_layout = QVBoxLayout(content)
        layout.setSpacing(12)

        # Header
        header = QLabel("Prose Profile")
        header.setStyleSheet("font-size: 18px; font-weight: bold; padding: 10px;")
        layout.addWidget(header)

        desc = QLabel(
            "Define the target tone, style, voice, and genre for your project. "
            "Below, the chapter open in Write is measured against them; its full review "
            "(Prose, in Feedback's More reports ▾) reads it against all of them."
        )
        desc.setWordWrap(True)
        from src.ui.kind_words import app_text; app_text(desc)          # F.15: the kind's words
        desc.setStyleSheet(f"padding: 0 10px 10px 10px; color: {T['note-text']};")
        layout.addWidget(desc)

        # Fields
        fields_group = QGroupBox("Project Targets")
        fields_layout = QVBoxLayout()
        fields_layout.setSpacing(10)

        # F.1: what this work is (Kind, A true story, Words), at the top.
        from src.ui.project_kind_row import KindRow
        self.kind_row = KindRow()
        self.kind_row.changed.connect(self.kind_changed.emit)
        self.kind_row.changed.connect(self.content_changed.emit)
        fields_layout.addWidget(self.kind_row)
        # F.2: which checks the project runs (the kind sets the starting switches).
        from src.ui.kind_checks_row import ChecksRow
        self.checks_row = ChecksRow()
        self.kind_row.changed.connect(self.checks_row._fill)
        self.checks_row.changed.connect(self.checks_changed.emit)
        fields_layout.addWidget(self.checks_row)
        # F.3: pace and length targets (every kind but Novel; hidden for a Novel).
        from src.ui.length_row import LengthRow
        self.length_row = LengthRow()
        self.kind_row.changed.connect(self.length_row._fill)
        self.length_row.changed.connect(self.length_changed.emit)
        fields_layout.addWidget(self.length_row)
        # G.13: which of the writer's voices (only where there is a choice).
        from src.ui.voice_row import VoiceRow
        self.voice_row = VoiceRow()
        self.kind_row.changed.connect(self.voice_row._fill)
        fields_layout.addWidget(self.voice_row)

        self.tone_edit = self._add_field(
            fields_layout, "Tone",
            "Emotional tone you're aiming for (e.g. dark, tense, whimsical, intimate, foreboding)"
        )
        self.style_edit = self._add_field(
            fields_layout, "Style",
            "Prose style (e.g. minimalist, ornate, cinematic, conversational, literary)"
        )
        self.voice_edit = self._add_field(
            fields_layout, "Voice",
            "Narrative voice (e.g. sardonic first-person, intimate third-person, clinical, poetic)"
        )
        self.genre_edit = self._add_field(
            fields_layout, "Genre",
            "Genre and subgenre (e.g. noir thriller, southern gothic, space opera, literary fiction)"
        )

        # Notes as a larger text area
        notes_label = QLabel("Additional Notes")
        notes_label.setStyleSheet("font-weight: bold;")
        fields_layout.addWidget(notes_label)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText(
            "Any extra guidance: comparable authors you're emulating, specific qualities to hit or avoid, etc."
        )
        self.notes_edit.setMaximumHeight(120)
        self.notes_edit.textChanged.connect(self.content_changed.emit)
        fields_layout.addWidget(self.notes_edit)

        fields_group.setLayout(fields_layout)
        layout.addWidget(fields_group)

        layout.addStretch()
        from src.ui import prose_profile_page; prose_profile_page.build(self, header, desc)   # N.14

    def _add_field(self, parent_layout, label_text: str, placeholder: str) -> QLineEdit:
        """Add a labeled line edit field."""
        lbl = QLabel(label_text)
        lbl.setStyleSheet("font-weight: bold;")
        parent_layout.addWidget(lbl)
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        edit.setStyleSheet(f"padding: 6px; border-radius: 4px; border: 1px solid {word_ink('border_strong', 'card', least=3.0)};")
        edit.textChanged.connect(self.content_changed.emit)
        parent_layout.addWidget(edit)
        return edit

    def set_project(self, project):
        """The project whose kind and words the Kind row shows (F.1)."""
        self.kind_row.set_project(project)
        self.checks_row.set_project(project)                  # F.2
        self.length_row.set_project(project)                  # F.3
        self.voice_row.set_project(project)                   # G.13
        line = getattr(getattr(self, "page", None), "genre_line", None)
        if line is not None:                                  # A.49: the kind decides
            line.refresh()

    def load_data(self, profile: ProseProfile):
        """Load prose profile data into the widget."""
        self.tone_edit.setText(profile.tone)
        self.style_edit.setText(profile.style)
        self.voice_edit.setText(profile.voice)
        self.genre_edit.setText(profile.genre)
        self.notes_edit.setPlainText(profile.notes)
        from src.ui import prose_profile_page; prose_profile_page.load(self, profile)   # N.14

    def get_data(self) -> ProseProfile:
        """Get prose profile data from the widget."""
        profile = ProseProfile(
            tone=self.tone_edit.text().strip(),
            style=self.style_edit.text().strip(),
            voice=self.voice_edit.text().strip(),
            genre=self.genre_edit.text().strip(),
            notes=self.notes_edit.toPlainText().strip(),
        )
        from src.ui import prose_profile_page; prose_profile_page.store(self, profile)   # N.14
        return profile
