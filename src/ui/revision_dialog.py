"""Draft management dialog with side-by-side comparison and file-based storage.

**A saved copy to compare with (G.2).** Opened with ``saved_copy=(name,
text)`` (Adapted from's **Show what changed**), the list and the Compare
against list also hold that copy, chosen first: it is shown with what
changed since marked (struck through: gone; green: added), beside the
current draft. It is not a draft: the buttons that change drafts say so
and do nothing with it.
"""

from datetime import datetime
from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QSplitter, QListWidget,
    QListWidgetItem, QTextEdit, QLabel, QPushButton, QComboBox,
    QMessageBox, QWidget, QInputDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from src.models.project import Chapter, ChapterRevision
from src.models import missing_version
from src.ui import blank_version, missing_version_ui  # LF.8c, LF.23b
from src.ui.styles import SYSTEM_FONT
from src.ui.ui_kit import PALETTE, make_main, make_remove, plain  # one look (D.8)
from src.ui.theme import color as _tc, qcolor as _tq
from src.ui.seen import word_ink


def _age_label(timestamp) -> str:
    """Return a human-readable age string like '3 days ago' or 'just now'."""
    if not timestamp:
        return ""
    now = datetime.now()
    delta = now - timestamp
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    if days < 30:
        return f"{days}d ago"
    months = days // 30
    if months < 12:
        return f"{months}mo ago"
    years = days // 365
    return f"{years}y ago"


CURRENT = "Current version (latest)"
SAVED_COPY = "saved_copy"         # the identifier of a saved copy shown to compare (G.2)


class RevisionDialog(QDialog):
    """A chapter's earlier versions, with side-by-side comparison. LF.6 named
    them so on screen ("drafts" are the manuscript's); in the code, and in what
    is kept, they are revisions as before."""

    revision_restored = pyqtSignal(str, str)  # content, html_content
    edit_alongside = pyqtSignal(int)  # draft_number to show in side-by-side

    def __init__(self, chapter: Chapter, project_dir: Path,
                 current_content: str = "", current_html: str = "",
                 parent=None, saved_copy=None):
        super().__init__(parent)
        self._saved_copy = saved_copy           # (name, text) to compare with (G.2)
        self.chapter = chapter
        self.project_dir = project_dir
        self.current_content = current_content
        self.current_html = current_html
        self._restored = False
        self._edit_alongside_rev = None
        self.page = None                # the open page that shows the chapter, if one does (LF.8c)

        self.setWindowTitle(f"Earlier versions - {chapter.title}")
        self.setMinimumSize(1000, 650)
        self.resize(1200, 700)

        self._init_ui()
        from src.ui.ui_kit import scroll_dialog    # a small screen scrolls (U.3b)
        scroll_dialog(self, 1200, 700)
        self._populate_revision_list()
        self._populate_compare_combo()

        if self.revision_list.count() > 0:
            self.revision_list.setCurrentRow(1 if self._saved_copy else 0)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # === Left panel: draft list + buttons ===
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        list_label = QLabel("Versions")
        list_label.setStyleSheet("font-weight: bold; font-size: 13px; padding: 4px;")
        left_layout.addWidget(list_label)

        self.revision_list = QListWidget()
        self.revision_list.setMinimumWidth(240)
        self.revision_list.setStyleSheet(f"""
            QListWidget {{
                border: 1px solid {PALETTE['border_strong']};
                border-radius: 6px;
                font-size: 12px;
            }}
            QListWidget::item {{
                padding: 8px 6px;
                border-bottom: 1px solid {PALETTE['border']};
            }}
            QListWidget::item:selected {{
                background-color: {word_ink('primary', 'on-primary')};
                color: {_tc('on-primary')};
            }}
        """)
        self.revision_list.currentRowChanged.connect(self._on_revision_selected)
        left_layout.addWidget(self.revision_list)

        new_blank_btn = QPushButton("New blank version")
        plain(new_blank_btn, 12, "8px 12px")
        new_blank_btn.clicked.connect(self._create_blank_revision)
        left_layout.addWidget(new_blank_btn)

        snapshot_btn = QPushButton("Save a version")
        make_main(snapshot_btn, pad="8px 12px", size=12)
        snapshot_btn.clicked.connect(self._snapshot_current)
        left_layout.addWidget(snapshot_btn)

        edit_btn = QPushButton("Edit Alongside Selected")
        plain(edit_btn, 12, "8px 12px")
        edit_btn.clicked.connect(self._edit_alongside_selected)
        left_layout.addWidget(edit_btn)

        restore_btn = QPushButton("Go back to this version")
        plain(restore_btn, 12, "8px 12px")
        restore_btn.clicked.connect(self._restore_selected)
        left_layout.addWidget(restore_btn)

        promote_btn = QPushButton("⬆ Copy to a new version")
        promote_btn.setToolTip(
            "Copy the selected version into a new one and work on that. The "
            "version you copied is kept as it is.")
        plain(promote_btn, 12, "8px 12px")
        promote_btn.clicked.connect(self._promote_selected)
        left_layout.addWidget(promote_btn)

        delete_btn = QPushButton("Delete Selected")
        make_remove(delete_btn, pad="8px 12px", size=12)
        delete_btn.clicked.connect(self._delete_selected)
        left_layout.addWidget(delete_btn)

        main_splitter.addWidget(left_panel)

        # === Right panel: side-by-side comparison ===
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        compare_bar = QHBoxLayout()
        compare_bar.addWidget(QLabel("Compare against:"))
        self.compare_combo = QComboBox()
        self.compare_combo.setMinimumWidth(200)
        self.compare_combo.currentIndexChanged.connect(self._on_compare_changed)
        compare_bar.addWidget(self.compare_combo)
        compare_bar.addStretch()

        self.left_wc_label = QLabel("")
        self.left_wc_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
        self.right_wc_label = QLabel("")
        self.right_wc_label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
        compare_bar.addWidget(self.left_wc_label)
        compare_bar.addWidget(QLabel("  |  "))
        compare_bar.addWidget(self.right_wc_label)

        right_layout.addLayout(compare_bar)

        pane_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left pane: selected draft
        left_pane_widget = QWidget()
        left_pane_layout = QVBoxLayout(left_pane_widget)
        left_pane_layout.setContentsMargins(0, 0, 0, 0)
        self.left_pane_label = QLabel("Selected version")
        self.left_pane_label.setStyleSheet("font-weight: bold; font-size: 12px; padding: 2px;")
        left_pane_layout.addWidget(self.left_pane_label)

        self.left_pane = QTextEdit()
        self.left_pane.setReadOnly(True)
        self.left_pane.setFont(QFont(SYSTEM_FONT, 10))
        self.left_pane.setStyleSheet(f"""
            QTextEdit {{
                border: 1px solid {PALETTE['border_strong']};
                border-radius: 6px;
                padding: 8px;
                background-color: {PALETTE['surface']};
            }}
        """)
        left_pane_layout.addWidget(self.left_pane)
        pane_splitter.addWidget(left_pane_widget)

        # Right pane: compare target
        right_pane_widget = QWidget()
        right_pane_layout = QVBoxLayout(right_pane_widget)
        right_pane_layout.setContentsMargins(0, 0, 0, 0)
        self.right_pane_label = QLabel(CURRENT)
        self.right_pane_label.setStyleSheet("font-weight: bold; font-size: 12px; padding: 2px;")
        right_pane_layout.addWidget(self.right_pane_label)

        self.right_pane = QTextEdit()
        self.right_pane.setReadOnly(True)
        self.right_pane.setFont(QFont(SYSTEM_FONT, 10))
        self.right_pane.setStyleSheet(f"""
            QTextEdit {{
                border: 1px solid {PALETTE['border_strong']};
                border-radius: 6px;
                padding: 8px;
                background-color: {PALETTE['surface']};
            }}
        """)
        right_pane_layout.addWidget(self.right_pane)
        pane_splitter.addWidget(right_pane_widget)

        right_layout.addWidget(pane_splitter)
        main_splitter.addWidget(right_panel)

        main_splitter.setSizes([260, 740])
        layout.addWidget(main_splitter)

        # Bottom close button
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()
        close_btn = QPushButton("Close")
        plain(close_btn, 13, "8px 24px")  # was grey with white words: looked disabled
        close_btn.clicked.connect(self.close)
        bottom_bar.addWidget(close_btn)
        layout.addLayout(bottom_bar)

    def _draft_label_for_rev(self, rev: ChapterRevision) -> str:
        """Build a descriptive label for a draft entry in the list."""
        age = _age_label(rev.timestamp)
        wc = rev.word_count or (len(rev.content.split()) if rev.content else 0)
        date_str = rev.timestamp.strftime("%b %d, %Y %H:%M") if rev.timestamp else ""
        notes_str = f" - {rev.notes}" if rev.notes else ""
        active = " [IN USE]" if rev.revision_number == self.chapter.active_revision_number else ""
        return f"Version #{rev.revision_number}{notes_str}{active}\n{date_str}  ({age})  |  {wc} words"

    def _draft_combo_label(self, rev: ChapterRevision) -> str:
        """Build a label for the compare combo."""
        age = _age_label(rev.timestamp)
        notes_str = f" - {rev.notes}" if rev.notes else ""
        return f"Version #{rev.revision_number}{notes_str} ({age})"

    def _populate_revision_list(self):
        self.revision_list.clear()

        # Current draft (virtual entry)
        wc = len(self.current_content.split()) if self.current_content else 0
        current_item = QListWidgetItem(f"{CURRENT}\n{wc} words")
        current_item.setData(Qt.ItemDataRole.UserRole, "current")
        self.revision_list.addItem(current_item)
        if self._saved_copy:                    # G.2: the copy to compare with
            name, text = self._saved_copy
            item = QListWidgetItem(f"{name}\n{self._word_count(text)} words · not a version")
            item.setData(Qt.ItemDataRole.UserRole, SAVED_COPY)
            item.setToolTip("A saved copy of the chapter, shown to compare with. "
                            "What changed since is marked.")
            self.revision_list.addItem(item)

        # Saved drafts (newest first)
        for rev in reversed(self.chapter.revisions):
            label = self._draft_label_for_rev(rev)
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, rev.revision_number)
            self.revision_list.addItem(item)

    def _populate_compare_combo(self):
        self.compare_combo.clear()
        self.compare_combo.addItem(CURRENT, "current")
        if self._saved_copy:                    # G.2
            self.compare_combo.addItem(self._saved_copy[0], SAVED_COPY)

        for rev in reversed(self.chapter.revisions):
            self.compare_combo.addItem(
                self._draft_combo_label(rev),
                rev.revision_number
            )

    def _get_revision_content(self, identifier) -> tuple:
        """Get (plain_text, html_content) for a draft identifier."""
        if identifier == "current":
            return self.current_content, self.current_html
        if identifier == SAVED_COPY:
            return (self._saved_copy[1] if self._saved_copy else ""), ""

        for rev in self.chapter.revisions:
            if rev.revision_number == identifier:
                # Try loading from disk if content is empty
                if not rev.content and rev.file_path:
                    rev.content = missing_version.words_of(    # LF.23b: "" when it cannot be read
                        self.chapter, self.project_dir, rev.revision_number)
                return rev.content, blank_version.html_for(rev.content, rev.html_content)

        return "", ""

    def _word_count(self, text: str) -> int:
        return len(text.split()) if text and text.strip() else 0

    def _pane_title(self, identifier) -> str:
        """Build a pane title with age info."""
        if identifier == "current":
            return CURRENT
        if identifier == SAVED_COPY and self._saved_copy:
            return self._saved_copy[0]
        for rev in self.chapter.revisions:
            if rev.revision_number == identifier:
                age = _age_label(rev.timestamp)
                notes = f" - {rev.notes}" if rev.notes else ""
                return f"Version #{identifier}{notes}  ({age})"
        return f"Version #{identifier}"

    def _on_revision_selected(self, row: int):
        if row < 0:
            return
        item = self.revision_list.item(row)
        if not item:
            return

        identifier = item.data(Qt.ItemDataRole.UserRole)
        content, html = self._get_revision_content(identifier)

        self.left_pane_label.setText(self._pane_title(identifier))

        if identifier == SAVED_COPY:            # G.2: what changed since, marked
            from src.ai.rewrite_quality import diff_html
            from src.ui import side_look        # N.7: the diff washes in Nocturne
            self.left_pane_label.setText(self._pane_title(identifier)
                                         + " · what changed since is marked")
            self.left_pane.setHtml(diff_html(content, self.current_content, *side_look.diff_styles()))
        elif html:
            self.left_pane.setHtml(html)
        else:
            self.left_pane.setPlainText(content)

        self.left_wc_label.setText(f"Selected: {self._word_count(content)} words")

    def _on_compare_changed(self, index: int):
        if index < 0:
            return

        identifier = self.compare_combo.itemData(index)
        content, html = self._get_revision_content(identifier)

        self.right_pane_label.setText(self._pane_title(identifier))

        if html:
            self.right_pane.setHtml(html)
        else:
            self.right_pane.setPlainText(content)

        self.right_wc_label.setText(f"Compare: {self._word_count(content)} words")

    def _create_blank_revision(self):
        notes, ok = QInputDialog.getText(
            self, blank_version.TITLE,
            f"{blank_version.KEPT}\nA note to know it by (optional):", text="Blank draft"
        )
        if not ok:
            return

        if blank_version.new(self, self.chapter, self.project_dir, notes or "Blank draft",
                             self.page) is None:
            return
        self.current_content, self.current_html = "", ""

        self._populate_revision_list()
        self._populate_compare_combo()
        self.revision_list.setCurrentRow(1)

    def _snapshot_current(self):
        notes, ok = QInputDialog.getText(
            self, "Save a version",
            "A note to know it by (optional):"
        )
        if not ok:
            return

        self.chapter.add_revision(
            notes=notes,
            content=self.current_content or None,
            html_content=self.current_html or None,
            project_dir=self.project_dir
        )

        self._populate_revision_list()
        self._populate_compare_combo()

        QMessageBox.information(
            self, "Version saved",
            f"Saved as Version #{self.chapter.active_revision_number}."
        )

    def _edit_alongside_selected(self):
        """Open side-by-side editor with selected draft as reference."""
        row = self.revision_list.currentRow()
        if row < 0:
            return

        item = self.revision_list.item(row)
        identifier = item.data(Qt.ItemDataRole.UserRole)
        if identifier == SAVED_COPY:                # G.2: shown to compare, not a draft
            self._not_a_draft()
            return

        if identifier == "current":
            QMessageBox.information(
                self, "Already Current",
                "Select an earlier version to edit alongside."
            )
            return

        self._edit_alongside_rev = identifier
        self.edit_alongside.emit(identifier)
        self.accept()

    def _restore_selected(self):
        row = self.revision_list.currentRow()
        if row < 0:
            return

        item = self.revision_list.item(row)
        identifier = item.data(Qt.ItemDataRole.UserRole)
        if identifier == SAVED_COPY:                # G.2: shown to compare, not a draft
            self._not_a_draft()
            return

        if identifier == "current":
            QMessageBox.information(self, "Already Active",
                                   "This is already the current version.")
            return
        if missing_version_ui.refused(self, self.chapter, identifier, self.project_dir):   # LF.23b
            return

        reply = QMessageBox.question(
            self, "Go back to this version",
            f"Go back to Version #{identifier}?\n\n"
            "What you have now is saved as a version first, so you don't lose any work.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Auto-save current draft
        self.chapter.add_revision(
            notes="Auto-saved before restore",
            content=self.current_content or None,
            html_content=self.current_html or None,
            project_dir=self.project_dir
        )

        # Set selected as active
        self.chapter.set_active_revision(identifier, self.project_dir)
        self.chapter.html_content = blank_version.html_for(self.chapter.content,
                                                           self.chapter.html_content)
        self.current_content = self.chapter.content
        self.current_html = self.chapter.html_content
        self._restored = True
        self.revision_restored.emit(self.chapter.content, self.chapter.html_content)

        self._populate_revision_list()
        self._populate_compare_combo()

        QMessageBox.information(
            self, "Version changed",
            f"You are now working on Version #{identifier}.\n"
            "What you had before was saved as a version."
        )

    def _promote_selected(self):
        """Promote the selected revision to a NEW revision (never overwrites)."""
        row = self.revision_list.currentRow()
        if row < 0:
            return
        item = self.revision_list.item(row)
        identifier = item.data(Qt.ItemDataRole.UserRole)
        if identifier == SAVED_COPY:                # G.2: shown to compare, not a draft
            self._not_a_draft()
            return

        if identifier == "current":
            QMessageBox.information(
                self, "Already Active",
                "This is the version you are working on: there is nothing to copy.")
            return
        if missing_version_ui.refused(self, self.chapter, identifier, self.project_dir):   # LF.23b
            return

        # Auto-snapshot the current draft so edits aren't lost when we switch
        self.chapter.add_revision(
            notes="Auto-saved before promote",
            content=self.current_content or None,
            html_content=self.current_html or None,
            project_dir=self.project_dir,
        )

        label, ok = QInputDialog.getText(
            self, "Copy to a new version",
            f"Copying Version #{identifier} to a new version.\n"
            "A note to know it by (optional):",
            text="")
        if not ok:
            return

        new_rev = self.chapter.promote_revision(
            int(identifier), label=label.strip())
        if new_rev is None:
            QMessageBox.warning(
                self, "Not Found",
                f"Version #{identifier} could not be found.")
            return

        # Persist the new revision to disk if we have a project dir
        if self.project_dir and self.chapter.folder_path:
            try:
                file_name = f"revision_{new_rev.revision_number:03d}.md"
                new_rev.file_path = f"{self.chapter.folder_path}/{file_name}"
                full_path = self.project_dir / new_rev.file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(new_rev.content, encoding='utf-8')
            except Exception as e:
                print(f"[RevisionDialog] Could not write promoted revision: {e}")

        # Update the editor's view and current state
        self.current_content = self.chapter.content
        self.current_html = self.chapter.html_content
        self._restored = True
        self.revision_restored.emit(self.chapter.content, self.chapter.html_content)

        self._populate_revision_list()
        self._populate_compare_combo()

        QMessageBox.information(
            self, "Version copied",
            f"Version #{new_rev.revision_number} is a copy of Version #{identifier}, "
            "which is kept as it was.")

    def _delete_selected(self):
        row = self.revision_list.currentRow()
        if row < 0:
            return

        item = self.revision_list.item(row)
        identifier = item.data(Qt.ItemDataRole.UserRole)
        if identifier == SAVED_COPY:                # G.2: shown to compare, not a draft
            self._not_a_draft()
            return

        if identifier == "current":
            QMessageBox.warning(self, "Cannot Delete",
                               "Cannot delete the current version.")
            return

        if identifier == self.chapter.active_revision_number:
            QMessageBox.warning(self, "Cannot Delete",
                               "Cannot delete the version you are working on. Go back to another first.")
            return

        reply = QMessageBox.question(
            self, "Delete version",
            f"Permanently delete Version #{identifier}?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Delete file from disk
        for rev in self.chapter.revisions:
            if rev.revision_number == identifier and rev.file_path:
                full_path = self.project_dir / rev.file_path
                if full_path.exists():
                    full_path.unlink()

        self.chapter.revisions = [
            r for r in self.chapter.revisions
            if r.revision_number != identifier
        ]

        self._populate_revision_list()
        self._populate_compare_combo()

    def _not_a_draft(self) -> None:
        QMessageBox.information(
            self, "A saved copy",
            "This saved copy is shown to compare with; it is not a version. To go back to it, "
            "use Revert to Saved Copy on the chapter's right-click.")
