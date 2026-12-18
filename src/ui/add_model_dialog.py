"""Settings ▸ Models ▸ Add a model… (2 Dec), as Cline sets up a model.

Three kinds:

* **OpenAI-compatible server** (vLLM, llama.cpp, LM Studio, Ollama,
  LiteLLM…): its base address, its key if it needs one, the model's name
  (List models asks the server, off the screen's thread), a name to show.
  Saved as the Local Models Hub saves a server (``model_sources``), the key
  where the task servers' keys are kept (``task_server.remember_key``),
  never in the list's file. Every task's list in Per-Task Models then
  offers it.
* **Hugging Face**: an id or a huggingface.co link; added to the writer's
  own models (``save_custom_model``), then downloaded by the page (it asks
  first).

  **For Search by meaning (an embedding model)** (X.7b): a tick, set by
  itself when the id is known as one (its files, ``embedding_models.KNOWN``,
  the writer's list, or Hugging Face's word, asked off the screen's
  thread); ticked, the model goes in the embedding list
  (``embedding_models.add_own``), never ``custom_models.json``, and the
  token boxes are hidden.

* **Online** (N.18): Claude, ChatGPT or Gemini, the model and its key.
  Nothing is written here: the page puts the key and model in the
  window's own fields, which its Save keeps as before.

The first two take the model's limits (context window, max input tokens, max output
tokens) and the writer's words for what it is and what it is good for
(``model_limits``). Nothing is written until Add is pressed.
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from src.ai import model_limits

KINDS = (("server", "OpenAI-compatible server"), ("hf", "Hugging Face (download)"),
         ("online", "Online (Claude, ChatGPT, Gemini)"))
ONLINE = (("claude", "Claude (Anthropic)"), ("chatgpt", "ChatGPT (OpenAI)"),
          ("gemini", "Gemini (Google)"))
MAX_TOKENS = 10_000_000


def token_box(value: int = 0, automatic: str = "") -> QSpinBox:
    """A box for a figure in tokens; 0 shows ``automatic`` when given."""
    box = QSpinBox()
    box.setRange(0, MAX_TOKENS)
    box.setSingleStep(1024)
    box.setGroupSeparatorShown(True)
    box.setSuffix(" tokens")
    if automatic:
        box.setSpecialValueText(automatic)
    box.setValue(int(value or 0))
    return box


class AddModelDialog(QDialog):
    """Returns, after ``exec()``, :attr:`result_entry`: what was added."""

    def __init__(self, parent: Optional[QWidget] = None,
                 online_models: Optional[Callable[[str], List[str]]] = None,
                 first: str = "server"):
        super().__init__(parent)
        self._online_models = online_models or (lambda p: [])
        self.setWindowTitle("Add a model")
        self.result_entry: Dict[str, Any] = {}
        self._listing: Optional[threading.Thread] = None
        self._listed: Optional[Any] = None
        root = QVBoxLayout(self)

        about = QFormLayout()                      # one form: the labels line up
        self.form = about
        self.kind = QComboBox()
        for key, words in KINDS:
            self.kind.addItem(words, key)
        about.addRow("Where it runs:", self.kind)
        self.server_rows = self._server_rows(about)
        self.hf_rows = self._hf_rows(about)
        self.online_rows = self._online_rows(about)

        self.name = QLineEdit()
        self.name.setPlaceholderText("How the lists name it (optional)")
        about.addRow("Name:", self.name)
        self.description = QLineEdit()
        self.description.setPlaceholderText("What it is, in a line (optional)")
        about.addRow("Description:", self.description)
        self.uses = QLineEdit()
        self.uses.setPlaceholderText("What it is good for: critique, drafting… (optional)")
        about.addRow("Good for:", self.uses)
        self.context = token_box(model_limits.ADDED_CONTEXT, "As the server reports")
        self.context.setToolTip("Context window: the most the model reads and writes in one "
                                "request. The server's own limit, or lower.")
        about.addRow("Context window:", self.context)
        self.max_input = token_box(0, "Automatic")
        self.max_input.setToolTip("Max input tokens: the most the app sends it. Automatic: the "
                                  "context window less the reply.")
        about.addRow("Max input tokens:", self.max_input)
        self.max_output = token_box(model_limits.DEFAULT_OUTPUT)
        self.max_output.setToolTip("Max output tokens: the longest reply the app asks for.")
        about.addRow("Max output tokens:", self.max_output)
        root.addLayout(about)

        self.problem = QLabel("")
        self.problem.setWordWrap(True)
        self.problem.setObjectName("addModelProblem")
        root.addWidget(self.problem)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.add_btn = self.buttons.addButton("Add", QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.accepted.connect(self._add)
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.setMinimumWidth(460)
        self.about_rows = [self.context, self.max_input, self.max_output]   # not for online
        i = self.kind.findData(first)
        self.kind.setCurrentIndex(i if i >= 0 else 0)
        self.kind.currentIndexChanged.connect(self._kind_changed)
        self._kind_changed(self.kind.currentIndex())

    # ── The two kinds ───────────────────────────────────────────────

    def _server_rows(self, form: QFormLayout) -> list:
        self.url = QLineEdit()
        self.url.setPlaceholderText("http://localhost:8000/v1")
        form.addRow("Base URL:", self.url)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText("Only if the server asks for one")
        form.addRow("API key:", self.key)
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        self.model_id = QComboBox()
        self.model_id.setEditable(True)
        self.model_id.lineEdit().setPlaceholderText("The model's name on the server")
        row.addWidget(self.model_id, 1)
        self.list_btn = QPushButton("List models")
        self.list_btn.setToolTip("List models: ask the server which models it offers.")
        self.list_btn.clicked.connect(self._list_models)
        row.addWidget(self.list_btn)
        form.addRow("Model ID:", holder)
        return [self.url, self.key, holder]

    def _hf_rows(self, form: QFormLayout) -> list:
        self.hf_id = QLineEdit()
        self.hf_id.setPlaceholderText("org/name, or a huggingface.co link")
        form.addRow("Model:", self.hf_id)
        self.embedding = QCheckBox("For Search by meaning (an embedding model)")
        self.embedding.setToolTip("For Search by meaning (an embedding model): it finds your "
                                  "notes and passages by what they mean. It cannot write, so it "
                                  "is never offered for a task.")
        self.embedding.clicked.connect(lambda _on: setattr(self, "_kind_set_by_writer", True))
        self.embedding.toggled.connect(lambda _on: self._embedding_ticked())
        form.addRow("", self.embedding)
        self._kind_set_by_writer = False
        self._kind_asked: Dict[str, str] = {}
        self._kind_timer = QTimer(self)
        self._kind_timer.setSingleShot(True)
        self._kind_timer.setInterval(500)
        self._kind_timer.timeout.connect(self._guess_kind)
        self.hf_id.textChanged.connect(lambda _t: self._kind_timer.start())
        self.trust = QCheckBox("Trust remote code (some Qwen and Phi models need it)")
        form.addRow("", self.trust)
        self.hf_note = QLabel("It is downloaded once added; the page asks first.")
        self.hf_note.setWordWrap(True)
        form.addRow("", self.hf_note)
        return [self.hf_id, self.embedding, self.trust, self.hf_note]

    def _online_rows(self, form: QFormLayout) -> list:
        self.provider = QComboBox()
        for key, words in ONLINE:
            self.provider.addItem(words, key)
        form.addRow("Model from:", self.provider)
        self.online_model = QComboBox()
        self.online_model.setEditable(True)
        self.online_model.lineEdit().setPlaceholderText("The model's name")
        form.addRow("Model:", self.online_model)
        self.online_key = QLineEdit()
        self.online_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.online_key.setPlaceholderText("Its API key")
        form.addRow("API key:", self.online_key)
        self.provider.currentIndexChanged.connect(self._online_names)
        self._online_names()
        return [self.provider, self.online_model, self.online_key]

    def _online_names(self, *_):
        names = list(self._online_models(self.provider.currentData()) or [])
        self.online_model.clear()
        self.online_model.addItems(names)

    def kind_key(self) -> str:
        return self.kind.currentData() or "server"

    def _kind_changed(self, i: int) -> None:
        kind = self.kind_key()
        server, online = kind == "server", kind == "online"
        for w in self.server_rows:
            self.form.setRowVisible(w, server)
        for w in self.hf_rows:
            self.form.setRowVisible(w, kind == "hf")
        for w in self.online_rows:
            self.form.setRowVisible(w, online)
        embedding = kind == "hf" and self.embedding.isChecked()
        for w in getattr(self, "about_rows", []):     # an online model's limits are its own
            self.form.setRowVisible(w, not online and not embedding)
        if kind == "hf":
            self.form.setRowVisible(self.trust, not embedding)
        self.form.setRowVisible(self.uses, not embedding)
        self.adjustSize()
        self.add_btn.setText("Add and download" if kind == "hf" else "Add")
        if online:
            return
        # On this computer the context is fitted to its memory unless set;
        # a server's memory is its own, so its figure is the writer's.
        if server:
            self.context.setSpecialValueText("As the server reports")
            if self.context.value() == 0:
                self.context.setValue(model_limits.ADDED_CONTEXT)
        else:
            self.context.setSpecialValueText("Fit to this computer")
            if self.context.value() == model_limits.ADDED_CONTEXT:
                self.context.setValue(0)

    # ── An embedding model (X.7b) ───────────────────────────────────

    def _embedding_ticked(self) -> None:
        self._kind_changed(self.kind.currentIndex())

    def set_embedding(self, on: bool) -> None:
        """Set the tick (as the writer would)."""
        self._kind_set_by_writer = True
        self.embedding.setChecked(on)

    def _typed_id(self) -> str:
        try:
            from src.data import model_sources
            kind, hf_id = model_sources.read_address(self.hf_id.text())
            return hf_id if kind == "hf" else ""
        except ValueError:
            return ""

    def _guess_kind(self) -> None:
        """Tick it by itself for an id known as an embedding model; ask
        Hugging Face (off the screen's thread) for one nothing here knows."""
        if self._kind_set_by_writer:
            return
        hf_id = self._typed_id()
        if not hf_id:
            return
        from src.ai.retrieval import embedding_models
        if embedding_models.known_kind(hf_id) == "embedding":
            self.embedding.setChecked(True)
            return
        if hf_id in self._kind_asked:
            self.embedding.setChecked(self._kind_asked[hf_id] == "embedding")
            return
        box: Dict[str, str] = {}
        threading.Thread(target=lambda: box.setdefault(
            "kind", embedding_models.about_kind(hf_id)), daemon=True).start()

        def landed() -> None:
            try:
                from PyQt6 import sip
                if sip.isdeleted(self):
                    return
            except Exception:
                pass
            if "kind" not in box:
                QTimer.singleShot(150, landed)
                return
            self._kind_asked[hf_id] = box["kind"]
            if not self._kind_set_by_writer and self._typed_id() == hf_id and box["kind"]:
                self.embedding.setChecked(box["kind"] == "embedding")
        QTimer.singleShot(150, landed)

    # ── Asking the server (off the screen's thread) ─────────────────

    def _list_models(self) -> None:
        url = self.url.text().strip()
        if not url:
            self.problem.setText("Type the server's base URL first.")
            return
        if self._listing is not None:
            return
        key = self.key.text().strip()
        self.list_btn.setEnabled(False)
        self.problem.setText("Asking the server…")
        self._listed = None

        def ask():
            try:
                from src.ai import model_server
                self._listed = model_server.list_models(url, key, timeout=10)
            except Exception as e:                      # words, never the key
                self._listed = e
        self._listing = threading.Thread(target=ask, daemon=True)
        self._listing.start()
        QTimer.singleShot(100, self._listing_done)

    def _listing_done(self) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass
        if self._listing is not None and self._listing.is_alive():
            QTimer.singleShot(150, self._listing_done)
            return
        self._listing = None
        self.list_btn.setEnabled(True)
        got = self._listed
        if isinstance(got, Exception) or got is None:
            self.problem.setText(f"The server did not list its models: {got}"[:300])
            return
        self.show_models(got)

    def show_models(self, names) -> None:
        typed = self.model_id.currentText().strip()
        self.model_id.clear()
        self.model_id.addItems([str(n) for n in names])
        if typed:
            self.model_id.setCurrentText(typed)
        self.problem.setText(f"The server offers {len(names)} model"
                             f"{'' if len(names) == 1 else 's'}." if names else
                             "The server answered but listed no models: type the name.")

    # ── Add ─────────────────────────────────────────────────────────

    def _limits(self) -> Dict[str, int]:
        return {"context": self.context.value(), "input": self.max_input.value(),
                "output": self.max_output.value()}

    def check(self) -> str:
        """The problem with what was typed, or ""."""
        lim = self._limits()
        if lim["output"] and lim["context"] and lim["output"] >= lim["context"]:
            return "Max output tokens must be less than the context window."
        if lim["input"] and lim["context"] and lim["input"] > lim["context"]:
            return "Max input tokens cannot be more than the context window."
        if self.kind_key() == "online":
            if not self.online_model.currentText().strip():
                return "Type the model's name."
            return "" if self.online_key.text().strip() else "Give its API key."
        if self.kind_key() == "server":
            url = self.url.text().strip()
            if not url.lower().startswith(("http://", "https://")):
                return "The base URL starts with http:// or https://."
            if not self.model_id.currentText().strip():
                return "Type the model's name on the server, or press List models."
            return ""
        try:
            from src.data import model_sources
            kind, _ = model_sources.read_address(self.hf_id.text())
        except ValueError as e:
            return str(e)
        if kind != "hf":
            return "That is a server's address: choose OpenAI-compatible server."
        return ""

    def _add(self) -> None:
        problem = self.check()
        if problem:
            self.problem.setText(problem)
            return
        try:
            self.result_entry = self.save()
        except Exception as e:
            self.problem.setText(f"Not added: {e}")
            return
        self.accept()

    def save(self) -> Dict[str, Any]:
        """Write what was typed; returns ``{"kind", "key", ...}``."""
        if self.kind_key() == "online":    # the key and model are written by the page, on Save
            p = self.provider.currentData()
            model = self.online_model.currentText().strip()
            name = self.name.text().strip()
            if name or self.description.text().strip() or self.uses.text().strip():
                model_limits.save(model_limits.online_key(p, model), name=name,
                                  description=self.description.text(), uses=self.uses.text())
            return {"kind": "online", "key": p, "model": model,
                    "secret": self.online_key.text().strip(),
                    "name": name or model}
        lim = self._limits()
        name = self.name.text().strip()
        words = {"description": self.description.text(), "uses": self.uses.text()}
        if self.kind_key() == "server":
            from src.ai import task_server
            from src.data import model_sources
            url = self.url.text().strip()
            model = self.model_id.currentText().strip()
            entry = model_sources.save_server(name or model, url, model)
            if self.key.text().strip():
                task_server.remember_key(entry["url"], self.key.text().strip())
            key = model_limits.server_key(entry["url"], model)
            model_limits.save(key, **lim, **words)
            return {"kind": "server", "key": key, "url": entry["url"], "model": model,
                    "name": entry["name"]}
        from src.data import model_sources
        from src.ui.model_picker_widget import LocalModelInfo, save_custom_model
        _, hf_id = model_sources.read_address(self.hf_id.text())
        if self.embedding.isChecked():              # X.7b: its own list, nowhere else
            from src.ai.retrieval import embedding_models
            embedding_models.add_own(hf_id, name, words["description"])
            return {"kind": "embedding", "key": hf_id, "name": name or hf_id}
        save_custom_model(LocalModelInfo(
            model_id=hf_id, display_name=name or hf_id.split("/")[-1], size_gb=0.0,
            description=words["description"].strip() or "Added by you.",
            ram_required="Unknown", best_for=words["uses"].strip() or "Your choice.",
            requires_trust_remote_code=self.trust.isChecked()))
        start = model_limits.starting(hf_id)          # kept: only what differs from it
        mine = {f: (0 if v == start[f] else v) for f, v in lim.items()}
        if any(mine.values()) or any(v.strip() for v in words.values()):
            model_limits.save(hf_id, **mine, **words)
        return {"kind": "hf", "key": hf_id, "name": name or hf_id}
