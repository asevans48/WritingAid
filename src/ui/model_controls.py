"""What the Models page reads and sets, in each Settings window (N.18).

The page (``model_pages``) never names a window's controls. It asks one
of these:

* :class:`WriteControls`: Write's Settings (``settings_dialog``): the keys,
  Primary AI, the model server group, the local model, the L.9 model list
  (the dialog itself is the list's host).
* :class:`LauncherControls`: the launcher's CreativeOS Settings
  (``creativeos_settings_dialog``): the same settings in its own fields,
  with a :class:`LocalHost` that gives it the L.9 list, limits and
  download (it had only the whole catalog before).

Each window's save reads its own controls as before, so nothing stored
changes (rule 11).
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGroupBox, QLabel, QLineEdit, QListWidget,
    QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget,
)

ONLINE = [("claude", "Claude", "Anthropic"), ("chatgpt", "ChatGPT", "OpenAI"),
          ("gemini", "Gemini", "Google")]


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


def _text(w: Any) -> str:
    if isinstance(w, QComboBox):
        return (w.currentText() or "").strip()
    return (w.text() or "").strip()


def _set_text(w: Any, value: str) -> None:
    if isinstance(w, QComboBox):
        i = w.findText(value)
        if i < 0 and not w.isEditable():         # a fixed list: the new name joins it,
            w.addItem(value)                     # or it would be dropped in silence
            i = w.count() - 1
        if i >= 0:
            w.setCurrentIndex(i)
        else:
            w.setCurrentText(value)
    else:
        w.setText(value)


def _hide_label(w: QWidget) -> None:
    """The label of a form row whose field moves to the page."""
    parent = w.parentWidget()
    while parent is not None:
        lay = parent.layout()
        if isinstance(lay, QFormLayout):
            label = lay.labelForField(w)
            if label is not None:
                label.setVisible(False)
                return
        parent = parent.parentWidget()


class Controls:
    """The common reading and setting; subclasses name the widgets."""

    key_edits: dict
    model_boxes: dict
    host: Any = None
    routing = "Task Routing"                     # where a task gets its own model

    # ── Online models ──
    def online_key(self, p: str) -> str:
        return _text(self.key_edits[p])

    def set_online_key(self, p: str, value: str) -> None:
        self.key_edits[p].setText(value)

    def online_model(self, p: str) -> str:
        return _text(self.model_boxes[p])

    def set_online_model(self, p: str, value: str) -> None:
        if value:
            _set_text(self.model_boxes[p], value)

    def online_models(self, p: str) -> List[str]:
        box = self.model_boxes[p]
        if isinstance(box, QComboBox):
            return [box.itemText(i) for i in range(box.count())]
        return [_text(box)] if _text(box) else []

    # ── The main model ──
    def main(self) -> Tuple[str, str]:
        """("local", id), ("online", provider) or ("server", address)."""
        if self.enable.isChecked() and self.prefer.isChecked():
            return "local", self.local_id()
        p = self.primary()
        if p == "server":
            return "server", self.server()[0]
        return "online", p

    def use_local(self, model_id: str) -> None:
        self.set_local_id(model_id)
        self.enable.setChecked(True)
        self.prefer.setChecked(True)

    def use_primary(self, p: str) -> None:
        self.prefer.setChecked(False)
        self.set_primary(p)

    # to be named by each window
    def primary(self) -> str: ...
    def set_primary(self, p: str) -> None: ...
    def server(self) -> Tuple[str, str]: ...
    def set_server(self, url: str, model: str, key: str = "") -> None: ...
    def local_id(self) -> str: ...
    def set_local_id(self, model_id: str) -> None: ...

    def signals(self) -> list:
        """What, when changed, changes the list."""
        out = [e.textChanged for e in self.key_edits.values()]
        out += [self.enable.toggled, self.prefer.toggled]
        return out


# ── Write's Settings ─────────────────────────────────────────────────────

class WriteControls(Controls):
    NEEDS = ("model_list", "local_model_combo", "enable_local_models", "prefer_local_model",
             "default_llm_combo", "server_url_edit", "server_model_combo", "hf_api_key_edit",
             "download_progress", "download_status_label", "model_details_label",
             "limits_box", "show_all_models", "claude_key_edit", "chatgpt_key_edit",
             "gemini_key_edit", "claude_model_combo", "openai_model_combo",
             "gemini_model_combo")
    WORDS = {"claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini", "server": "Server"}

    def __init__(self, dlg: Any):
        self.dlg = dlg
        self.host = dlg
        self.key_edits = {"claude": dlg.claude_key_edit, "chatgpt": dlg.chatgpt_key_edit,
                          "gemini": dlg.gemini_key_edit}
        self.model_boxes = {"claude": dlg.claude_model_combo, "chatgpt": dlg.openai_model_combo,
                            "gemini": dlg.gemini_model_combo}
        self.enable, self.prefer = dlg.enable_local_models, dlg.prefer_local_model

    @classmethod
    def missing(cls, dlg: Any) -> List[str]:
        return [n for n in cls.NEEDS if not isinstance(getattr(dlg, n, None), QWidget)]

    def primary(self) -> str:
        return self.dlg.default_llm_combo.currentText().lower()

    def set_primary(self, p: str) -> None:
        self.dlg.default_llm_combo.setCurrentText(self.WORDS.get(p, p))

    def server(self) -> Tuple[str, str]:
        return _text(self.dlg.server_url_edit), _text(self.dlg.server_model_combo)

    def set_server(self, url: str, model: str, key: str = "") -> None:
        self.dlg.server_url_edit.setText(url)
        _set_text(self.dlg.server_model_combo, model)
        edit = getattr(self.dlg, "server_key_edit", None)
        if key and isinstance(edit, QLineEdit) and not edit.text().strip():
            edit.setText(key)

    def local_id(self) -> str:
        c = self.dlg.local_model_combo
        return (c.currentData() or c.currentText() or "").strip()

    def set_local_id(self, model_id: str) -> None:
        c = self.dlg.local_model_combo
        i = c.findData(model_id)
        if i >= 0:
            c.setCurrentIndex(i)
        else:
            c.setEditText(model_id)

    def server_editor(self) -> Optional[QWidget]:
        """The Model server group, moved whole onto the page."""
        w = self.dlg.server_url_edit.parentWidget()
        while w is not None and not (isinstance(w, QGroupBox) and w.title() == "Model server"):
            w = w.parentWidget()
        return w

    def hf_parts(self) -> List[QWidget]:
        parts = [self.dlg.hf_api_key_edit]
        shown = getattr(self.dlg, "show_hf_key", None)
        if isinstance(shown, QWidget):
            parts.append(shown)
        return parts

    def signals(self) -> list:
        d = self.dlg
        return super().signals() + [d.server_url_edit.textChanged,
                                    d.default_llm_combo.currentIndexChanged,
                                    d.local_model_combo.currentTextChanged]


# ── The launcher's Settings ──────────────────────────────────────────────

class LocalHost(QWidget):
    """The L.9 list, details, limits and download for a window that had
    none: what ``local_models_page`` needs, hidden, owned by the window."""

    def __init__(self, controls: "LauncherControls", parent: QWidget):
        super().__init__(parent)
        self.controls = controls
        self.setVisible(False)
        self.group = QGroupBox("Download Models", self)
        lay = QVBoxLayout(self.group)
        self.model_list = QListWidget()
        self.model_details_label = QLabel("")
        self.model_details_label.setWordWrap(True)
        self.model_details_label.setTextFormat(Qt.TextFormat.RichText)
        self.download_progress = QProgressBar()
        self.download_progress.setVisible(False)
        self.download_status_label = QLabel("")
        self.download_status_label.setWordWrap(True)
        self.download_status_label.setVisible(False)
        self.download_btn = QPushButton("Download Selected Model")
        self.local_model_combo = QComboBox()
        self.local_model_combo.setEditable(True)
        for w in (self.model_list, self.model_details_label, self.download_progress,
                  self.download_status_label, self.download_btn):
            lay.addWidget(w)
        self.model_list.currentRowChanged.connect(self._on_model_selected)
        self._download_worker = None
        self._downloading = ""
        from src.ui import local_models_page
        local_models_page.install(self, self.group)

    @property
    def settings(self) -> dict:                  # what ``in_use`` reads
        return {"local_model_id": self.controls.local_id()}

    def _populate_model_list(self) -> None:
        from src.ui import local_models_page
        local_models_page.populate(self)

    def _on_model_selected(self, row: int) -> None:
        from src.ui import local_models_page
        local_models_page.selected(self, row)

    def _download_selected_model(self) -> None:
        """As Write's Settings downloads: asks, then a worker with a bar."""
        from src.ui import local_models_page
        row = self.model_list.currentRow()
        model = self.model_list.item(row).data(Qt.ItemDataRole.UserRole) if row >= 0 else None
        if model is None or self._download_worker is not None:
            return
        if not local_models_page.room_to_download(self):
            return
        size = (f"This will download about {model.size_gb:g} GB.\n" if model.size_gb
                else "Its size is not known until the download starts.\n")
        if not local_models_page.ask(self.window(), f"Download {model.display_name}?\n\n"
                                     f"{size}It is kept in your Hugging Face cache.",
                                     "Download the model"):
            return
        from src.ui.model_picker_widget import ModelDownloadWorker
        self.download_progress.setVisible(True)
        self.download_progress.setRange(0, 0)
        self.download_status_label.setVisible(True)
        self.download_status_label.setText("Starting the download…")
        token = self.controls.dlg.hf_token.text().strip() or None
        self._downloading = model.model_id
        self._download_worker = ModelDownloadWorker(
            model.model_id, bool(getattr(model, "requires_trust_remote_code", False)), token)
        self._download_worker.progress.connect(self._progress)
        self._download_worker.finished.connect(self._finished)
        self._download_worker.start()

    def _progress(self, status: str, pct: int) -> None:
        if _deleted(self):
            return
        self.download_status_label.setText(status)
        if pct < 0:
            self.download_progress.setRange(0, 0)
        else:
            self.download_progress.setRange(0, 100)
            self.download_progress.setValue(pct)

    def _finished(self, ok: bool, message: str) -> None:
        self._download_worker = None
        if _deleted(self):                       # the window closed meanwhile (rule 15)
            return
        self.download_progress.setVisible(False)
        self.download_status_label.setVisible(False)
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is not None:
            (QMessageBox.information if ok else QMessageBox.warning)(
                self.window(), "Download complete" if ok else "Download failed", message)
        self._populate_model_list()
        picker = getattr(self.controls.dlg, "model_picker", None)
        if ok and picker is not None and not _deleted(picker):
            try:                                 # Per-Task Models' lists follow
                picker._populate_model_list()
                picker.model_downloaded.emit(self._downloading)
            except Exception:
                pass

    def stop(self) -> None:
        w = self._download_worker
        if w is not None and w.isRunning():
            w.cancel()
            w.wait(2000)


class LauncherControls(Controls):
    routing = "Per-Task Models"
    NEEDS = ("claude_key", "openai_key", "gemini_key", "hf_token", "claude_model",
             "openai_model", "gemini_model", "server_url", "server_model", "server_key",
             "enable_local_cb", "prefer_local_cb", "local_model_id", "provider_combo")

    def __init__(self, dlg: Any):
        self.dlg = dlg
        self.key_edits = {"claude": dlg.claude_key, "chatgpt": dlg.openai_key,
                          "gemini": dlg.gemini_key}
        self.model_boxes = {"claude": dlg.claude_model, "chatgpt": dlg.openai_model,
                            "gemini": dlg.gemini_model}
        self.enable, self.prefer = dlg.enable_local_cb, dlg.prefer_local_cb
        self.host = LocalHost(self, dlg)
        self._server_box: Optional[QWidget] = None

    @classmethod
    def missing(cls, dlg: Any) -> List[str]:
        return [n for n in cls.NEEDS if not isinstance(getattr(dlg, n, None), QWidget)]

    def primary(self) -> str:
        return self.dlg.provider_combo.currentData() or "claude"

    def set_primary(self, p: str) -> None:
        c = self.dlg.provider_combo
        i = c.findData(p)
        if i >= 0:
            c.setCurrentIndex(i)

    def server(self) -> Tuple[str, str]:
        return _text(self.dlg.server_url), _text(self.dlg.server_model)

    def set_server(self, url: str, model: str, key: str = "") -> None:
        self.dlg.server_url.setText(url)
        self.dlg.server_model.setText(model)
        if key and not self.dlg.server_key.text().strip():
            self.dlg.server_key.setText(key)

    def local_id(self) -> str:
        return _text(self.dlg.local_model_id)

    def set_local_id(self, model_id: str) -> None:
        self.dlg.local_model_id.setText(model_id)

    def server_editor(self) -> QWidget:
        """The model server's three fields, moved from the old Cloud
        Models form into a form of their own on the page."""
        if self._server_box is None:
            box = QWidget()
            form = QFormLayout(box)
            form.setContentsMargins(0, 0, 0, 0)
            for words, w in (("Address:", self.dlg.server_url), ("Model:", self.dlg.server_model),
                             ("API key:", self.dlg.server_key)):
                _hide_label(w)
                form.addRow(words, w)
            self._server_box = box
        return self._server_box

    def hf_parts(self) -> List[QWidget]:
        _hide_label(self.dlg.hf_token)
        show = QCheckBox("Show key")
        show.toggled.connect(lambda on: self.dlg.hf_token.setEchoMode(
            QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        return [self.dlg.hf_token, show]

    def signals(self) -> list:
        d = self.dlg
        return super().signals() + [d.server_url.textChanged, d.provider_combo.currentIndexChanged,
                                    d.local_model_id.textChanged]
