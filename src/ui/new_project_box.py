"""File ▸ New Project: one box with the name and the kind (F.1, F.0 §6).

    ┌ New Project ───────────────────────────────┐
    │ Name   [ Night Shift                     ] │
    │ Kind   [ Novel                         ▾ ] │
    │        Novels and novellas, as before.     │
    │                        [ Cancel ] [ Create ] │
    └────────────────────────────────────────────┘

It replaces the name-only box (``QInputDialog``), so there is still exactly
one dialog. Novel is chosen at the start. Projects opened from disk are
never asked anything: with no kind, they are Novels.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout, QWidget,
)

from src.models import project_kind as pk
from src.ui.styles import T  # the theme's tokens (N.4)


class NewProjectBox(QDialog):
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("New Project")
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("The project's name")
        form.addRow("Name", self.name_edit)
        self.kind_combo = QComboBox()
        for k in pk.ORDER:
            self.kind_combo.addItem(pk.label(k), k)
        self.kind_combo.setToolTip("What this project is. It can be changed later in "
                                   "Revise ▸ Prose Profile.")
        form.addRow("Kind", self.kind_combo)
        self.about = QLabel(pk.about(pk.NOVEL))
        self.about.setWordWrap(True)
        self.about.setStyleSheet(f"color: {T['note-text']};")
        form.addRow("", self.about)
        lay.addLayout(form)
        self.kind_combo.currentIndexChanged.connect(
            lambda _i: self.about.setText(pk.about(self.kind())))
        buttons = QDialogButtonBox()
        buttons.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        self.create_btn = buttons.addButton("Create", QDialogButtonBox.ButtonRole.AcceptRole)
        self.create_btn.setDefault(True)
        self.create_btn.setEnabled(False)
        self.name_edit.textChanged.connect(
            lambda t: self.create_btn.setEnabled(bool(t.strip())))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.setMinimumWidth(min(420, max(300, self.sizeHint().width())))

    def kind(self) -> str:
        return self.kind_combo.currentData() or pk.NOVEL

    def chosen(self) -> Tuple[str, str]:
        return self.name_edit.text().strip(), self.kind()


def ask(parent: Optional[QWidget] = None) -> Tuple[str, str]:
    """(name, kind), or ("", "novel") when cancelled."""
    box = NewProjectBox(parent)
    if box.exec() == QDialog.DialogCode.Accepted:
        return box.chosen()
    return "", pk.NOVEL


def set_kind(project: Any, kind: str) -> None:
    """The kind chosen in the box (a Novel writes nothing)."""
    try:
        pk.set_kind(project, kind if kind in pk.KINDS else pk.NOVEL)
    except Exception as e:
        print(f"[new project] kind not set: {e}")
