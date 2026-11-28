""""A server…" in a task's model picker (piece V.6).

Settings ▸ Per-Task Models (and the CreativeOS settings' Per-Task Models)
offer one more choice in every task's list: **A server…**. It asks for
the server's address and model name, and a key only if the server wants
one; **Test** lists the models the server offers (``/v1/models``) or says
why it could not be reached, and fills the model list. OK puts the
server in the task's row; the row is saved with Settings as before.

The key is kept the way the cloud keys are, in the settings file, by the
server's address (``task_server.remember_key``), when OK is pressed.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout,
    QWidget,
)

from src.ui import ui_kit

INTRO = ("Any OpenAI-compatible server: llama.cpp, vLLM, Ollama, LM Studio and others. "
         "Only this task uses it; the app-wide server under Model Configuration stays "
         "as it is. If the server doesn’t answer, the task’s usual model stands in and "
         "you are told once.")


class TaskServerDialog(QDialog):
    """Address, model name, optional key, and a Test link."""

    def __init__(self, task_label: str = "", spec: str = "",
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        from src.ai import task_server
        from src.config.creativeos_config import parse_task_model_spec
        self.setWindowTitle(f"A server for {task_label}" if task_label else "A server")
        current = parse_task_model_spec(spec or "")
        if current.get("kind") != "server":
            current = {"url": "", "model": ""}
        lay = QVBoxLayout(self)
        m = ui_kit.DIALOG_MARGIN
        lay.setContentsMargins(m, m, m, m)
        lay.setSpacing(ui_kit.GAP)
        intro = QLabel(INTRO)
        intro.setWordWrap(True)
        intro.setStyleSheet(ui_kit.text_style("ink_soft", 11))
        lay.addWidget(intro)

        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.url = QLineEdit(current.get("url", ""))
        self.url.setPlaceholderText("e.g. 192.168.1.50:8080")
        form.addRow("Address:", self.url)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setCurrentText(current.get("model", ""))
        self.model.lineEdit().setPlaceholderText("blank = the server’s default")
        self.model.setMinimumContentsLength(12)
        self.model.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        form.addRow("Model name:", self.model)
        self.key = QLineEdit(task_server.key_for(current.get("url", ""))
                             if current.get("url") else "")
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("optional, only if the server asks for one")
        form.addRow("Key:", self.key)
        lay.addLayout(form)

        self.test_link = QLabel("<a href='test'>Test</a> (lists the server’s models)")
        self.test_link.setTextFormat(Qt.TextFormat.RichText)
        self.test_link.setWordWrap(True)
        self.test_link.linkActivated.connect(lambda _l: self.test())
        lay.addWidget(self.test_link)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status.setStyleSheet(ui_kit.text_style("ink_faint", 11))
        lay.addWidget(self.status)
        lay.addStretch(1)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                        | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self._ok)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self._task = None
        ui_kit.fit_to_screen(self, 520, 360, min_width=320, min_height=280)

    # ── Test ─────────────────────────────────────────────────────────

    def test(self, run=None) -> None:
        """List the server's models in the background (``run`` replaces the
        background runner in tests)."""
        from src.ai import task_server
        url, key = self.url.text().strip(), self.key.text().strip()
        if not url:
            self.show_result({"ok": False, "message": "Enter the server’s address first.",
                              "models": []})
            return
        self.status.setText("Asking the server for its models…")
        work = lambda: task_server.test(url, key)          # noqa: E731
        if run is not None:
            self.show_result(run(work))
            return
        from src.ui.background import run_background

        def done(result, error):
            self.show_result(result or {"ok": False, "message": error or "No answer.",
                                        "models": []})
        self._task = run_background(work, done, owner=self, label="task-server-test")

    def show_result(self, result: Dict[str, Any]) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        ok = bool(result.get("ok"))
        self.status.setStyleSheet(ui_kit.text_style("success_ink" if ok else "error_ink", 11))
        self.status.setText(("✓ " if ok else "✗ ") + str(result.get("message") or ""))
        models = list(result.get("models") or [])
        if models:
            current = self.model.currentText().strip()
            self.model.clear()
            self.model.addItems(models)
            self.model.setCurrentText(current or models[0])

    # ── OK ───────────────────────────────────────────────────────────

    def spec(self) -> str:
        from src.ai import task_server
        url = self.url.text().strip()
        return task_server.spec_for(url, self.model.currentText().strip()) if url else ""

    def _ok(self) -> None:
        from src.ai import task_server
        if not self.url.text().strip():
            self.status.setStyleSheet(ui_kit.text_style("error_ink", 11))
            self.status.setText("✗ Enter the server’s address, or Cancel.")
            return
        task_server.remember_key(self.url.text().strip(), self.key.text().strip())
        task_server.reset()                    # a fresh try with the new details
        try:
            from src.ai import voice_llm
            voice_llm.forget()                 # rebuilt with the new key
        except Exception:
            pass
        self.accept()


def ask_for_server(task_label: str, spec: str, parent: Optional[QWidget]) -> Optional[str]:
    """Open the box; the server spec on OK, None on Cancel."""
    dlg = TaskServerDialog(task_label, spec, parent)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return dlg.spec()
