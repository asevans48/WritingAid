"""Pick a scope (current chapter / entire book) and an office format
(Word, RTF, TXT, ODT, ODS) for a manuscript export.

When the project has scene markers (7.4), one tick, "Mark scene breaks",
puts the standard centred "#" at each marked scene in the exported copy
only. Unticked by default: the export is the text exactly as written.
Given the project (D.13b), the tick starts as the writer last left it for
that project, and is remembered when the export goes ahead.

In a project with novellas (F.14), the whole-book choice also asks which
manuscript: the open one (as before), another on its own, or the whole
project as a compilation (``export_choice.ExportChoice``)."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QLabel, QRadioButton, QVBoxLayout,
)

from src.export.manuscript_exporter import DOCUMENT_FORMATS


class ExportDocumentDialog(QDialog):
    """Small chooser used by File → Export Chapter / Book. Exposes
    ``scope()`` ("chapter" | "book"), ``fmt()`` (format key) and
    ``extension()`` after the writer accepts it."""

    def __init__(
        self, has_current_chapter: bool, parent=None, scene_marks: bool = False,
        project=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export Chapter / Book")
        v = QVBoxLayout(self)
        v.addWidget(QLabel("Export the current chapter or the whole "
                           "book, in the format you choose."))

        form = QFormLayout()
        self._book_radio = QRadioButton("Entire book")
        self._chapter_radio = QRadioButton("Current chapter")
        self._scope = QButtonGroup(self)
        self._scope.addButton(self._book_radio)
        self._scope.addButton(self._chapter_radio)
        if has_current_chapter:
            self._chapter_radio.setChecked(True)
        else:
            self._chapter_radio.setEnabled(False)
            self._chapter_radio.setToolTip(
                "Open a chapter in the editor to export just that one.")
            self._book_radio.setChecked(True)
        form.addRow("Scope", self._book_radio)
        # F.14: with novellas, which manuscript (or all of them) is the book.
        self.choice_widget = None
        from src.ui.export_choice import ExportChoice, has_novellas
        if project is not None and has_novellas(project):
            self.choice_widget = ExportChoice(project, self, show_call=False)
            self.choice_widget.setContentsMargins(20, 0, 0, 0)
            form.addRow("", self.choice_widget)
            self.choice_widget.setEnabled(self._book_radio.isChecked())
            self._book_radio.toggled.connect(self.choice_widget.setEnabled)
        form.addRow("", self._chapter_radio)

        self._format = QComboBox()
        for key, label, ext in DOCUMENT_FORMATS:
            self._format.addItem(label, (key, ext))
        form.addRow("Format", self._format)
        # 7.4: only when there are markers to mark.
        self._marks = QCheckBox("Mark scene breaks")
        self._marks.setToolTip("Put the standard centred “#” at each scene you marked, in the "
                               "exported copy only. Your text is not changed.")
        self._has_marks = bool(scene_marks)
        self._project = project
        if self._has_marks and project is not None:     # D.13b: as last left
            from src.data import scene_marks as marks_store
            self._marks.setChecked(marks_store.export_tick(project))
        self._marks.setVisible(self._has_marks)
        if scene_marks:
            form.addRow("", self._marks)
        v.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        v.addWidget(buttons)
        if self.choice_widget is not None:              # taller: scrolls on a small screen
            self.choice_widget.comp.setVisible(True)    # sized for the compilation
            want = self.sizeHint()
            self.choice_widget._update()
            from src.ui.ui_kit import scroll_dialog
            scroll_dialog(self, max(460, want.width()), want.height() + 30)

    def accept(self) -> None:
        if self.picked_widget() is not None:            # F.14
            if self.choice_widget.empty():
                from src.ui.export_choice import _say
                self.choice_widget.hint.setText(_say(self._project, (
                    "No chapters to export. Choose another manuscript, or tick one with "
                    "chapters.")))
                return
            self.choice_widget.remember()
        if self._has_marks and self._project is not None:   # D.13b: remembered
            try:
                from src.data import scene_marks as marks_store
                marks_store.remember_export_tick(self._project, self._marks.isChecked())
            except Exception as e:                  # never block the export
                print(f"[export] scene-break tick not remembered: {e}")
        super().accept()

    def picked_widget(self):
        return self.choice_widget if self.choice_widget is not None \
            and self._book_radio.isChecked() else None

    def picked(self):
        """F.14: what the whole-book export writes (an ``export_choice.Choice``),
        or None without novellas or for the current chapter."""
        w = self.picked_widget()
        return w.choice() if w is not None else None

    def scope(self) -> str:
        return "chapter" if self._chapter_radio.isChecked() else "book"

    def fmt(self) -> str:
        return self._format.currentData()[0]

    def extension(self) -> str:
        return self._format.currentData()[1]

    def mark_scenes(self) -> bool:
        """The "Mark scene breaks" tick (7.4)."""
        return self._has_marks and self._marks.isChecked()

    def format_label(self) -> str:
        return self._format.currentText()
